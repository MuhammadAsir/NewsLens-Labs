import importlib
import os
import sys
from unittest import mock

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import path
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from newslens_site.testing import PLAIN_STATIC


def load_settings(env):
    """Import settings.py from scratch with exactly this environment (and no .env file)."""
    name = "newslens_site.settings"
    saved = sys.modules.pop(name, None)
    try:
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("dotenv.load_dotenv"):
            return importlib.import_module(name)
    finally:
        sys.modules.pop(name, None)
        if saved is not None:
            sys.modules[name] = saved


@override_settings(STORAGES=PLAIN_STATIC)
class HealthCheckTests(TestCase):
    def test_healthz_returns_ok_json(self):
        response = self.client.get("/healthz", secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_unknown_page_uses_404_template(self):
        response = self.client.get("/nonexistent/", secure=True)
        self.assertEqual(response.status_code, 404)
        # U2: the last word of the H1 is blue (DESIGN.md U.10), so compare the H1 as HTML.
        self.assertContains(response, '<h1>Page not <span class="h1-accent">found</span></h1>', status_code=404, html=True)


class SettingsTests(SimpleTestCase):
    def test_missing_secret_key_without_debug_fails(self):
        with self.assertRaises(ImproperlyConfigured):
            load_settings({})

    def test_debug_true_allows_missing_secret_key(self):
        settings = load_settings({"DEBUG": "true"})
        self.assertTrue(settings.DEBUG)
        self.assertFalse(hasattr(settings, "SECURE_SSL_REDIRECT"))

    def test_production_flags_are_on_when_debug_is_false(self):
        settings = load_settings({"SECRET_KEY": "x"})
        self.assertFalse(settings.DEBUG)
        self.assertTrue(settings.SECURE_SSL_REDIRECT)
        self.assertTrue(settings.SESSION_COOKIE_SECURE)
        self.assertTrue(settings.CSRF_COOKIE_SECURE)
        self.assertEqual(settings.X_FRAME_OPTIONS, "DENY")

    def test_healthz_is_exempt_from_the_https_redirect(self):
        settings = load_settings({"SECRET_KEY": "x"})
        self.assertEqual(settings.SECURE_REDIRECT_EXEMPT, [r"^healthz$"])

    def test_render_hostname_is_allowed_and_trusted(self):
        settings = load_settings({"SECRET_KEY": "x", "RENDER_EXTERNAL_HOSTNAME": "news.onrender.com"})
        self.assertIn("news.onrender.com", settings.ALLOWED_HOSTS)
        self.assertIn("https://news.onrender.com", settings.CSRF_TRUSTED_ORIGINS)

    def test_database_url_selects_postgres(self):
        settings = load_settings({"SECRET_KEY": "x", "DATABASE_URL": "postgres://user:pw@localhost:5432/news"})
        self.assertIn("postgresql", settings.DATABASES["default"]["ENGINE"])

    def test_no_database_url_selects_sqlite(self):
        settings = load_settings({"SECRET_KEY": "x"})
        self.assertIn("sqlite3", settings.DATABASES["default"]["ENGINE"])


# The production redirect settings (DEBUG=false), applied to real requests over plain HTTP.
PRODUCTION = load_settings({"SECRET_KEY": "x"})


@override_settings(STORAGES=PLAIN_STATIC, SECURE_SSL_REDIRECT=True,
                   SECURE_REDIRECT_EXEMPT=PRODUCTION.SECURE_REDIRECT_EXEMPT)
class HttpsRedirectTests(TestCase):
    def test_healthz_over_http_checks_the_database_instead_of_redirecting(self):
        response = self.client.get("/healthz")  # plain HTTP, no X-Forwarded-Proto, like a health check may be
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_other_pages_over_http_still_redirect_to_https(self):
        for url in ["/", "/healthz/", "/healthzx", "/predict/history/"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 301)
                self.assertTrue(response["Location"].startswith("https://"))


# --- API error shape: a tiny view that always raises 404 --------------------------
class AlwaysNotFound(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        raise NotFound("Nothing here.")


urlpatterns = [path("api/missing", AlwaysNotFound.as_view())]


@override_settings(ROOT_URLCONF=__name__)
class ApiErrorShapeTests(SimpleTestCase):
    def test_api_404_has_error_code_and_message(self):
        response = self.client.get("/api/missing", secure=True)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": {"code": "not_found", "message": "Nothing here."}})
