"""Role based permission classes."""

from rest_framework.permissions import BasePermission, SAFE_METHODS

from .constants import ROLE_LIBRARIAN


class IsLibrarian(BasePermission):
    """Only librarians may pass."""

    message = "Only librarians can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == ROLE_LIBRARIAN
        )


class IsMemberOrLibrarian(BasePermission):
    """Any signed in user may pass."""

    message = "You must be signed in to perform this action."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsMemberOnly(BasePermission):
    """Members only. Librarians cannot borrow on a member's behalf."""

    message = "Only members can perform this action."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role != ROLE_LIBRARIAN
        )


class IsLibrarianOrReadOnly(BasePermission):
    """Anyone may read; only librarians may write."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == ROLE_LIBRARIAN
        )
