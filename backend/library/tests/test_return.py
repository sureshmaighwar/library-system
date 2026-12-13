"""Return behaviour: fines, idempotency and stock movement."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from library.constants import STATUS_ACTIVE, STATUS_RETURNED
from library.models import Loan, StockLog

pytestmark = pytest.mark.django_db


def test_return_marks_the_loan_and_adds_the_copy_back(
    librarian_client, member, make_item, make_loan
):
    title = make_item(title="Returnable", isbn="ret-1", total_copies=2, available_copies=1)
    loan = make_loan(member, title, days_overdue=0)

    response = librarian_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )

    assert response.status_code == 200
    assert response.data["status"] == STATUS_RETURNED
    assert response.data["fine_amount"] == "0.00"

    title.refresh_from_db()
    assert title.available_copies == 2

    log = StockLog.objects.filter(item=title, action="RETURNED").first()
    assert log is not None
    assert log.quantity == 1


def test_return_calculates_the_fine_for_an_overdue_loan(
    librarian_client, member, make_item, make_loan
):
    title = make_item(title="Late", isbn="late-1", total_copies=1, available_copies=0)
    loan = make_loan(member, title, days_overdue=4)

    response = librarian_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )

    assert response.status_code == 200
    # Four days late at $0.50 a day.
    assert Decimal(response.data["fine_amount"]) == Decimal("2.00")
    assert response.data["fine_paid"] is False


def test_a_partial_day_counts_as_a_full_day(librarian_client, member, make_item, make_loan):
    title = make_item(title="Partial", isbn="partial-1", total_copies=1, available_copies=0)
    loan = make_loan(member, title, days_overdue=1)
    loan.due_date = timezone.now() - timedelta(minutes=5)
    loan.save(update_fields=["due_date"])

    response = librarian_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )

    assert response.status_code == 200
    assert Decimal(response.data["fine_amount"]) == Decimal("0.50")


def test_returning_twice_does_not_add_the_copy_twice(
    librarian_client, member, make_item, make_loan
):
    title = make_item(title="Twice", isbn="twice-1", total_copies=1, available_copies=0)
    loan = make_loan(member, title)

    first = librarian_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )
    assert first.status_code == 200

    title.refresh_from_db()
    assert title.available_copies == 1

    second = librarian_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )
    assert second.status_code == 400
    assert second.data["code"] == "already_returned"

    title.refresh_from_db()
    assert title.available_copies == 1
    assert StockLog.objects.filter(item=title, action="RETURNED").count() == 1


def test_a_member_cannot_return(librarian_client, member_client, member, make_item, make_loan):
    title = make_item(title="NotMine", isbn="notmine-1")
    loan = make_loan(member, title)

    response = member_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )
    assert response.status_code == 403


def test_return_of_an_unknown_loan(librarian_client):
    response = librarian_client.post(
        "/api/return/", {"loan_id": 9999}, format="json"
    )
    assert response.status_code == 400
    assert response.data["code"] == "loan_not_found"


def test_renew_extends_the_due_date_once(member_client, member, make_item, make_loan):
    title = make_item(title="Renewable", isbn="renew-1")
    loan = make_loan(member, title, days_overdue=0)

    response = member_client.post(
        "/api/renew/", {"loan_id": loan.id}, format="json"
    )
    assert response.status_code == 200
    assert response.data["renewed"] is True

    again = member_client.post(
        "/api/renew/", {"loan_id": loan.id}, format="json"
    )
    assert again.status_code == 400
    assert again.data["code"] == "renewal_limit"


def test_renew_is_refused_when_someone_is_waiting(
    member_client, member, make_item, make_loan
):
    from library.models import Reservation

    title = make_item(title="Contended", isbn="contended-1")
    loan = make_loan(member, title)
    Reservation.objects.create(user=member2_reservation_user(), item=title, position=1)

    response = member_client.post(
        "/api/renew/", {"loan_id": loan.id}, format="json"
    )
    assert response.status_code == 400
    assert response.data["code"] == "reserved"


def member2_reservation_user():
    from library.models import User

    user, _ = User.objects.get_or_create(
        username="waiter",
        defaults={"email": "waiter@lib.com", "name": "Waiter"},
    )
    user.set_password("password123")
    user.save()
    return user


def test_paying_a_fine_clears_the_block(librarian_client, member, make_item, make_loan):
    title = make_item(title="Fined", isbn="fined-1", total_copies=1, available_copies=1)
    loan = make_loan(member, title, days_overdue=30)
    loan.fine_amount = Decimal("12.00")
    loan.save(update_fields=["fine_amount"])

    response = librarian_client.post(
        "/api/fines/pay/", {"loan_id": loan.id}, format="json"
    )
    assert response.status_code == 200
    assert response.data["fine_paid"] is True

    from library.models import FinePayment

    assert FinePayment.objects.filter(loan=loan).count() == 1
