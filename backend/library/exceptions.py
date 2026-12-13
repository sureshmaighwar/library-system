"""A DRF exception handler that returns a consistent error envelope.

Every failure looks the same to the client::

    {"error": "message", "details": {...optional...}}
"""

import logging

from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    """Convert any exception into the ``{"error": ...}`` shape."""
    from .errors import LibraryError

    if isinstance(exc, LibraryError):
        payload = {"error": exc.message}
        if exc.code:
            payload["code"] = exc.code
        return Response(payload, status=exc.status_code)

    if isinstance(exc, DjangoValidationError):
        exc = exceptions.ValidationError(detail=getattr(exc, "messages", [str(exc)]))
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()

    response = drf_exception_handler(exc, context)

    if response is None:
        # Unhandled server error: log the traceback, return a clean message.
        logger.exception("Unhandled API error", exc_info=exc)
        return Response(
            {"error": "Something went wrong. Please try again."},
            status=500,
        )

    data = response.data
    message = _extract_message(data)

    payload = {"error": message}
    details = _extract_details(data)
    if details:
        payload["details"] = details

    response.data = payload
    return response


def _extract_message(data):
    if isinstance(data, dict):
        if "error" in data and isinstance(data["error"], str):
            return data["error"]
        if "detail" in data:
            return _stringify(data["detail"])
        for key, value in data.items():
            if isinstance(value, (list, str)):
                return _stringify(value)
        return "Request failed."
    return _stringify(data)


def _extract_details(data):
    if not isinstance(data, dict):
        return {}
    details = {k: v for k, v in data.items() if k not in ("detail",)}
    if not details:
        return {}
    return details


def _stringify(value):
    if isinstance(value, (list, tuple)):
        return " ".join(str(v) for v in value)
    return str(value)
