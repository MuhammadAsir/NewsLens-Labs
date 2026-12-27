"""Step 15: one journey through the whole site with the real LSTM, and the security checks that had no test yet.

The journey: guest types -> log in -> result -> History -> delete -> log out. It goes through the real URLs,
forms, session, model and database; nothing is stubbed.
"""
import logging
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings, tag

from newslens_site.testing import PLAIN_STATIC
from predictor import services
from predictor.constants import CATEGORIES
from predictor.models import Prediction
from predictor.testing import make_bangla_text

User = get_user_model()
PASSWORD = "pw-12345-xyz-Shirin"
TEXT = make_bangla_text(60)


@tag("model")
@override_settings(STORAGES=PLAIN_STATIC)
class GuestToLogoutJourneyTests(TestCase):
    def setUp(self):
        services._predictor = None  # load the real model in this test
        call_command("seed_model_version", stdout=StringIO())  # the ModelVersion rows come from ml_artifacts
        User.objects.create_user("shirin", password=PASSWORD)

    def test_guest_types_logs_in_sees_result_history_deletes_and_logs_out(self):
        # 1. Guest writes an article and presses Classify: the text waits in the session, the guest goes to login.
        response = self.client.post("/", {"text": TEXT}, secure=True)
        self.assertRedirects(response, "/login/?next=/", fetch_redirect_response=False)
        self.assertEqual(Prediction.objects.count(), 0)

        # 2. Log in: back to Home, which classifies the kept text once with the real model.
        response = self.client.post("/login/", {"username": "shirin", "password": PASSWORD, "next": "/"}, secure=True)
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        response = self.client.get("/", secure=True)
        prediction = Prediction.objects.get()
        self.assertRedirects(response, f"/predict/{prediction.pk}/", fetch_redirect_response=False)
        self.assertEqual((prediction.user.username, prediction.text, prediction.word_count), ("shirin", TEXT, 60))
        self.assertIn(prediction.category, CATEGORIES)
        self.assertEqual(prediction.model_version.kind, "lstm")

        # 3. Result page: the newspaper with the category and the user's own text.
        response = self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, prediction.category)
        self.assertContains(response, "Your saved text was classified.")

        # 4. History lists it.
        response = self.client.get("/predict/history/", secure=True)
        self.assertContains(response, f'href="/predict/{prediction.pk}/"')

        # 5. Delete (POST only), then History no longer has it.
        response = self.client.post(f"/predict/{prediction.pk}/delete/", secure=True)
        self.assertRedirects(response, "/predict/history/", fetch_redirect_response=False)
        self.assertEqual(Prediction.objects.count(), 0)
        response = self.client.get("/predict/history/", secure=True)
        self.assertContains(response, "The prediction was deleted.")
        self.assertNotContains(response, f'href="/predict/{prediction.pk}/"')

        # 6. Log out (POST): History now asks for login again.
        response = self.client.post("/logout/", secure=True)
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        response = self.client.get("/predict/history/", secure=True)
        self.assertRedirects(response, "/login/?next=/predict/history/", fetch_redirect_response=False)


@override_settings(STORAGES=PLAIN_STATIC)
class SessionCookieTests(TestCase):
    """The cookie the browser really gets after login (settings alone are tested in tests.py)."""

    @override_settings(SESSION_COOKIE_SECURE=True)  # what DEBUG=false sets
    def test_session_cookie_is_secure_httponly_and_samesite_lax(self):
        User.objects.create_user("shirin", password=PASSWORD)
        response = self.client.post("/login/", {"username": "shirin", "password": PASSWORD}, secure=True)
        cookie = response.cookies["sessionid"]
        self.assertTrue(cookie["secure"])
        self.assertTrue(cookie["httponly"])  # JavaScript cannot read it
        self.assertEqual(cookie["samesite"], "Lax")  # not sent on cross-site POSTs


class _Collect(logging.Handler):
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.lines = []

    def emit(self, record):
        self.lines.append(self.format(record))


@override_settings(STORAGES=PLAIN_STATIC)
class NoPasswordInLogsTests(TestCase):
    @override_settings(DEBUG=True)  # Django then logs every SQL query, so the user INSERT and UPDATE are in the log too
    def test_register_and_login_never_log_the_password(self):
        handler = _Collect()
        loggers = [logging.getLogger(name) for name in ("", "django", "accounts", "predictor", "analysis")]
        old_levels = [log.level for log in loggers]
        for log in loggers:  # catch everything, even DEBUG lines
            log.addHandler(handler)
            log.setLevel(logging.DEBUG)
        try:
            self.client.post("/register/", {"username": "shirin", "password1": PASSWORD, "password2": PASSWORD}, secure=True)
            self.client.post("/logout/", secure=True)
            self.client.post("/login/", {"username": "shirin", "password": PASSWORD + "-wrong"}, secure=True)
            self.client.post("/login/", {"username": "shirin", "password": PASSWORD}, secure=True)
        finally:
            for log, level in zip(loggers, old_levels):
                log.removeHandler(handler)
                log.setLevel(level)
        self.assertTrue(User.objects.filter(username="shirin").exists())
        self.assertTrue(any("auth_user" in line for line in handler.lines))  # the check below is not empty
        for line in handler.lines:
            self.assertNotIn(PASSWORD, line)
