"""Domain services.

All the rules that must hold under concurrency live here so that they can be
unit tested without going through HTTP.

The locking strategy is always the same:

1. ``transaction.atomic()`` opens the transaction.
2. The row that is about to change is fetched with ``select_for_update()``,
   which takes a row level ``SELECT ... FOR UPDATE`` lock in PostgreSQL.
3. The state is validated and mutated while the lock is held.
4. The transaction commits, releasing the lock.

Because the lock is taken before the check, two concurrent requests for the
last copy are serialised: the second one re-reads the row after the first
commit and sees ``available_copies == 0``.
"""

import math
from decimal import Decimal

from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from .constants import (
    FINE_BLOCK_THRESHOLD,
    FINE_RATE,
    LOAN_DAYS,
    MAX_ACTIVE_LOANS,
    MAX_RENEWALS,
    OPEN_LOAN_STATUSES,
    RENEWAL_DAYS,
    RESERVATION_CANCELLED,
    RESERVATION_FULFILLED,
    RESERVATION_OPEN,
    STATUS_ACTIVE,
    STATUS_OVERDUE,
    STATUS_RETURNED,
    STOCK_BORROWED,
    STOCK_RETURNED,
)
from .errors import LibraryError
from .models import Item, Loan, Notification, Reservation, StockLog

__all__ = [
    "LibraryError",
    "borrow_item",
    "calculate_fine",
    "cancel_reservation",
    "mark_fine_paid",
    "refresh_overdue_status",
    "renew_loan",
    "reserve_item",
    "restock_item",
    "return_loan",
    "update_stock_log",
]


# --- Fines -----------------------------------------------------------------


def calculate_fine(due_date, returned_at=None):
    """Fine for a loan: ``$0.50`` per overdue day, a partial day counts as one.

    The calculation is a pure function of the dates, so the same dates always
    produce the same fine.
    """
    returned_at = returned_at or timezone.now()
    seconds = (returned_at - due_date).total_seconds()
    if seconds <= 0:
        return Decimal("0.00")
    days_overdue = math.ceil(seconds / 86400)
    return (FINE_RATE * days_overdue).quantize(Decimal("0.01"))


# --- Borrow ----------------------------------------------------------------


@transaction.atomic
def borrow_item(*, user, item_id):
    """Borrow one copy of an item.

    The item row is locked for the whole operation, so the available copy
    count can never be driven below zero.
    """
    if user.role != "MEMBER":
        raise LibraryError("Only members can borrow books.", code="not_a_member")

    # Lock the item row first: everything below reads and writes it.
    try:
        item = Item.objects.select_for_update().get(pk=item_id)
    except Item.DoesNotExist:
        raise LibraryError("That title does not exist.", code="item_not_found")

    # 1. Loan cap. Active and overdue loans both count.
    open_loan_count = Loan.objects.filter(
        user=user, status__in=OPEN_LOAN_STATUSES
    ).count()
    if open_loan_count >= MAX_ACTIVE_LOANS:
        raise LibraryError(
            f"You already have {open_loan_count} books out. "
            f"Return one before borrowing another.",
            code="loan_limit_reached",
        )

    # 2. Blocking unpaid fines.
    unpaid_fine = _unpaid_fine_total(user)
    if unpaid_fine >= FINE_BLOCK_THRESHOLD:
        raise LibraryError(
            f"You have ${unpaid_fine:.2f} in unpaid fines. "
            "Please settle them before borrowing.",
            code="fine_block",
        )

    # 3. No duplicate borrow of the same title while it is out.
    if Loan.objects.filter(
        user=user, item=item, status__in=OPEN_LOAN_STATUSES
    ).exists():
        raise LibraryError(
            "You already have this book on loan.", code="duplicate_loan"
        )

    # 4. Stock must be available. The lock guarantees no one else is
    #    borrowing this copy at the same moment.
    if item.available_copies <= 0:
        raise LibraryError(
            "No copies of this title are available right now.",
            code="no_copies",
        )

    item.available_copies -= 1
    item.save(update_fields=["available_copies", "updated_at"])

    now = timezone.now()
    loan = Loan.objects.create(
        user=user,
        item=item,
        borrowed_at=now,
        due_date=now + timezone.timedelta(days=LOAN_DAYS),
        status=STATUS_ACTIVE,
    )

    StockLog.objects.create(
        item=item,
        item_title=item.title,
        item_isbn=item.isbn,
        changed_by=user,
        action=STOCK_BORROWED,
        quantity=-1,
    )

    return loan


def _unpaid_fine_total(user):
    total = (
        Loan.objects.filter(user=user, fine_paid=False)
        .exclude(fine_amount=Decimal("0.00"))
        .aggregate(total=Sum("fine_amount"))["total"]
    )
    return total or Decimal("0.00")


# --- Return ----------------------------------------------------------------


@transaction.atomic
def return_loan(*, loan_id, librarian):
    """Return a loan and put the copy back on the shelf.

    The loan row and the item row are both locked, so a double return can
    never add the same copy twice.
    """
    try:
        loan = (
            Loan.objects.select_for_update()
            .select_related("item", "user")
            .get(pk=loan_id)
        )
    except Loan.DoesNotExist:
        raise LibraryError("That loan does not exist.", code="loan_not_found")

    if loan.status == STATUS_RETURNED:
        # Idempotency: the second return reports the problem and leaves the
        # stock untouched.
        raise LibraryError(
            "This loan was already returned.", code="already_returned"
        )

    item = Item.objects.select_for_update().get(pk=loan.item_id)

    now = timezone.now()
    fine = calculate_fine(loan.due_date, now)

    loan.status = STATUS_RETURNED
    loan.returned_at = now
    loan.fine_amount = fine
    loan.fine_paid = fine == Decimal("0.00")
    loan.save(update_fields=["status", "returned_at", "fine_amount", "fine_paid"])

    item.available_copies = min(item.available_copies + 1, item.total_copies)
    item.save(update_fields=["available_copies", "updated_at"])

    StockLog.objects.create(
        item=item,
        item_title=item.title,
        item_isbn=item.isbn,
        changed_by=librarian,
        action=STOCK_RETURNED,
        quantity=1,
    )

    _notify_next_in_queue(item)

    return loan


def _notify_next_in_queue(item):
    """Tell the member at the front of the queue that a copy is back.

    The queue is FIFO by position, then by creation time.
    """
    next_reservation = (
        Reservation.objects.select_for_update()
        .filter(item=item, status=RESERVATION_OPEN)
        .order_by("position", "created_at")
        .first()
    )
    if next_reservation is None:
        return None

    next_reservation.status = RESERVATION_FULFILLED
    next_reservation.fulfilled_at = timezone.now()
    next_reservation.save(update_fields=["status", "fulfilled_at"])

    notification = Notification.objects.create(
        user=next_reservation.user,
        kind=Notification.KIND_RESERVATION_READY,
        title=f"{item.title} is ready for you",
        body=(
            f"Your reservation for \"{item.title}\" is now at the front of the "
            "queue. Borrow it from the catalogue."
        ),
    )

    send_mail(
        subject=notification.title,
        message=notification.body,
        from_email=None,
        recipient_list=[next_reservation.user.email],
        fail_silently=True,
    )

    return notification


# --- Renew -----------------------------------------------------------------


@transaction.atomic
def renew_loan(*, loan_id, member):
    """Extend a loan once, if the rules allow it."""
    try:
        loan = (
            Loan.objects.select_for_update()
            .select_related("item")
            .get(pk=loan_id)
        )
    except Loan.DoesNotExist:
        raise LibraryError("That loan does not exist.", code="loan_not_found")

    if loan.user_id != member.id:
        raise LibraryError("You can only renew your own loans.", code="forbidden")

    if loan.status != STATUS_ACTIVE:
        raise LibraryError(
            "Only active loans can be renewed.", code="not_renewable"
        )

    if loan.renewed:
        raise LibraryError(
            "This loan has already been renewed once.", code="renewal_limit"
        )

    if loan.due_date < timezone.now():
        raise LibraryError(
            "An overdue loan cannot be renewed.", code="overdue"
        )

    has_reservation = Reservation.objects.filter(
        item=loan.item, status=RESERVATION_OPEN
    ).exists()
    if has_reservation:
        raise LibraryError(
            "Someone is waiting for this title, so it cannot be renewed.",
            code="reserved",
        )

    loan.due_date = timezone.now() + timezone.timedelta(days=RENEWAL_DAYS)
    loan.renewed = True
    loan.save(update_fields=["due_date", "renewed"])

    return loan


# --- Reservations ----------------------------------------------------------


@transaction.atomic
def reserve_item(*, user, item_id):
    """Join (or rejoin) the FIFO queue for a title."""
    try:
        item = Item.objects.select_for_update().get(pk=item_id)
    except Item.DoesNotExist:
        raise LibraryError("That title does not exist.", code="item_not_found")

    if item.available_copies > 0:
        raise LibraryError(
            "This title is available now, you can borrow it directly.",
            code="already_available",
        )

    existing = Reservation.objects.filter(
        user=user, item=item, status=RESERVATION_OPEN
    ).first()
    if existing:
        raise LibraryError(
            "You are already in the queue for this title.",
            code="duplicate_reservation",
        )

    if Loan.objects.filter(
        user=user, item=item, status__in=OPEN_LOAN_STATUSES
    ).exists():
        raise LibraryError(
            "You already have this book on loan.", code="duplicate_loan"
        )

    last_position = (
        Reservation.objects.filter(item=item, status=RESERVATION_OPEN)
        .order_by("-position")
        .values_list("position", flat=True)
        .first()
        or 0
    )

    reservation = Reservation.objects.create(
        user=user,
        item=item,
        position=last_position + 1,
        status=RESERVATION_OPEN,
    )
    return reservation


@transaction.atomic
def cancel_reservation(*, user, reservation_id):
    try:
        reservation = (
            Reservation.objects.select_for_update()
            .select_related("item")
            .get(pk=reservation_id)
        )
    except Reservation.DoesNotExist:
        raise LibraryError("That reservation does not exist.", code="not_found")

    if reservation.user_id != user.id:
        raise LibraryError("You can only cancel your own reservations.", code="forbidden")

    if reservation.status != RESERVATION_OPEN:
        raise LibraryError("This reservation is no longer active.", code="not_open")

    reservation.status = RESERVATION_CANCELLED
    reservation.save(update_fields=["status"])

    _compact_positions(reservation.item)
    return reservation


def _compact_positions(item):
    """Keep the queue numbered 1..n after a cancellation."""
    open_reservations = Reservation.objects.filter(
        item=item, status=RESERVATION_OPEN
    ).order_by("position", "created_at")
    for index, reservation in enumerate(open_reservations, start=1):
        if reservation.position != index:
            reservation.position = index
            reservation.save(update_fields=["position"])


# --- Fines -----------------------------------------------------------------


@transaction.atomic
def mark_fine_paid(*, loan_id, librarian):
    try:
        loan = Loan.objects.select_for_update().get(pk=loan_id)
    except Loan.DoesNotExist:
        raise LibraryError("That loan does not exist.", code="loan_not_found")

    if loan.fine_amount <= Decimal("0.00"):
        raise LibraryError("This loan has no fine to settle.", code="no_fine")

    if loan.fine_paid:
        raise LibraryError("This fine is already settled.", code="already_paid")

    loan.fine_paid = True
    loan.save(update_fields=["fine_paid"])

    from .models import FinePayment

    FinePayment.objects.create(
        loan=loan,
        amount=loan.fine_amount,
        paid_by=librarian,
    )
    return loan


# --- Stock -----------------------------------------------------------------


@transaction.atomic
def restock_item(*, item_id, quantity, reason, librarian):
    """Add copies back to the shelf."""
    try:
        item = Item.objects.select_for_update().get(pk=item_id)
    except Item.DoesNotExist:
        raise LibraryError("That title does not exist.", code="item_not_found")

    if quantity < 1:
        raise LibraryError("Quantity must be at least one.", code="invalid_quantity")

    item.total_copies += quantity
    item.available_copies += quantity
    item.save(update_fields=["total_copies", "available_copies", "updated_at"])

    StockLog.objects.create(
        item=item,
        item_title=item.title,
        item_isbn=item.isbn,
        changed_by=librarian,
        action="ADDED",
        quantity=quantity,
        reason=reason or None,
    )
    return item


@transaction.atomic
def update_stock_log(*, item_id, action, quantity, reason, librarian):
    """Record a manual stock adjustment (lost, damaged, added)."""
    try:
        item = Item.objects.select_for_update().get(pk=item_id)
    except Item.DoesNotExist:
        raise LibraryError("That title does not exist.", code="item_not_found")

    if action not in ("ADDED", "LOST", "DAMAGED"):
        raise LibraryError("Unsupported stock action.", code="invalid_action")

    if action == "ADDED":
        item.total_copies += quantity
        item.available_copies += quantity
    else:
        removable = min(quantity, item.available_copies)
        if removable <= 0:
            raise LibraryError(
                "No copies are on the shelf to write off.", code="no_stock"
            )
        item.total_copies = max(item.total_copies - removable, 0)
        item.available_copies -= removable

    item.save(update_fields=["total_copies", "available_copies", "updated_at"])

    StockLog.objects.create(
        item=item,
        item_title=item.title,
        item_isbn=item.isbn,
        changed_by=librarian,
        action=action,
        quantity=quantity if action == "ADDED" else -quantity,
        reason=reason or None,
    )
    return item


def refresh_overdue_status():
    """Mark active loans as overdue once their due date has passed."""
    now = timezone.now()
    return Loan.objects.filter(
        status=STATUS_ACTIVE, due_date__lt=now
    ).update(status=STATUS_OVERDUE)


# --- Catalogue -------------------------------------------------------------


@transaction.atomic
def update_item(*, item_id, validated_data):
    """Update a title and keep the available count in step with the total.

    When a librarian raises the number of copies the library owns, the same
    number of copies becomes available on the shelf. Lowering the total can
    never take the shelf below the copies that are already on loan.
    """
    try:
        item = Item.objects.select_for_update().get(pk=item_id)
    except Item.DoesNotExist:
        raise LibraryError("That title does not exist.", code="item_not_found")

    new_total = validated_data.get("total_copies")
    if new_total is not None and new_total != item.total_copies:
        delta = new_total - item.total_copies
        on_loan = item.copies_on_loan
        item.total_copies = new_total
        # The shelf follows the total, but never drops below the copies
        # that are already out with a member.
        item.available_copies = max(item.available_copies + delta, on_loan)

    for field, value in validated_data.items():
        setattr(item, field, value)

    item.save()
    return item
