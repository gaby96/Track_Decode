from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse


class HostAuthenticationTests(TestCase):
    def setUp(self) -> None:
        user_model = get_user_model()
        self.host = user_model.objects.create_user(
            username="quiz-host",
            password="test-pass-123",
        )
        self.client = Client(enforce_csrf_checks=True)

    def get_csrf_token(self) -> str:
        response = self.client.get(reverse("games:csrf-token"))
        self.assertEqual(response.status_code, 200)
        return response.json()["csrfToken"]

    def test_session_reports_anonymous_user(self) -> None:
        response = self.client.get(reverse("accounts:host-session"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"authenticated": False, "user": None},
        )

    def test_login_requires_csrf_token(self) -> None:
        response = self.client.post(
            reverse("accounts:host-login"),
            data={
                "username": "quiz-host",
                "password": "test-pass-123",
            },
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_host_can_login_check_session_and_logout(self) -> None:
        csrf_token = self.get_csrf_token()
        login_response = self.client.post(
            reverse("accounts:host-login"),
            data={
                "username": "quiz-host",
                "password": "test-pass-123",
            },
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(login_response.status_code, 200)
        login_data = login_response.json()
        self.assertTrue(login_data["authenticated"])
        self.assertEqual(login_data["user"]["username"], "quiz-host")
        self.assertTrue(login_data["csrfToken"])

        session_response = self.client.get(reverse("accounts:host-session"))
        self.assertEqual(session_response.status_code, 200)
        self.assertTrue(session_response.json()["authenticated"])

        games_response = self.client.get(reverse("games:game-list-create"))
        self.assertEqual(games_response.status_code, 200)

        logout_response = self.client.post(
            reverse("accounts:host-logout"),
            HTTP_X_CSRFTOKEN=login_data["csrfToken"],
        )
        self.assertEqual(logout_response.status_code, 200)
        self.assertFalse(logout_response.json()["authenticated"])

        logged_out_session = self.client.get(reverse("accounts:host-session"))
        self.assertFalse(logged_out_session.json()["authenticated"])

    def test_login_rejects_invalid_credentials(self) -> None:
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            reverse("accounts:host-login"),
            data={
                "username": "quiz-host",
                "password": "wrong-password",
            },
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["detail"],
            "The username or password is incorrect.",
        )
