"""Reservation queue endpoints."""

from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Reservation
from ..permissions import IsLibrarian, IsMemberOnly
from ..serializers import ReserveSerializer, ReservationSerializer
from ..services import LibraryError, cancel_reservation, reserve_item


class ReserveView(APIView):
    """Join the FIFO queue for a title with no copies on the shelf."""

    permission_classes = [IsMemberOnly]

    def post(self, request):
        serializer = ReserveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            reservation = reserve_item(
                user=request.user,
                item_id=serializer.validated_data["item_id"],
            )
        except LibraryError as exc:
            payload = {"error": exc.message}
            if exc.code:
                payload["code"] = exc.code
            return Response(payload, status=exc.status_code)
        return Response(ReservationSerializer(reservation).data, status=201)


class MyReservationsView(APIView):
    """The signed in member's queue places."""

    permission_classes = [IsMemberOnly]

    def get(self, request):
        reservations = (
            Reservation.objects.select_related("item", "item__category", "user")
            .filter(user=request.user)
            .order_by("-created_at")
        )
        return Response(ReservationSerializer(reservations, many=True).data)


class CancelReservationView(APIView):
    """Leave the queue."""

    permission_classes = [IsMemberOnly]

    def post(self, request, pk):
        try:
            reservation = cancel_reservation(
                user=request.user, reservation_id=pk
            )
        except LibraryError as exc:
            payload = {"error": exc.message}
            if exc.code:
                payload["code"] = exc.code
            return Response(payload, status=exc.status_code)
        return Response(ReservationSerializer(reservation).data)


class ItemReservationsView(ListAPIView):
    """The queue for a title, front of the line first."""

    serializer_class = ReservationSerializer
    permission_classes = [IsLibrarian]

    def get_queryset(self):
        return Reservation.objects.select_related("item", "user").filter(
            item_id=self.kwargs["pk"]
        )
