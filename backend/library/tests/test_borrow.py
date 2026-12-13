"""Borrow rules: loan cap, blocking fines, duplicates and stock."""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from library.constants import STATUS_ACTIVE
from library.models import Loan, StockLog

pytestmark = pytest.mark.django_db


def test_borrow_creates_a_loan_and_reduces_stock(member_client, member, item):
    response = member_client.post(
        "/api/borrow/", {"item_id": item.id}, format="json"
    )

    assert response.status_code == 201
    loan = Loan.objects.get(id=response.data["id"])
    assert loan.user == member
    assert loan.status == STATUS_ACTIVE
    assert loan.due_date > timezone.now()
    assert loan.due_date <= timezone.now() + timedelta(days=14)

    item.refresh_from_db()
    assert item.available_copies == item.total_copies - 1

    log = StockLog.objects.filter(item=item).first()
    assert log.action == "BORROWED"
    assert log.quantity == -1


def test_borrow_is_blocked_at_three_open_loans(member_client, member, make_item):
    from library.models import Item

    for index in range(3):
        make_item(
            title=f"Book {index}",
            isbn=f"cap-{index}",
            total_copies=2,
            available_copies=2,
        )

    for existing in Item.objects.filter(title__startswith="Book ")[:3]:
        Loan.objects.create(
            user=member,
            item=existing,
            borrowed_at=timezone.now(),
            due_date=timezone.now() + timedelta(days=14),
            status=STATUS_ACTIVE,
        )

    target = make_item(title="Fourth", isbn="cap-target")
    response = member_client.post(
        "/api/borrow/", {"item_id": target.id}, format="json"
    )

    assert response.status_code == 400
    assert response.data["code"] == "loan_limit_reached"


def test_borrow_is_blocked_by_unpaid_fines(member_client, member, make_item, make_loan):
    overdue = make_loan(member, days_overdue=30)
    overdue.fine_amount = Decimal("12.00")
    overdue.fine_paid = False
    overdue.save(update_fields=["fine_amount", "fine_paid"])

    target = make_item(title="Fresh", isbn="fresh-1")
    response = member_client.post(
        "/api/borrow/", {"item_id": target.id}, format="json"
    )

    assert response.status_code == 400
    assert response.data["code"] == "fine_block"


def test_borrow_is_blocked_for_a_duplicate_title(member_client, member, item):
    first = member_client.post("/api/borrow/", {"item_id": item.id}, format="json")
    assert first.status_code == 201

    second = member_client.post("/api/borrow/", {"item_id": item.id}, format="json")
    assert second.status_code == 400
    assert second.data["code"] == "duplicate_loan"

    item.refresh_from_db()
    assert item.available_copies == item.total_copies - 1


def test_borrow_is_blocked_when_no_copies_are_left(member_client, member, make_item):
    title = make_item(title="Gone", isbn="gone-1", total_copies=1, available_copies=0)
    response = member_client.post(
        "/api/borrow/", {"item_id": title.id}, format="json"
    )

    assert response.status_code == 400
    assert response.data["code"] == "no_copies"


def test_borrow_rejects_an_unknown_item(member_client):
    response = member_client.post("/api/borrow/", {"item_id": 9999}, format="json")
    assert response.status_code == 400
    assert response.data["code"] == "item_not_found"


def test_borrow_rejects_a_missing_payload(member_client):
    response = member_client.post("/api/borrow/", {}, format="json")
    assert response.status_code == 400
    assert "error" in response.data


def test_a_librarian_cannot_borrow(librarian_client, item):
    response = librarian_client.post(
        "/api/borrow/", {"item_id": item.id}, format="json"
    )
    assert response.status_code == 403


def test_anonymous_cannot_borrow(api_client, item):
    response = api_client.post("/api/borrow/", {"item_id": item.id}, format="json")
    assert response.status_code == 401
