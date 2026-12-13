"""Role based access control on every protected endpoint."""

import pytest

pytestmark = pytest.mark.django_db


def test_a_member_cannot_read_the_librarian_dashboard(member_client):
    response = member_client.get("/api/dashboard/")
    assert response.status_code == 403
    assert "error" in response.data


def test_a_librarian_can_read_the_dashboard(librarian_client):
    response = librarian_client.get("/api/dashboard/")
    assert response.status_code == 200
    assert "total_items" in response.data


def test_a_member_cannot_return_a_loan(member_client, member, make_item, make_loan):
    title = make_item(title="Guarded", isbn="guard-1")
    loan = make_loan(member, title)

    response = member_client.post(
        "/api/return/", {"loan_id": loan.id}, format="json"
    )
    assert response.status_code == 403


def test_a_member_cannot_manage_stock(member_client, item):
    response = member_client.post(
        f"/api/items/{item.id}/restock/",
        {"quantity": 3, "reason": "nope"},
        format="json",
    )
    assert response.status_code == 403


def test_a_member_cannot_delete_an_item(member_client, item):
    response = member_client.delete(f"/api/items/{item.id}/")
    assert response.status_code == 403


def test_a_member_cannot_list_members(member_client):
    response = member_client.get("/api/members/")
    assert response.status_code == 403


def test_a_librarian_can_list_members(librarian_client, member):
    response = librarian_client.get("/api/members/")
    assert response.status_code == 200
    assert response.data["count"] >= 1


def test_anonymous_requests_are_rejected(api_client, item):
    assert api_client.get("/api/dashboard/").status_code == 401
    assert api_client.get("/api/loans/my/").status_code == 401
    assert api_client.get("/api/members/").status_code == 401


def test_the_catalogue_is_public_but_writes_are_not(api_client, item):
    """Guests can browse the shelf, but only librarians can change it."""
    assert api_client.get("/api/items/").status_code == 200
    assert api_client.post("/api/items/", {"title": "X"}, format="json").status_code == 401
    assert api_client.delete(f"/api/items/{item.id}/").status_code == 401


def test_errors_use_a_single_shape(api_client):
    response = api_client.get("/api/dashboard/")
    assert response.status_code == 401
    assert set(response.data.keys()) == {"error"}
