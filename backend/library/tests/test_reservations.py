"""Reservation queue: FIFO order, duplicates and notification on return."""

import pytest

from library.constants import RESERVATION_CANCELLED, RESERVATION_FULFILLED
from library.models import Notification, Reservation

pytestmark = pytest.mark.django_db


def test_reserve_joins_the_queue_when_no_copies_are_left(
    member_client, member, make_item
):
    title = make_item(title="Popular", isbn="pop-1", total_copies=1, available_copies=0)

    response = member_client.post(
        "/api/reservations/", {"item_id": title.id}, format="json"
    )

    assert response.status_code == 201
    assert response.data["position"] == 1
    assert response.data["status"] == "OPEN"


def test_reserve_is_refused_when_a_copy_is_available(member_client, member, item):
    response = member_client.post(
        "/api/reservations/", {"item_id": item.id}, format="json"
    )
    assert response.status_code == 400
    assert response.data["code"] == "already_available"


def test_the_queue_is_fifo(member_client, member, member2, make_item, api_client):
    title = make_item(title="Queued", isbn="queue-1", total_copies=1, available_copies=0)

    first = member_client.post(
        "/api/reservations/", {"item_id": title.id}, format="json"
    )
    assert first.data["position"] == 1

    api_client.force_authenticate(user=member2)
    second = api_client.post(
        "/api/reservations/", {"item_id": title.id}, format="json"
    )
    assert second.data["position"] == 2


def test_a_member_cannot_join_the_queue_twice(member_client, member, make_item):
    title = make_item(title="Once", isbn="once-1", total_copies=1, available_copies=0)

    member_client.post("/api/reservations/", {"item_id": title.id}, format="json")
    again = member_client.post(
        "/api/reservations/", {"item_id": title.id}, format="json"
    )

    assert again.status_code == 400
    assert again.data["code"] == "duplicate_reservation"
    assert Reservation.objects.filter(item=title, status="OPEN").count() == 1


def test_returning_notifies_the_front_of_the_queue(
    librarian_client, member_client, member, member2, make_item, make_loan, api_client
):
    title = make_item(title="Waiting", isbn="wait-1", total_copies=1, available_copies=0)

    member_client.post("/api/reservations/", {"item_id": title.id}, format="json")
    api_client.force_authenticate(user=member2)
    api_client.post("/api/reservations/", {"item_id": title.id}, format="json")

    loan = make_loan(member, title)
    librarian_client.post("/api/return/", {"loan_id": loan.id}, format="json")

    first = Reservation.objects.filter(item=title).order_by("position").first()
    assert first.status == RESERVATION_FULFILLED
    assert first.user == member
    assert Notification.objects.filter(
        user=member, kind=Notification.KIND_RESERVATION_READY
    ).count() == 1

    second = Reservation.objects.filter(item=title, user=member2).first()
    assert second.status == "OPEN"


def test_cancelling_a_reservation_frees_the_place(
    member_client, member, member2, make_item, api_client
):
    title = make_item(title="Cancel", isbn="cancel-1", total_copies=1, available_copies=0)

    first = member_client.post(
        "/api/reservations/", {"item_id": title.id}, format="json"
    )
    api_client.force_authenticate(user=member2)
    second_response = api_client.post(
        "/api/reservations/", {"item_id": title.id}, format="json"
    )

    response = member_client.post(
        f"/api/reservations/{first.data['id']}/cancel/", {}, format="json"
    )
    assert response.status_code == 200
    assert response.data["status"] == RESERVATION_CANCELLED

    second = Reservation.objects.get(id=second_response.data["id"])
    assert second.position == 1


def test_my_reservations_lists_the_queue_places(member_client, member, make_item):
    title = make_item(title="Mine", isbn="mine-1", total_copies=1, available_copies=0)
    member_client.post("/api/reservations/", {"item_id": title.id}, format="json")

    response = member_client.get("/api/reservations/my/")
    assert response.status_code == 200
    assert len(response.data) == 1
