from itertools import product
from string import ascii_lowercase
from unittest.mock import patch

import httpx
from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from .countries import CACHE_KEY


@patch("world_trivia.countries._redis")
@patch("world_trivia.countries.httpx.get")
class CountryTests(APITestCase):
    url = "/api/world-trivia/countries/"

    def setUp(self):
        self.client.force_authenticate(get_user_model()(username="host"))

    @override_settings(FLAGCDN_BASE_URL="https://flags.example")
    def test_cached_catalog(self, fetch, redis):
        cache = redis.return_value
        store = {}
        cache.get.side_effect = store.get
        cache.set.side_effect = store.__setitem__
        data = {"".join(pair): "Example" for pair in product(ascii_lowercase, repeat=2)}
        data.update({"gh": "Ghana", "us-ca": "California", "gb-eng": "England"})
        fetch.return_value.json.return_value = data
        result = self.client.get(self.url)
        self.assertEqual(result.status_code, 200)
        self.assertIn(CACHE_KEY, store)
        self.assertEqual(result.data, self.client.get(self.url).data)
        fetch.assert_called_once_with("https://flags.example/en/codes.json", timeout=5)
        entries = {item["code"]: item for item in result.data}
        self.assertTrue({"us-ca", "gb-eng", "eu", "un"}.isdisjoint(entries))
        self.assertEqual(entries["gh"]["flag_url"], "https://flags.example/w320/gh.png")

    def test_failed_or_partial_fetch_is_not_cached(self, fetch, redis):
        cache = redis.return_value
        cache.get.return_value = None
        fetch.return_value.json.return_value = {"gh": "Ghana"}
        self.assertEqual(self.client.get(self.url).status_code, 503)
        fetch.side_effect = httpx.TimeoutException("timeout")
        self.assertEqual(self.client.get(self.url).status_code, 503)
        cache.set.assert_not_called()

    def test_login_required(self, fetch, redis):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get(self.url).status_code, (401, 403))
        redis.assert_not_called()
        fetch.assert_not_called()
