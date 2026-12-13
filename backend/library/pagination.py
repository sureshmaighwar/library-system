"""Pagination used by every list endpoint."""

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .constants import MAX_PAGE_SIZE, PAGE_SIZE


class StandardPagination(PageNumberPagination):
    page_size = PAGE_SIZE
    page_size_query_param = "page_size"
    max_page_size = MAX_PAGE_SIZE

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "pages": self.page.paginator.num_pages,
                "page_size": self.get_page_size(self.request),
                "results": data,
            }
        )
