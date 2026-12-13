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
    from django.conf import settings

    response.delete_cookie(settings.JWT_AUTH_COOKIE, path=settings.JWT_COOKIE_PATH)
    response.delete_cookie(settings.JWT_REFRESH_COOKIE, path=settings.JWT_COOKIE_PATH)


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
    """Drop the auth cookies."""

    permission_classes = [AllowAny]

    def post(self, request):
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
