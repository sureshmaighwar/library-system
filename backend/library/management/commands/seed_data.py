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

ITEMS = [
    ("The Silent Patient", "Alex Michaelides", "Fiction", "9781250229690", 4, 3),
    ("Sapiens", "Yuval Noah Harari", "History", "9780062316097", 5, 2),
    ("Project Hail Mary", "Andy Weir", "Science", "9780593135204", 3, 1),
    ("Clean Code", "Robert C. Martin", "Technology", "9780132350884", 2, 2),
    ("The Design of Everyday Things", "Don Norman", "Arts", "9780465050659", 3, 0),
    ("Educated", "Tara Westover", "History", "9780399590504", 4, 4),
    ("Thinking, Fast and Slow", "Daniel Kahneman", "Science", "9780374533557", 3, 2),
    ("Atomic Habits", "James Clear", "Arts", "9780735211292", 6, 5),
    ("The Pragmatic Programmer", "Andrew Hunt and David Thomas", "Technology", "9780201616224", 2, 1),
    ("Where the Crawdads Sing", "Delia Owens", "Fiction", "9780735219090", 4, 3),
    ("The Midnight Library", "Matt Haig", "Fiction", "9780525559474", 1, 1),
    ("A Brief History of Time", "Stephen Hawking", "Science", "9780553380163", 3, 0),
    ("The Pragmatic Programmer, 20th Anniversary Edition", "David Thomas and Andy Hunt", "Technology", "9780135957059", 2, 2),
    ("The Art of Photography", "Michael Freeman", "Arts", "9781781290450", 2, 1),
    ("Normal People", "Sally Rooney", "Fiction", "9780571334650", 3, 2),
    ("Dune", "Frank Herbert", "Fiction", "9780441013593", 5, 0),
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

        seen_isbn = set()
        created_items = []
        for title, author, category_slug, isbn, total, available in ITEMS:
            if isbn in seen_isbn:
                continue
            seen_isbn.add(isbn)
            category = categories[category_slug.lower()]
            item, created = Item.objects.get_or_create(
                isbn=isbn,
                defaults={
                    "title": title,
                    "author": author,
                    "category": category,
                    "total_copies": total,
                    "available_copies": available,
                    "low_stock_threshold": 2,
                },
            )
            created_items.append((item, created))

        # One overdue loan for member1, so the overdue paths have data.
        overdue_item = next(
            (item for item, _ in created_items if item.title == "Project Hail Mary"),
            created_items[0][0],
        )
        if not Loan.objects.filter(user=member1, item=overdue_item).exists():
            now = timezone.now()
            overdue = Loan.objects.create(
                user=member1,
                item=overdue_item,
                borrowed_at=now - timedelta(days=18),
                due_date=now - timedelta(days=4),
                status=STATUS_OVERDUE,
            )
            overdue_item.available_copies = max(overdue_item.available_copies - 1, 0)
            overdue_item.save(update_fields=["available_copies", "updated_at"])
            StockLog.objects.create(
                item=overdue_item,
                item_title=overdue_item.title,
                item_isbn=overdue_item.isbn,
                changed_by=member1,
                action=STOCK_BORROWED,
                quantity=-1,
                reason="Seeded overdue loan",
            )

        # One active loan for member2 so the dashboard is not empty.
        active_item = next(
            (item for item, _ in created_items if item.title == "Educated"),
            created_items[1][0],
        )
        if not Loan.objects.filter(user=member2, item=active_item).exists():
            now = timezone.now()
            Loan.objects.create(
                user=member2,
                item=active_item,
                borrowed_at=now - timedelta(days=3),
                due_date=now + timedelta(days=11),
                status=STATUS_ACTIVE,
            )
            active_item.available_copies = max(active_item.available_copies - 1, 0)
            active_item.save(update_fields=["available_copies", "updated_at"])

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
