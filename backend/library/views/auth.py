"""Authentication views: register, login, refresh, logout, session."""

from django.contrib.auth import get_user_model
from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from ..serializers import LoginSerializer, RegisterSerializer, UserSerializer

UserModel = get_user_model()


def issue_tokens(user):
    """Create an access/refresh pair that also carries the role and name."""
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    refresh["name"] = user.display_name
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


def set_auth_cookies(response, tokens):
    """Store the tokens in httpOnly cookies.

    JavaScript can never read them, which removes the XSS token theft vector
    entirely.
    """
    from django.conf import settings

    response.set_cookie(
        settings.JWT_AUTH_COOKIE,
        tokens["access"],
        httponly=True,
        secure=settings.JWT_COOKIE_SECURE,
        samesite=settings.JWT_COOKIE_SAMESITE,
        path=settings.JWT_COOKIE_PATH,
        max_age=int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
    )
    response.set_cookie(
        settings.JWT_REFRESH_COOKIE,
        tokens["refresh"],
        httponly=True,
        secure=settings.JWT_COOKIE_SECURE,
        samesite=settings.JWT_COOKIE_SAMESITE,
        path=settings.JWT_COOKIE_PATH,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
    )


def clear_auth_cookies(response):
    """Remove the auth cookies.

    The attributes have to match the ones the cookies were written with.
    A browser matches a cookie on its name, domain and path, but the
    ``HttpOnly`` flag still decides whether a client treats it as the same
    cookie, so the deletion is written with the full attribute set.
    """
    from django.conf import settings

    for name in (settings.JWT_AUTH_COOKIE, settings.JWT_REFRESH_COOKIE):
        response.set_cookie(
            name,
            "",
            httponly=True,
            secure=settings.JWT_COOKIE_SECURE,
            samesite=settings.JWT_COOKIE_SAMESITE,
            path=settings.JWT_COOKIE_PATH,
            max_age=0,
            expires="Thu, 01 Jan 1970 00:00:00 GMT",
        )


class RegisterView(APIView):
    """Create a member account and sign the new user in."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        tokens = issue_tokens(user)
        response = Response(
            {
                "user": UserSerializer(user).data,
                "access": tokens["access"],
                "refresh": tokens["refresh"],
            },
            status=status.HTTP_201_CREATED,
        )
        set_auth_cookies(response, tokens)
        return response


class LoginView(APIView):
    """Exchange email and password for a token pair."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].lower()
        password = serializer.validated_data["password"]

        user = UserModel.objects.filter(email__iexact=email).first()
        if user is None or not user.check_password(password):
            return Response(
                {"error": "Incorrect email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = issue_tokens(user)
        response = Response(
            {
                "user": UserSerializer(user).data,
                "access": tokens["access"],
                "refresh": tokens["refresh"],
            },
            status=status.HTTP_200_OK,
        )
        set_auth_cookies(response, tokens)
        return response


class LogoutView(APIView):
    """Revoke the session.

    Clearing the cookies alone would not be enough: a token that was copied
    before the logout would stay usable until it expires. Both tokens are
    therefore added to the blacklist, so the session really ends here.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        from django.conf import settings

        from rest_framework_simplejwt.exceptions import TokenError
        from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

        from ..authentication import revoke_token

        for cookie_name, token_class in (
            (settings.JWT_REFRESH_COOKIE, RefreshToken),
            (settings.JWT_AUTH_COOKIE, AccessToken),
        ):
            raw_token = request.COOKIES.get(cookie_name)
            if not raw_token:
                continue
            try:
                token = token_class(raw_token)
            except TokenError:
                # An expired or already revoked token needs no revoking.
                continue
            revoke_token(token, request.user if request.user.is_authenticated else None)

        response = Response({"ok": True})
        clear_auth_cookies(response)
        return response


class SessionView(APIView):
    """Return the signed in user, or 401 when there is no session."""

    permission_classes = [AllowAny]

    def get(self, request):
        if not request.user or not request.user.is_authenticated:
            return Response(
                {"error": "Not signed in."}, status=status.HTTP_401_UNAUTHORIZED
            )
        return Response({"user": UserSerializer(request.user).data})


class RefreshView(APIView):
    """Swap the refresh cookie for a fresh access token."""

    permission_classes = [AllowAny]

    def post(self, request):
        from django.conf import settings

        raw_token = request.COOKIES.get(settings.JWT_REFRESH_COOKIE)
        if not raw_token:
            return Response(
                {"error": "No refresh token."}, status=status.HTTP_401_UNAUTHORIZED
            )
        try:
            refresh = RefreshToken(raw_token)
            user = UserModel.objects.get(pk=refresh["user_id"])
        except (TokenError, UserModel.DoesNotExist, KeyError):
            return Response(
                {"error": "The refresh token is no longer valid."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = issue_tokens(user)
        response = Response(
            {
                "user": UserSerializer(user).data,
                "access": tokens["access"],
                "refresh": tokens["refresh"],
            }
        )
        set_auth_cookies(response, tokens)
        return response
