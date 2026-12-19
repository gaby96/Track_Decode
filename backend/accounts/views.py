from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import HostLoginSerializer


class HostSessionView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request: Request) -> Response:
        if not request.user.is_authenticated:
            return Response(
                {"authenticated": False, "user": None},
                status=status.HTTP_200_OK,
            )

        return Response(
            {
                "authenticated": True,
                "user": {
                    "username": request.user.get_username(),
                },
            },
            status=status.HTTP_200_OK,
        )


class HostLoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()

    def post(self, request: Request) -> Response:
        SessionAuthentication().enforce_csrf(request)
        serializer = HostLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            request=request._request,
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
        )

        if user is None:
            return Response(
                {"detail": "The username or password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        login(request._request, user)

        return Response(
            {
                "authenticated": True,
                "user": {"username": user.get_username()},
                "csrfToken": get_token(request._request),
            },
            status=status.HTTP_200_OK,
        )


class HostLogoutView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request: Request) -> Response:
        SessionAuthentication().enforce_csrf(request)
        logout(request._request)

        return Response(
            {
                "authenticated": False,
                "user": None,
                "csrfToken": get_token(request._request),
            },
            status=status.HTTP_200_OK,
        )
