"""Custom DRF authentication that reads the JWT from an httpOnly cookie.

Tokens are never exposed to JavaScript. Because the browser sends the cookie
automatically, every state changing request must also prove it is not a
cross site request using the double submit cookie pattern (``csrftoken``
cookie + ``X-CSRFToken`` header).

The check itself lives in ``core.csrf.CsrfProtectionMiddleware`` so that it
also covers the endpoints nobody is signed in to, such as sign in.
"""

from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate from the ``access_token`` cookie, falling back to Bearer."""

    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.JWT_AUTH_COOKIE)
        if raw_token is None:
            header = request.META.get("HTTP_AUTHORIZATION")
            if header and header.startswith("Bearer "):
                raw_token = header[7:]
            else:
                return None

        validated_token = self.get_validated_token(raw_token)
        user = self.get_user(validated_token)
        return (user, validated_token)
