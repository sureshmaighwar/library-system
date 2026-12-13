"""Database models for the library domain.

Every model carries a human readable ``__str__`` and an explicit
``related_name`` so reverse accessors stay predictable as the schema grows.
"""

from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from .constants import (
    DEFAULT_LOW_STOCK_THRESHOLD,
    LOAN_STATUS_CHOICES,
    RESERVATION_STATUS_CHOICES,
    ROLE_CHOICES,
    ROLE_MEMBER,
    STOCK_ACTION_CHOICES,
)


class User(AbstractUser):
    """A library user.

    New accounts always start as ``MEMBER``; librarians are promoted by hand.
    """

    email = models.EmailField(unique=True)
    name = models.CharField(max_length=150, blank=True, default="")
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_MEMBER)

    class Meta:
        db_table = "users"
        ordering = ["username"]

    def __str__(self):
        return f"{self.name or self.username} ({self.role})"

    @property
    def is_librarian(self):
        return self.role == "LIBRARIAN"

    @property
    def display_name(self):
        return self.name or self.username


class Category(models.Model):
    """A shelf the catalogue is filtered by."""

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "categories"
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Item(models.Model):
    """A book title held by the library.

    ``total_copies`` is the number of copies the library owns, while
    ``available_copies`` is what is on the shelf right now. The two only ever
    differ by copies that are out on loan.
    """

    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="items",
    )
    isbn = models.CharField(max_length=32, unique=True)
    description = models.TextField(blank=True, default="")
    cover_image = models.CharField(max_length=500, blank=True, default="")
    total_copies = models.PositiveIntegerField(default=1)
    available_copies = models.PositiveIntegerField(default=1)
    low_stock_threshold = models.PositiveIntegerField(
        default=DEFAULT_LOW_STOCK_THRESHOLD,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "items"
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} — {self.author}"

    @property
    def is_available(self):
        return self.available_copies > 0

    @property
    def is_low_stock(self):
        return self.available_copies <= self.low_stock_threshold

    @property
    def copies_on_loan(self):
        return max(self.total_copies - self.available_copies, 0)


class Loan(models.Model):
    """A copy of an item that is currently (or was) with a member."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="loans",
    )
    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name="loans",
    )
    borrowed_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField()
    returned_at = models.DateTimeField(null=True, blank=True)
    fine_amount = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    fine_paid = models.BooleanField(default=False)
    renewed = models.BooleanField(default=False)
    status = models.CharField(
        max_length=16,
        choices=LOAN_STATUS_CHOICES,
        default="ACTIVE",
    )

    class Meta:
        db_table = "loans"
        ordering = ["-borrowed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item"],
                condition=models.Q(status="ACTIVE"),
                name="unique_active_loan_per_user_item",
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.item} ({self.status})"

    @property
    def is_open(self):
        return self.status in ("ACTIVE", "OVERDUE")

    @property
    def is_overdue(self):
        return self.is_open and self.due_date < timezone.now()

    @property
    def has_unpaid_fine(self):
        return self.fine_amount > Decimal("0.00") and not self.fine_paid


class Reservation(models.Model):
    """A place in the FIFO queue for a title with no copies on the shelf."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    position = models.IntegerField(default=1)
    status = models.CharField(
        max_length=16,
        choices=RESERVATION_STATUS_CHOICES,
        default="OPEN",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    fulfilled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "reservations"
        ordering = ["position", "created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item"],
                condition=models.Q(status="OPEN"),
                name="unique_open_reservation_per_user_item",
            ),
        ]

    def __str__(self):
        return f"#{self.position} {self.user} → {self.item}"

    @property
    def is_open(self):
        return self.status == "OPEN"


class StockLog(models.Model):
    """An audit trail entry for every change to an item's stock.

    ``item`` is nullable so the history survives an item that gets deleted
    while still keeping the title and ISBN visible.
    """

    item = models.ForeignKey(
        Item,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_logs",
    )
    item_title = models.CharField(max_length=255, blank=True, default="")
    item_isbn = models.CharField(max_length=32, blank=True, default="")
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_logs",
    )
    action = models.CharField(max_length=16, choices=STOCK_ACTION_CHOICES)
    quantity = models.IntegerField()
    reason = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stock_logs"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} {self.quantity:+d} — {self.item_title or self.item}"


class FinePayment(models.Model):
    """Records that a librarian settled a member's fine."""

    loan = models.ForeignKey(
        Loan,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="fine_payments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "fine_payments"
        ordering = ["-created_at"]

    def __str__(self):
        return f"${self.amount} for loan {self.loan_id}"


class Notification(models.Model):
    """An in-app message for a member (for example a copy came back)."""

    KIND_RESERVATION_READY = "RESERVATION_READY"
    KIND_LOAN_OVERDUE = "LOAN_OVERDUE"
    KIND_FINE_DUE = "FINE_DUE"

    KIND_CHOICES = (
        (KIND_RESERVATION_READY, "Reservation ready"),
        (KIND_LOAN_OVERDUE, "Loan overdue"),
        (KIND_FINE_DUE, "Fine due"),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    kind = models.CharField(max_length=32, choices=KIND_CHOICES)
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True, default="")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} → {self.user}"
