"""Serializers for the library API."""

import re
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers

from .constants import (
    DEFAULT_LOW_STOCK_THRESHOLD,
    LOAN_DAYS,
    OPEN_LOAN_STATUSES,
    ROLE_LIBRARIAN,
    ROLE_MEMBER,
)
from .models import (
    Category,
    FinePayment,
    Item,
    Loan,
    Notification,
    Reservation,
    StockLog,
    User,
)

UserModel = get_user_model()


def derive_username(email: str) -> str:
    """Build a unique username from an email address.

    The local part of the email is used as the base. When it is already
    taken, a short numeric suffix is appended until the name is free.
    """
    base = re.sub(r"[^a-zA-Z0-9_.-]", "", email.split("@")[0])[:140] or "member"
    candidate = base
    suffix = 1
    while UserModel.objects.filter(username__iexact=candidate).exists():
        suffix += 1
        candidate = f"{base}{suffix}"
    return candidate


# --- Users -----------------------------------------------------------------


class UserSerializer(serializers.ModelSerializer):
    """Public shape of a user. Never includes the password hash."""

    open_loans = serializers.IntegerField(read_only=True)

    class Meta:
        model = UserModel
        fields = [
            "id",
            "username",
            "name",
            "email",
            "role",
            "open_loans",
            "date_joined",
        ]
        read_only_fields = ["id", "role", "date_joined", "open_loans"]


class RegisterSerializer(serializers.ModelSerializer):
    """Registration always creates a member.

    ``username`` is optional. When it is missing one is derived from the
    email address, which keeps the signup form to the fields a person
    actually types: name, email and password.
    """

    username = serializers.CharField(required=False, allow_blank=True, max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = UserModel
        fields = ["id", "username", "name", "email", "password"]

    def validate_email(self, value):
        if UserModel.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate_username(self, value):
        value = (value or "").strip()
        if value and UserModel.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is taken.")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        email = validated_data["email"]
        username = validated_data.get("username") or derive_username(email)
        user = UserModel(
            username=username,
            name=validated_data.get("name", ""),
            email=email,
            role=ROLE_MEMBER,
        )
        user.set_password(password)
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


# --- Catalogue -------------------------------------------------------------


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "description"]


class ItemSerializer(serializers.ModelSerializer):
    """A catalogue title.

    The category is sent as its name. A name that does not exist yet creates
    the category, which keeps the catalogue form simple.
    """

    category = serializers.CharField(required=False, allow_blank=True)
    category_detail = CategorySerializer(source="category", read_only=True)
    category_id = serializers.IntegerField(write_only=True, required=False)
    is_available = serializers.BooleanField(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    copies_on_loan = serializers.IntegerField(read_only=True)

    class Meta:
        model = Item
        fields = [
            "id",
            "title",
            "author",
            "category",
            "category_detail",
            "category_id",
            "isbn",
            "description",
            "cover_image",
            "total_copies",
            "available_copies",
            "low_stock_threshold",
            "is_available",
            "is_low_stock",
            "copies_on_loan",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "available_copies",
            "created_at",
            "updated_at",
        ]

    def _resolve_category(self, attrs):
        """Find the category by id or by name, creating it if needed."""
        category_id = attrs.pop("category_id", None)
        name = attrs.pop("category", None)

        if category_id:
            category = Category.objects.filter(pk=category_id).first()
            if category is None:
                raise serializers.ValidationError(
                    {"category_id": ["No such category."]}
                )
            attrs["category"] = category
            return attrs

        if name:
            slug = name.strip().lower().replace(" ", "-")
            category, _ = Category.objects.get_or_create(
                slug=slug,
                defaults={"name": name.strip()},
            )
            attrs["category"] = category
            return attrs

        if self.instance is None:
            raise serializers.ValidationError({"category": ["Choose a category."]})
        return attrs

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["category"] = instance.category.name if instance.category else ""
        return data

    def validate_isbn(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("ISBN is required.")
        return value

    def validate_total_copies(self, value):
        if value < 1:
            raise serializers.ValidationError("A title needs at least one copy.")
        return value

    def validate_low_stock_threshold(self, value):
        if value < 0:
            raise serializers.ValidationError("Low stock threshold cannot be negative.")
        return value

    def validate(self, attrs):
        attrs = self._resolve_category(attrs)
        # A librarian may raise or lower total stock, but available copies can
        # never exceed the number of copies the library owns.
        total = attrs.get("total_copies")
        if total is not None and self.instance:
            if total < self.instance.copies_on_loan:
                raise serializers.ValidationError(
                    "Total copies cannot be lower than the copies currently on loan."
                )
        return attrs


class RestockSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class StockLogSerializer(serializers.ModelSerializer):
    changed_by = serializers.CharField(source="changed_by.username", read_only=True)

    class Meta:
        model = StockLog
        fields = [
            "id",
            "item",
            "item_title",
            "item_isbn",
            "changed_by",
            "action",
            "quantity",
            "reason",
            "created_at",
        ]


# --- Loans -----------------------------------------------------------------


class LoanSerializer(serializers.ModelSerializer):
    item = ItemSerializer(read_only=True)
    user = UserSerializer(read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)
    has_unpaid_fine = serializers.BooleanField(read_only=True)

    class Meta:
        model = Loan
        fields = [
            "id",
            "user",
            "item",
            "borrowed_at",
            "due_date",
            "returned_at",
            "fine_amount",
            "fine_paid",
            "renewed",
            "status",
            "is_overdue",
            "has_unpaid_fine",
        ]


class BorrowSerializer(serializers.Serializer):
    item_id = serializers.IntegerField(min_value=1)


class ReturnSerializer(serializers.Serializer):
    loan_id = serializers.IntegerField(min_value=1)


class RenewSerializer(serializers.Serializer):
    loan_id = serializers.IntegerField(min_value=1)


class PayFineSerializer(serializers.Serializer):
    loan_id = serializers.IntegerField(min_value=1)


class FinePaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinePayment
        fields = ["id", "loan", "amount", "created_at"]


# --- Reservations ----------------------------------------------------------


class ReservationSerializer(serializers.ModelSerializer):
    item = ItemSerializer(read_only=True)
    user = UserSerializer(read_only=True)

    class Meta:
        model = Reservation
        fields = [
            "id",
            "user",
            "item",
            "position",
            "status",
            "created_at",
            "fulfilled_at",
        ]


class ReserveSerializer(serializers.Serializer):
    item_id = serializers.IntegerField(min_value=1)


# --- Notifications ---------------------------------------------------------


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "body", "is_read", "created_at"]
