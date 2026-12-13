"""Catalogue endpoints: categories, items, restock and stock logs."""

from django.db.models import Q
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import Category, Item, Loan, StockLog
from ..permissions import IsLibrarianOrReadOnly, IsMemberOrLibrarian
from ..serializers import (
    CategorySerializer,
    ItemSerializer,
    RestockSerializer,
    StockLogSerializer,
)
from ..services import LibraryError, restock_item, update_item, update_stock_log


class CategoryListView(ListAPIView):
    """Every category, for filter menus."""

    serializer_class = CategorySerializer
    permission_classes = [IsMemberOrLibrarian]
    pagination_class = None

    def get_queryset(self):
        return Category.objects.all()


class ItemListView(ListAPIView):
    """Search and filter the catalogue.

    Query parameters:
        ``search``      title or author contains
        ``category``    category id
        ``available``   ``true`` only titles with a copy on the shelf
        ``page``        page number
    """

    serializer_class = ItemSerializer
    permission_classes = [IsLibrarianOrReadOnly]

    def get_queryset(self):
        queryset = Item.objects.select_related("category").all()

        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(author__icontains=search)
            )

        category = self.request.query_params.get("category")
        if category:
            queryset = queryset.filter(category_id=category)

        if self.request.query_params.get("available") == "true":
            queryset = queryset.filter(available_copies__gt=0)

        return queryset.order_by("title", "id")

    def post(self, request):
        """Add a new title to the catalogue. Librarians only."""
        serializer = ItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        # A brand new title starts fully available.
        item.available_copies = item.total_copies
        item.save(update_fields=["available_copies", "updated_at"])
        return Response(ItemSerializer(item).data, status=status.HTTP_201_CREATED)


class ItemDetailView(APIView):
    """Read, update or delete a single title."""

    permission_classes = [IsLibrarianOrReadOnly]

    def get_object(self, pk):
        try:
            return Item.objects.select_related("category").get(pk=pk)
        except Item.DoesNotExist:
            raise LibraryError("That title does not exist.", code="item_not_found")

    def get(self, request, pk):
        return Response(ItemSerializer(self.get_object(pk)).data)

    def put(self, request, pk):
        item = self.get_object(pk)
        serializer = ItemSerializer(item, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = update_item(item_id=item.id, validated_data=serializer.validated_data)
        return Response(ItemSerializer(item).data)

    def patch(self, request, pk):
        return self.put(request, pk)

    def delete(self, request, pk):
        item = self.get_object(pk)
        if Loan.objects.filter(item=item, status__in=("ACTIVE", "OVERDUE")).exists():
            raise LibraryError(
                "This title has open loans and cannot be deleted.",
                code="has_open_loans",
            )
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RestockView(APIView):
    """Add copies to the shelf and record the movement."""

    permission_classes = [IsLibrarianOrReadOnly]

    def post(self, request, pk):
        serializer = RestockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = restock_item(
            item_id=pk,
            quantity=serializer.validated_data["quantity"],
            reason=serializer.validated_data.get("reason", ""),
            librarian=request.user,
        )
        return Response(ItemSerializer(item).data, status=status.HTTP_201_CREATED)


class StockAdjustmentView(APIView):
    """Record a manual stock change: added, lost or damaged."""

    permission_classes = [IsLibrarianOrReadOnly]

    def post(self, request, pk):
        serializer = RestockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action = request.data.get("action", "ADDED").upper()
        item = update_stock_log(
            item_id=pk,
            action=action,
            quantity=serializer.validated_data["quantity"],
            reason=serializer.validated_data.get("reason", ""),
            librarian=request.user,
        )
        return Response(ItemSerializer(item).data, status=status.HTTP_201_CREATED)


class StockLogListView(ListAPIView):
    """The stock audit trail."""

    serializer_class = StockLogSerializer
    permission_classes = [IsLibrarianOrReadOnly]

    def get_queryset(self):
        queryset = StockLog.objects.select_related("changed_by", "item").all()
        item_id = self.request.query_params.get("item")
        if item_id:
            queryset = queryset.filter(item_id=item_id)
        return queryset
