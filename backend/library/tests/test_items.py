"""Catalogue management and the stock audit trail."""

import pytest

from library.models import Item, StockLog

pytestmark = pytest.mark.django_db


def test_the_catalogue_can_be_searched(librarian_client, make_item):
    make_item(title="Dune", author="Frank Herbert", isbn="s-1")
    make_item(title="Educated", author="Tara Westover", isbn="s-2")

    response = librarian_client.get("/api/items/?search=herbert")
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Dune"


def test_the_catalogue_can_be_filtered_by_category(librarian_client, item, category):
    response = librarian_client.get(f"/api/items/?category={category.id}")
    assert response.status_code == 200
    assert response.data["count"] == 1


def test_only_available_titles_can_be_requested(librarian_client, make_item):
    make_item(title="Here", isbn="a-1", total_copies=1, available_copies=1)
    make_item(title="Gone", isbn="a-2", total_copies=1, available_copies=0)

    response = librarian_client.get("/api/items/?available=true")
    assert response.data["count"] == 1
    assert response.data["results"][0]["title"] == "Here"


def test_the_catalogue_is_paginated(librarian_client, make_item):
    for index in range(10):
        make_item(title=f"Paged {index}", isbn=f"p-{index}")

    response = librarian_client.get("/api/items/?page_size=4")
    assert response.status_code == 200
    assert response.data["count"] == 10
    assert len(response.data["results"]) == 4
    assert response.data["pages"] == 3


def test_a_librarian_can_create_an_item(librarian_client, category):
    response = librarian_client.post(
        "/api/items/",
        {
            "title": "New Arrival",
            "author": "Some Author",
            "isbn": "new-1",
            "category_id": category.id,
            "total_copies": 3,
            "low_stock_threshold": 2,
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["available_copies"] == 3
    assert Item.objects.filter(isbn="new-1").exists()


def test_an_item_needs_a_unique_isbn(librarian_client, category, item):
    response = librarian_client.post(
        "/api/items/",
        {
            "title": "Clone",
            "author": "Copycat",
            "isbn": item.isbn,
            "category_id": category.id,
            "total_copies": 1,
        },
        format="json",
    )
    assert response.status_code == 400


def test_restock_adds_copies_and_writes_a_log(librarian_client, item):
    response = librarian_client.post(
        f"/api/items/{item.id}/restock/",
        {"quantity": 3, "reason": "Donation"},
        format="json",
    )

    assert response.status_code == 201
    item.refresh_from_db()
    assert item.total_copies == 5
    assert item.available_copies == 5

    log = StockLog.objects.filter(item=item, action="ADDED").first()
    assert log is not None
    assert log.quantity == 3
    assert log.reason == "Donation"


def test_an_item_with_an_open_loan_cannot_be_deleted(
    librarian_client, member, make_item, make_loan
):
    title = make_item(title="InUse", isbn="inuse-1")
    make_loan(member, title)

    response = librarian_client.delete(f"/api/items/{title.id}/")
    assert response.status_code == 400
    assert response.data["code"] == "has_open_loans"


def test_deleting_an_item_keeps_the_stock_log(
    librarian_client, make_item
):
    title = make_item(title="Doomed", isbn="doomed-1")
    librarian_client.post(
        f"/api/items/{title.id}/restock/", {"quantity": 1}, format="json"
    )

    response = librarian_client.delete(f"/api/items/{title.id}/")
    assert response.status_code == 204

    log = StockLog.objects.filter(item_isbn="doomed-1").first()
    assert log is not None
    assert log.item is None
    assert log.item_title == "Doomed"


def test_lost_stock_is_written_off(librarian_client, item):
    librarian_client.post(
        f"/api/items/{item.id}/stock/",
        {"quantity": 1, "action": "LOST", "reason": "Water damage"},
        format="json",
    )

    item.refresh_from_db()
    assert item.available_copies == 1
    assert item.total_copies == 1
    assert StockLog.objects.filter(item=item, action="LOST").count() == 1


def test_categories_are_listed(librarian_client, category):
    response = librarian_client.get("/api/categories/")
    assert response.status_code == 200
    assert response.data[0]["name"] == "Fiction"
