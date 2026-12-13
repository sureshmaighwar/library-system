"""Borrow, return, renew and fine payment endpoints."""

from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Loan
from ..permissions import IsLibrarian, IsMemberOnly
from ..serializers import (
    BorrowSerializer,
    LoanSerializer,
    PayFineSerializer,
    RenewSerializer,
    ReturnSerializer,
)
from ..services import (
    LibraryError,
    borrow_item,
    mark_fine_paid,
    renew_loan,
    return_loan,
)


def _handle(exc):
    """Turn a domain error into a clean response."""
    from rest_framework import status

    payload = {"error": exc.message}
    if exc.code:
        payload["code"] = exc.code
    return Response(payload, status=exc.status_code)


class BorrowView(APIView):
    """Borrow a copy. Members only."""

    permission_classes = [IsMemberOnly]

    def post(self, request):
        serializer = BorrowSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            loan = borrow_item(
                user=request.user,
                item_id=serializer.validated_data["item_id"],
            )
        except LibraryError as exc:
            return _handle(exc)
        return Response(LoanSerializer(loan).data, status=201)


class ReturnView(APIView):
    """Return a loan. Librarians only."""

    permission_classes = [IsLibrarian]

    def post(self, request):
        serializer = ReturnSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            loan = return_loan(
                loan_id=serializer.validated_data["loan_id"],
                librarian=request.user,
            )
        except LibraryError as exc:
            return _handle(exc)
        return Response(LoanSerializer(loan).data)


class RenewView(APIView):
    """Extend an active loan by another two weeks, once."""

    permission_classes = [IsMemberOnly]

    def post(self, request):
        serializer = RenewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            loan = renew_loan(
                loan_id=serializer.validated_data["loan_id"],
                member=request.user,
            )
        except LibraryError as exc:
            return _handle(exc)
        return Response(LoanSerializer(loan).data)


class PayFineView(APIView):
    """Mark a fine as settled. Librarians only."""

    permission_classes = [IsLibrarian]

    def post(self, request):
        serializer = PayFineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            loan = mark_fine_paid(
                loan_id=serializer.validated_data["loan_id"],
                librarian=request.user,
            )
        except LibraryError as exc:
            return _handle(exc)
        return Response(LoanSerializer(loan).data)


class MyLoansView(APIView):
    """The signed in member's loans, split into open and returned."""

    permission_classes = [IsMemberOnly]

    def get(self, request):
        loans = (
            Loan.objects.select_related("item", "user", "item__category")
            .filter(user=request.user)
            .order_by("-borrowed_at")
        )
        data = LoanSerializer(loans, many=True).data
        return Response(
            {
                "open": [loan for loan in data if loan["status"] in ("ACTIVE", "OVERDUE")],
                "returned": [loan for loan in data if loan["status"] == "RETURNED"],
            }
        )


class AllLoansView(APIView):
    """Every loan on the system. Librarians only."""

    permission_classes = [IsLibrarian]

    def get(self, request):
        status_filter = request.query_params.get("status")

        loans = Loan.objects.select_related("item", "user", "item__category").all()

        if status_filter == "open":
            loans = loans.filter(status__in=("ACTIVE", "OVERDUE"))
        elif status_filter == "returned":
            loans = loans.filter(status="RETURNED")
        elif status_filter == "overdue":
            loans = loans.filter(status="OVERDUE")
        elif status_filter:
            loans = loans.filter(status=status_filter.upper())

        search = request.query_params.get("search", "").strip()
        if search:
            from django.db.models import Q

            loans = loans.filter(
                Q(user__name__icontains=search)
                | Q(user__email__icontains=search)
                | Q(item__title__icontains=search)
            )

        return Response(LoanSerializer(loans, many=True).data)


class OverdueLoansView(APIView):
    """Overdue loans with their days late and current fine."""

    permission_classes = [IsLibrarian]

    def get(self, request):
        from django.utils import timezone

        from ..services import calculate_fine

        loans = (
            Loan.objects.select_related("item", "user")
            .filter(status__in=("OVERDUE", "ACTIVE"), returned_at__isnull=True)
        )
        now = timezone.now()
        payload = []
        for loan in loans:
            if loan.due_date >= now:
                continue
            days = (now - loan.due_date).days + 1
            payload.append(
                {
                    **LoanSerializer(loan).data,
                    "days_overdue": days,
                    "current_fine": str(calculate_fine(loan.due_date, now)),
                }
            )
        return Response(payload)
