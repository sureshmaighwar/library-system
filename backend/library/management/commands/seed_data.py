"""Seed the database with demo accounts, categories, titles and a loan.

Run it with::

    python manage.py seed_data
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from library.constants import (
    ROLE_LIBRARIAN,
    ROLE_MEMBER,
    STATUS_ACTIVE,
    STATUS_OVERDUE,
    STOCK_BORROWED,
)
from library.models import Category, Item, Loan, StockLog, User

CATEGORIES = [
    ("Fiction", "fiction", "Novels, short stories and everything in between."),
    ("Science", "science", "Popular science, maths and engineering."),
    ("History", "history", "World history, biographies and memoir."),
    ("Technology", "technology", "Computing, engineering and product."),
    ("Arts", "arts", "Design, photography, music and film."),
]

#: ``(title, author, category, isbn, total_copies)``.
#:
#: The number of copies on the shelf is not written here. It is worked out
#: from the loans below, so the stock can never disagree with the loans.
ITEMS = [
    ("The Silent Patient", "Alex Michaelides", "Fiction", "9781250229690", 4),
    ("Sapiens", "Yuval Noah Harari", "History", "9780062316097", 5),
    ("Project Hail Mary", "Andy Weir", "Science", "9780593135204", 3),
    ("Clean Code", "Robert C. Martin", "Technology", "9780132350884", 2),
    ("The Design of Everyday Things", "Don Norman", "Arts", "9780465050659", 3),
    ("Educated", "Tara Westover", "History", "9780399590504", 4),
    ("Thinking, Fast and Slow", "Daniel Kahneman", "Science", "9780374533557", 3),
    ("Atomic Habits", "James Clear", "Arts", "9780735211292", 6),
    ("The Pragmatic Programmer", "Andrew Hunt and David Thomas", "Technology", "9780201616224", 2),
    ("Where the Crawdads Sing", "Delia Owens", "Fiction", "9780735219090", 4),
    ("The Midnight Library", "Matt Haig", "Fiction", "9780525559474", 1),
    ("A Brief History of Time", "Stephen Hawking", "Science", "9780553380163", 3),
    ("The Pragmatic Programmer, 20th Anniversary Edition", "David Thomas and Andy Hunt", "Technology", "9780135957059", 2),
    ("The Art of Photography", "Michael Freeman", "Arts", "9781781290450", 2),
    ("Normal People", "Sally Rooney", "Fiction", "9780571334650", 3),
    ("Dune", "Frank Herbert", "Fiction", "9780441013593", 2),
]

#: The loans the demo starts with.
#:
#: ``(title, member, status, days_overdue)``. A negative number of overdue
#: days means the loan is late, a positive one means it is still running.
#:
#: Two titles are lent out completely, so they have no copies on the shelf and
#: a member can join their queue. Two loans are late, so the overdue list and
#: the fine calculation have something to show.
LOANS = [
    ("Project Hail Mary", "member1", STATUS_OVERDUE, -4),
    ("Dune", "member1", STATUS_OVERDUE, -2),
    ("Dune", "member2", STATUS_ACTIVE, 11),
    ("Educated", "member2", STATUS_ACTIVE, 11),
]


class Command(BaseCommand):
    help = "Seed demo accounts, categories, items and a sample loan."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing loans, items and categories first.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            Loan.objects.all().delete()
            StockLog.objects.all().delete()
            Item.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write("Cleared existing catalogue data.")

        categories = {}
        for name, slug, description in CATEGORIES:
            category, _ = Category.objects.get_or_create(
                slug=slug, defaults={"name": name, "description": description}
            )
            categories[name.lower()] = category
            categories[slug] = category

        librarian = self._ensure_user(
            "librarian", "librarian@lib.com", "Librarian", ROLE_LIBRARIAN, "librarian123"
        )
        member1 = self._ensure_user(
            "member1", "member1@lib.com", "Member One", ROLE_MEMBER, "member123"
        )
        member2 = self._ensure_user(
            "member2", "member2@lib.com", "Member Two", ROLE_MEMBER, "member123"
        )
        members = {"member1": member1, "member2": member2}

        items = {}
        for title, author, category_slug, isbn, total_copies in ITEMS:
            category = categories[category_slug.lower()]
            item, _ = Item.objects.get_or_create(
                isbn=isbn,
                defaults={
                    "title": title,
                    "author": author,
                    "category": category,
                    "total_copies": total_copies,
                    "available_copies": total_copies,
                    "low_stock_threshold": 2,
                },
            )
            items[title] = item

        now = timezone.now()
        for title, member_key, status, days_overdue in LOANS:
            item = items[title]
            member = members[member_key]
            if Loan.objects.filter(user=member, item=item).exists():
                continue

            Loan.objects.create(
                user=member,
                item=item,
                borrowed_at=now - timedelta(days=14),
                due_date=now + timedelta(days=days_overdue),
                status=status,
            )
            StockLog.objects.create(
                item=item,
                item_title=item.title,
                item_isbn=item.isbn,
                changed_by=member,
                action=STOCK_BORROWED,
                quantity=-1,
                reason="Seeded loan",
            )

        # The copies on the shelf are whatever the loans leave behind. Working
        # it out here keeps the stock and the loans from disagreeing.
        for item in items.values():
            on_loan = item.loans.filter(
                status__in=[STATUS_ACTIVE, STATUS_OVERDUE]
            ).count()
            available = max(item.total_copies - on_loan, 0)
            if item.available_copies != available:
                item.available_copies = available
                item.save(update_fields=["available_copies", "updated_at"])

        self.stdout.write(self.style.SUCCESS("Seed complete."))
        self.stdout.write("  librarian@lib.com / librarian123")
        self.stdout.write("  member1@lib.com / member123")
        self.stdout.write("  member2@lib.com / member123")

    def _ensure_user(self, username, email, name, role, password):
        user, _ = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "name": name, "role": role},
        )
        changed = []
        if user.email != email:
            user.email = email
            changed.append("email")
        if user.name != name:
            user.name = name
            changed.append("name")
        if user.role != role:
            user.role = role
            changed.append("role")
        if changed:
            user.save(update_fields=changed)
        user.set_password(password)
        user.save(update_fields=["password"])
        return user
