"""Concurrency tests.

Two requests race for the last copy of a title. The row lock taken inside
``borrow_item`` must make exactly one of them win.
"""

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connections

from library.models import Item, Loan

pytestmark = pytest.mark.django_db(transaction=True)


def _borrow_in_thread(item_id, user_id, results, index):
    """Run a borrow in its own connection, like two browser tabs would."""
    from rest_framework.test import APIClient

    from library.models import User

    try:
        user = User.objects.get(pk=user_id)
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.post(
            "/api/borrow/", {"item_id": item_id}, format="json"
        )
        results[index] = response.status_code
    except Exception as exc:  # pragma: no cover - surfaced through results
        results[index] = f"error: {exc}"
    finally:
        connections.close_all()


def test_two_members_cannot_take_the_last_copy(
    make_item, make_user, member, member2
):
    title = make_item(
        title="Last Copy", isbn="last-1", total_copies=1, available_copies=1
    )

    results = [None, None]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(_borrow_in_thread, title.id, member.id, results, 0),
            pool.submit(_borrow_in_thread, title.id, member2.id, results, 1),
        ]
        for future in futures:
            future.result()

    assert sorted(str(code) for code in results) == ["201", "400"]

    title.refresh_from_db()
    assert title.available_copies == 0
    assert Loan.objects.filter(item=title).count() == 1


def test_concurrent_borrows_never_push_stock_below_zero(
    make_item, member, member2, make_user
):
    title = make_item(
        title="Two Copies", isbn="two-1", total_copies=2, available_copies=2
    )
    third = make_user(username="member3", email="member3@lib.com")

    results = [None, None, None]
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
            pool.submit(_borrow_in_thread, title.id, member.id, results, 0),
            pool.submit(_borrow_in_thread, title.id, member2.id, results, 1),
            pool.submit(_borrow_in_thread, title.id, third.id, results, 2),
        ]
        for future in futures:
            future.result()

    title.refresh_from_db()
    assert title.available_copies >= 0
    assert Loan.objects.filter(item=title).count() <= 2
