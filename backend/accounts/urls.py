from django.urls import path

from .views import HostLoginView, HostLogoutView, HostSessionView

app_name = "accounts"

urlpatterns = [
    path("auth/session/", HostSessionView.as_view(), name="host-session"),
    path("auth/login/", HostLoginView.as_view(), name="host-login"),
    path("auth/logout/", HostLogoutView.as_view(), name="host-logout"),
]
