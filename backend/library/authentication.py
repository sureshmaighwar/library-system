"""Custom DRF authentication that reads the JWT from an httpOnly cookie.

Tokens are never exposed to JavaScript. Because the browser sends the cookie
automatically, every state changing request must also prove it is not a
cross site request using the double submit cookie pattern (``csrftoken``
cookie + ``X-CSRFToken`` header).

The check itself lives in ``core.csrf.CsrfProtectionMiddleware`` so that it
also covers the endpoints nobody is signed in to, such as sign in.
"""

from django.conf import settings
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.tokens import AccessToken, Token


def token_is_revoked(token: Token) -> bool:
    """Whether the token was revoked by a logout."""
    jti = token.payload.get("jti")
    if not jti:
        return False
    return BlacklistedToken.objects.filter(token__jti=jti).exists()


def revoke_token(token: Token, user=None) -> None:
    """Put a token on the blacklist so it can no longer be used.

    ``simplejwt`` only blacklists refresh tokens out of the box, but the
    access token is the one that lives in the browser cookie and travels
    with every request. Revoking it is what makes a logout final.
    """
    from datetime import datetime, timezone as dt_timezone

    from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

    jti = token.payload.get("jti")
    if not jti:
        return

    expires_at = token.payload.get("exp")
    outstanding, _ = OutstandingToken.objects.get_or_create(
        jti=jti,
        defaults={
            "user": user,
            "created_at": datetime.now(dt_timezone.utc),
            "token": str(token),
            "expires_at": datetime.fromtimestamp(expires_at, dt_timezone.utc),
        },
    )
    BlacklistedToken.objects.get_or_create(token=outstanding)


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

        # A revoked token is rejected even though it has not expired yet.
        if token_is_revoked(validated_token):
            raise AuthenticationFailed("This session has been signed out.")

        user = self.get_user(validated_token)
        return (user, validated_token)


__all__ = [
    "AccessToken",
    "CookieJWTAuthentication",
    "revoke_token",
    "token_is_revoked",
]
