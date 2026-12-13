"""Dashboard aggregates for the librarian desk."""

from decimal import Decimal

from django.db.models import F, Sum
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Item, Loan, Notification, Reservation
from ..permissions import IsLibrarian
from ..serializers import LoanSerializer


class LibrarianDashboardView(APIView):
    """Counters and a recent activity feed for the librarian dashboard."""

    permission_classes = [IsLibrarian]

    def get(self, request):
        today = Loan.objects.count()
        total_items = Item.objects.count()
        copies_on_loan = Loan.objects.filter(
            status__in=("ACTIVE", "OVERDUE")
        ).count()
        overdue_count = Loan.objects.filter(status="OVERDUE").count()

        low_stock = (
            Item.objects.filter(available_copies__lte=F("low_stock_threshold"))
            .order_by("available_copies", "title")
        )

        total_unpaid_fines = (
            Loan.objects.filter(fine_paid=False)
            .exclude(fine_amount=Decimal("0.00"))
            .aggregate(total=Sum("fine_amount"))["total"]
            or Decimal("0.00")
        )

        recent = (
            Loan.objects.select_related("user", "item")
            .order_by("-borrowed_at")[:8]
        )

        return Response(
            {
                "total_items": total_items,
                "total_copies": Item.objects.aggregate(s=Sum("total_copies"))["s"] or 0,
                "copies_on_loan": copies_on_loan,
                "overdue_loans_count": overdue_count,
                "low_stock_items_count": low_stock.count(),
                "total_unpaid_fines": str(total_unpaid_fines),
                "total_loans": today,
                "open_reservations": Reservation.objects.filter(status="OPEN").count(),
                "low_stock_items": [
                    {
                        "id": item.id,
                        "title": item.title,
                        "author": item.author,
                        "available_copies": item.available_copies,
                        "low_stock_threshold": item.low_stock_threshold,
                    }
                    for item in low_stock[:10]
                ],
                "recent_activity": [
                    {
                        **LoanSerializer(loan).data,
                        "activity": (
                            "returned"
                            if loan.status == "RETURNED"
                            else "borrowed"
                        ),
                    }
                    for loan in recent
                ],
            }
        )
