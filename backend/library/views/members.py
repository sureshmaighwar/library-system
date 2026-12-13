"""Member directory (librarian only) and in-app notifications."""

from django.db.models import Count, Q
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Loan, Notification, User
from ..permissions import IsLibrarian, IsMemberOrLibrarian
from ..serializers import LoanSerializer, NotificationSerializer, UserSerializer


class MemberListView(ListAPIView):
    """The member directory, for the librarian desk."""

    serializer_class = UserSerializer
    permission_classes = [IsLibrarian]

    def get_queryset(self):
        queryset = User.objects.all()

        role = self.request.query_params.get("role")
        if role:
            queryset = queryset.filter(role=role.upper())

        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(email__icontains=search)
                | Q(username__icontains=search)
            )

        return queryset.order_by("name", "username")


class MemberDetailView(APIView):
    """One member with their loan history."""

    permission_classes = [IsLibrarian]

    def get(self, request, pk):
        member = User.objects.filter(pk=pk).first()
        if member is None:
            return Response({"error": "No such member."}, status=404)

        loans = (
            Loan.objects.select_related("item")
            .filter(user=member)
            .order_by("-borrowed_at")
        )
        open_count = loans.filter(status__in=("ACTIVE", "OVERDUE")).count()

        return Response(
            {
                **UserSerializer(member).data,
                "open_loans": open_count,
                "loans": LoanSerializer(loans, many=True).data,
            }
        )


class NotificationListView(ListAPIView):
    """Notifications for the signed in user."""

    serializer_class = NotificationSerializer
    permission_classes = [IsMemberOrLibrarian]
    pagination_class = None

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

    def get(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        unread = request.query_params.get("unread")
        if unread == "true":
            queryset = queryset.filter(is_read=False)
        serializer = self.get_serializer(queryset, many=True)
        return Response(
            {
                "results": serializer.data,
                "unread_count": Notification.objects.filter(
                    user=request.user, is_read=False
                ).count(),
            }
        )


class MarkNotificationReadView(APIView):
    """Mark one notification as read."""

    permission_classes = [IsMemberOrLibrarian]

    def post(self, request, pk):
        notification = Notification.objects.filter(pk=pk, user=request.user).first()
        if notification is None:
            return Response({"error": "No such notification."}, status=404)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)
