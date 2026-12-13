"""CSRF protection for the API.

The API authenticates with an httpOnly cookie, so a cross site request would
otherwise carry the session along. Two things stop that:

* the session cookie is ``SameSite=Lax``, so a cross site POST does not send
  it at all, and
* every unsafe request has to prove it is not a cross site request with the
  double submit pattern: the ``csrftoken`` cookie is echoed back in the
  ``X-CSRFToken`` header.

A third party page can make the browser send the cookie, but it can never
read it, so it can never fill in the header. That is what makes the check
work.

The middleware also hands out the cookie in the first place. Django only
writes it for views that opt into the CSRF protection, and the REST API
views are exempt.
"""

import hmac

from django.conf import settings
from django.http import HttpResponseForbidden
from django.middleware.csrf import get_token

SAFE_METHODS = ("GET", "HEAD", "OPTIONS", "TRACE")

#: Only the API is protected this way. The Django admin uses Django's own
#: CSRF machinery and must not be touched.
PROTECTED_PREFIX = "/api/"


def _token_matches(cookie_token, header_token):
    return hmac.compare_digest(str(cookie_token), str(header_token))


class CsrfProtectionMiddleware:
    """Double submit CSRF protection for the API, plus the cookie."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        name = settings.CSRF_COOKIE_NAME
        has_cookie = bool(request.COOKIES.get(name))

        if not has_cookie:
            # Creates the secret and flags the response so that Django's
            # CsrfViewMiddleware writes the cookie on the way out.
            get_token(request)

        if (
            settings.JWT_COOKIE_CSRF_PROTECT
            and request.path.startswith(PROTECTED_PREFIX)
            and request.method not in SAFE_METHODS
            and not getattr(request, "_dont_enforce_csrf_checks", False)
        ):
            cookie_token = request.COOKIES.get(name)
            header_token = request.META.get("HTTP_X_CSRFTOKEN")
            if not cookie_token or not header_token:
                return self._reject("CSRF token missing.")
            if not _token_matches(cookie_token, header_token):
                return self._reject("CSRF token invalid.")

        return self.get_response(request)

    @staticmethod
    def _reject(message):
        return HttpResponseForbidden(
            '{"error": "%s"}' % message, content_type="application/json"
        )
