"""Shared fixtures for the backend test suite."""

from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from library.constants import ROLE_LIBRARIAN, ROLE_MEMBER
from library.models import Category, Item, Loan, User


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make_user(
        username="member",
        email=None,
        role=ROLE_MEMBER,
        password="password123",
        name=None,
    ):
        email = email or f"{username}@example.com"
        return User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role,
            name=name or username.title(),
        )

    return _make_user


@pytest.fixture
def member(make_user):
    return make_user(username="member1", email="member1@lib.com", role=ROLE_MEMBER)


@pytest.fixture
def member2(make_user):
    return make_user(username="member2", email="member2@lib.com", role=ROLE_MEMBER)


@pytest.fixture
def librarian(make_user):
    return make_user(
        username="librarian",
        email="librarian@lib.com",
        role=ROLE_LIBRARIAN,
        password="librarian123",
    )


@pytest.fixture
def category(db):
    return Category.objects.create(name="Fiction", slug="fiction")


@pytest.fixture
def make_item(category):
    def _make_item(
        title="Dune",
        author="Frank Herbert",
        isbn="9780441013593",
        total_copies=2,
        available_copies=None,
        category_obj=None,
    ):
        available = (
            available_copies if available_copies is not None else total_copies
        )
        return Item.objects.create(
            title=title,
            author=author,
            isbn=isbn,
            category=category_obj or category,
            total_copies=total_copies,
            available_copies=available,
        )

    return _make_item


@pytest.fixture
def item(make_item):
    return make_item()


@pytest.fixture
def make_loan(member, make_item):
    def _make_loan(user=None, item_obj=None, days_overdue=0, **kwargs):
        user = user or member
        item_obj = item_obj or make_item(
            isbn=f"isbn-{kwargs.get('suffix', 'x')}",
            title=f"Title {kwargs.get('suffix', 'x')}",
        )
        now = timezone.now()
        # An on time loan is due in the future; a late one is already past.
        due_date = (
            now + timezone.timedelta(days=14)
            if days_overdue == 0
            else now - timezone.timedelta(days=days_overdue) + timezone.timedelta(seconds=1)
        )
        return Loan.objects.create(
            user=user,
            item=item_obj,
            borrowed_at=now - timezone.timedelta(days=14),
            due_date=due_date,
            **kwargs,
        )

    return _make_loan


@pytest.fixture
def auth_client(api_client, make_user):
    """Return a helper that signs a user in through the API and returns the client."""

    def _login(role=ROLE_MEMBER, password="password123", username=None):
        user = make_user(
            username=username or f"user{role.lower()}{User.objects.count()}",
            email=f"u{User.objects.count()}@example.com",
            role=role,
            password=password,
        )
        response = api_client.post(
            "/api/auth/login/",
            {"email": user.email, "password": password},
            format="json",
        )
        assert response.status_code == 200, response.data
        return api_client, user

    return _login


@pytest.fixture
def member_client(member):
    """A client authenticated as the member.

    Each role gets its own client so that one test can sign in two people
    at the same time without the second ``force_authenticate`` replacing the
    first.
    """
    client = APIClient()
    client.force_authenticate(user=member)
    return client


@pytest.fixture
def librarian_client(librarian):
    client = APIClient()
    client.force_authenticate(user=librarian)
    return client
