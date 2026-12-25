import httpx
from redis.exceptions import RedisError
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .countries import flag_url, get_countries
from .services import submit


class CountryListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        try:
            countries = get_countries()
        except (httpx.HTTPError, RedisError, ValueError):
            return Response(
                {"detail": "Country list temporarily unavailable."}, status=503
            )
        return Response(
            [
                {
                    "code": code,
                    "name": name,
                    "flag_url": flag_url(code),
                }
                for code, name in sorted(
                    countries.items(), key=lambda pair: pair[1].casefold()
                )
            ]
        )


class AnswerView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request, join_token):
        SessionAuthentication().enforce_csrf(request)
        result = submit(
            request.session,
            join_token,
            request.data.get("question_id"),
            request.data.get("choice"),
        )
        if "error" in result:
            return Response({"detail": result["error"]}, status=409)
        return Response(result)
