from django.urls import path

from .views import AnswerView, CountryListView

app_name = "world_trivia"
urlpatterns = [
    path("<uuid:join_token>/answers/", AnswerView.as_view(), name="answer"),
    path("countries/", CountryListView.as_view(), name="countries"),
]
