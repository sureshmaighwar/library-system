"""Registration, login, logout and session tests."""

import pytest

from library.constants import ROLE_LIBRARIAN, ROLE_MEMBER
from library.models import User

pytestmark = pytest.mark.django_db


def test_register_creates_a_member(api_client):
    response = api_client.post(
        "/api/auth/register/",
        {
            "username": "newbie",
            "name": "New Bie",
            "email": "newbie@lib.com",
            "password": "password123",
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["user"]["role"] == ROLE_MEMBER
    assert "password" not in response.data["user"]
    assert User.objects.filter(email="newbie@lib.com").exists()


def test_register_never_accepts_a_privileged_role(api_client):
    response = api_client.post(
        "/api/auth/register/",
        {
            "username": "sneaky",
            "name": "Sneaky",
            "email": "sneaky@lib.com",
            "password": "password123",
            "role": ROLE_LIBRARIAN,
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["user"]["role"] == ROLE_MEMBER


def test_register_rejects_a_duplicate_email(api_client, member):
    response = api_client.post(
        "/api/auth/register/",
        {
            "username": "member1again",
            "name": "Again",
            "email": member.email,
            "password": "password123",
        },
        format="json",
    )

    assert response.status_code == 400
    assert "error" in response.data


def test_register_rejects_a_short_password(api_client):
    response = api_client.post(
        "/api/auth/register/",
        {
            "username": "shorty",
            "name": "Shorty",
            "email": "shorty@lib.com",
            "password": "abc",
        },
        format="json",
    )

    assert response.status_code == 400


def test_login_sets_httponly_cookies(api_client, member):
    response = api_client.post(
        "/api/auth/login/",
        {"email": member.email, "password": "password123"},
        format="json",
    )

    assert response.status_code == 200
    assert response.data["user"]["role"] == ROLE_MEMBER
    assert response.cookies["access_token"]["httponly"] is True
    assert response.cookies["refresh_token"]["httponly"] is True
    assert "password" not in response.data["user"]


def test_login_with_a_wrong_password_returns_401(api_client, member):
    response = api_client.post(
        "/api/auth/login/",
        {"email": member.email, "password": "wrong-password"},
        format="json",
    )

    assert response.status_code == 401
    assert response.data["error"] == "Incorrect email or password."


def test_session_returns_the_signed_in_user(api_client, member):
    api_client.force_authenticate(user=member)
    response = api_client.get("/api/auth/session/")
    assert response.status_code == 200
    assert response.data["user"]["email"] == member.email


def test_session_without_a_user_returns_401(api_client):
    response = api_client.get("/api/auth/session/")
    assert response.status_code == 401


def test_logout_clears_the_cookies(api_client, member):
    api_client.force_authenticate(user=member)
    response = api_client.post("/api/auth/logout/", {}, format="json")
    assert response.status_code == 200
    assert response.cookies["access_token"].value == ""
