"""Step 8: home (validate, guest session, classify, save, PRG) and prediction_detail.

classify() is stubbed here (fast). RealModelFlowTests at the end uses the real model (tag "model").
No test does "log out to become a guest": logout flushes the whole session, so it would prove nothing.
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings, tag
from django.utils import timezone

from newslens_predict import InvalidArticle
from newslens_site.testing import PLAIN_STATIC

from . import services
from .constants import CATEGORIES
from .models import ModelVersion, Prediction
from .services import PredictionError
from .test_services import good_result
from .testing import make_bangla_text
from .views import PENDING, PENDING_AT, TRIED

User = get_user_model()
PASSWORD = "pw-12345-xyz-Karim"
TEXT = make_bangla_text(40)
OTHER_TEXT = make_bangla_text(30, "business")
MODEL_ERROR = "The model could not classify this text right now. Please try again."


def make_model_version(active=True):
    return ModelVersion.objects.create(
        name="LSTM test", kind="lstm", test_accuracy=0.5, test_macro_f1=0.5, fresh_accuracy=0.5,
        fresh_macro_f1=0.5, artifact_sha256="0" * 64, is_active=active,
    )


@override_settings(STORAGES=PLAIN_STATIC)
class FlowTestCase(TestCase):
    def setUp(self):
        self.version = make_model_version()
        self.user = User.objects.create_user("karim", password=PASSWORD)
        patcher = mock.patch("predictor.services.classify", return_value=good_result("Sports"))
        self.classify = patcher.start()
        self.addCleanup(patcher.stop)

    # helpers
    def get_home(self):
        return self.client.get("/", secure=True)

    def post_home(self, text):
        return self.client.post("/", {"text": text}, secure=True)

    def login(self, next_url="/"):
        return self.client.post("/login/", {"username": "karim", "password": PASSWORD, "next": next_url}, secure=True)

    def set_session(self, **values):
        session = self.client.session
        session.update(values)
        session.save()

    def keep_pending(self, text, minutes_ago=0, tried=False):
        values = {PENDING: text, PENDING_AT: (timezone.now() - timedelta(minutes=minutes_ago)).isoformat()}
        if tried:
            values[TRIED] = True
        self.set_session(**values)


class GuestTests(FlowTestCase):
    def test_guest_valid_text_waits_in_session_and_goes_to_login(self):
        response = self.post_home("  " + TEXT + "  ")
        self.assertRedirects(response, "/login/?next=/", fetch_redirect_response=False)
        self.assertEqual(self.client.session[PENDING], TEXT)  # stripped
        self.assertIn(PENDING_AT, self.client.session)
        self.classify.assert_not_called()
        self.assertEqual(Prediction.objects.count(), 0)

    def test_guest_invalid_texts_are_rejected_without_session_or_prediction(self):
        for text in ("১২৩ ৪৫৬", "hello world", make_bangla_text(19), make_bangla_text(20) + "ক" * 20001):
            with self.subTest(text=text[:20]):
                response = self.post_home(text)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'class="errorlist"')
                self.assertNotIn(PENDING, self.client.session)
        self.classify.assert_not_called()
        self.assertEqual(Prediction.objects.count(), 0)

    def test_invalid_text_stays_in_the_box(self):
        response = self.post_home(make_bangla_text(19))
        self.assertContains(response, make_bangla_text(19))
        self.assertContains(response, "The text must have at least 20 Bangla words.")

    def test_guest_coming_back_sees_the_kept_text_and_the_model_does_not_run(self):
        self.post_home(TEXT)
        response = self.get_home()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, TEXT)
        self.classify.assert_not_called()

    def test_new_guest_text_replaces_the_old_one_and_clears_the_tried_mark(self):
        # Q20: the mark is set straight in the session (no logout: that would flush everything).
        self.keep_pending(OTHER_TEXT, tried=True)
        self.post_home(TEXT)
        self.assertEqual(self.client.session[PENDING], TEXT)
        self.assertNotIn(TRIED, self.client.session)
        self.login()
        response = self.get_home()
        self.assertEqual(self.classify.call_count, 1)  # one automatic try again
        prediction = Prediction.objects.get()
        self.assertRedirects(response, f"/predict/{prediction.pk}/", fetch_redirect_response=False)
        self.assertEqual(prediction.text, TEXT)


class AfterLoginTests(FlowTestCase):
    def assert_auto_classified(self, response):
        prediction = Prediction.objects.get()
        self.assertRedirects(response, f"/predict/{prediction.pk}/", fetch_redirect_response=False)
        self.assertEqual((prediction.user, prediction.text, prediction.category), (self.user, TEXT, "Sports"))
        self.assertEqual(prediction.model_version, self.version)
        for key in (PENDING, PENDING_AT, TRIED):
            self.assertNotIn(key, self.client.session)
        self.classify.assert_called_once_with(TEXT)
        return prediction

    def test_login_then_home_classifies_the_kept_text_once(self):
        self.post_home(TEXT)
        self.assertRedirects(self.login(), "/", fetch_redirect_response=False)
        prediction = self.assert_auto_classified(self.get_home())
        detail = self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.assertContains(detail, "Your saved text was classified.")
        # Refresh: nothing left in the session, so no second prediction.
        self.assertEqual(self.get_home().status_code, 200)
        self.assertEqual(Prediction.objects.count(), 1)

    def test_register_then_home_classifies_the_kept_text_too(self):
        self.post_home(TEXT)
        response = self.client.post(
            "/register/", {"username": "newbie", "password1": PASSWORD, "password2": PASSWORD, "next": "/"}, secure=True
        )
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.user = User.objects.get(username="newbie")
        self.assert_auto_classified(self.get_home())

    def test_prediction_error_keeps_the_text_and_tries_only_once(self):
        self.classify.side_effect = PredictionError("boom")
        self.post_home(TEXT)
        self.login()
        response = self.get_home()
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, MODEL_ERROR, status_code=503)
        self.assertContains(response, TEXT, status_code=503)  # in the box
        self.assertEqual(self.client.session[PENDING], TEXT)  # and still in the session
        self.assertTrue(self.client.session[TRIED])
        self.assertEqual(Prediction.objects.count(), 0)

        again = self.get_home()  # second visit: no automatic try
        self.assertEqual(again.status_code, 200)
        self.assertContains(again, TEXT)
        self.assertEqual(self.classify.call_count, 1)

    def test_model_not_ready_shows_the_message_and_keeps_the_session(self):
        self.version.is_active = False
        self.version.save()
        self.post_home(TEXT)
        self.login()
        response = self.get_home()
        self.assertContains(response, MODEL_ERROR, status_code=503)
        self.assertEqual(self.client.session[PENDING], TEXT)
        self.classify.assert_not_called()
        self.assertEqual(Prediction.objects.count(), 0)

    def test_text_older_than_30_minutes_is_dropped_with_a_message(self):
        self.login()
        self.keep_pending(TEXT, minutes_ago=31)
        response = self.get_home()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your saved text expired after 30 minutes. Please paste it again.")
        self.assertNotIn(PENDING, self.client.session)
        self.classify.assert_not_called()
        self.assertEqual(Prediction.objects.count(), 0)

    def test_text_within_30_minutes_is_still_used(self):
        self.login()
        self.keep_pending(TEXT, minutes_ago=29)
        self.assert_auto_classified(self.get_home())

    def test_kept_text_is_checked_again_before_classifying(self):
        self.login()
        self.keep_pending("hello world")
        response = self.get_home()
        self.assertContains(response, "No Bangla words were found")
        self.assertNotIn(PENDING, self.client.session)
        self.classify.assert_not_called()


class LoggedInPostTests(FlowTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_valid_post_saves_and_redirects_to_the_result(self):
        response = self.post_home(TEXT)
        prediction = Prediction.objects.get()
        self.assertRedirects(response, f"/predict/{prediction.pk}/", fetch_redirect_response=False)
        result = good_result("Sports")
        self.assertEqual(prediction.word_count, result["word_count"])  # from the predictor, not our count
        self.assertEqual(prediction.probabilities, result["probabilities"])
        self.assertEqual(prediction.warnings, result["warnings"])
        # PRG: loading the result page again does not make a second prediction.
        self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.assertEqual(Prediction.objects.count(), 1)

    def test_successful_post_clears_an_old_kept_text_and_mark(self):
        self.keep_pending(OTHER_TEXT, tried=True)
        self.post_home(TEXT)
        for key in (PENDING, PENDING_AT, TRIED):
            self.assertNotIn(key, self.client.session)

    def test_failed_post_leaves_the_session_alone(self):
        self.classify.side_effect = PredictionError("boom")
        self.keep_pending(OTHER_TEXT, tried=True)
        response = self.post_home(TEXT)
        self.assertContains(response, MODEL_ERROR, status_code=503)
        self.assertContains(response, TEXT, status_code=503)
        self.assertEqual(self.client.session[PENDING], OTHER_TEXT)

    def test_too_long_text_is_rejected(self):
        response = self.post_home(make_bangla_text(20) + "ক" * 20001)
        self.assertContains(response, "The text is too long (max 20,000 characters).")
        self.assertEqual(Prediction.objects.count(), 0)

    def test_invalid_article_from_the_predictor_is_a_form_error(self):
        self.classify.side_effect = InvalidArticle("No Bangla words were found. Please paste a Bangla news article.")
        response = self.post_home(TEXT)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please paste a Bangla news article.")
        self.assertEqual(Prediction.objects.count(), 0)

    def test_get_without_a_kept_text_saves_nothing(self):
        # Step 8 block says "no prediction is saved without POST". With Q10 (b) a GET after login *does*
        # save the kept guest text, so this test checks the agreed meaning: a GET with no kept text,
        # and any guest request, never creates a Prediction.
        self.get_home()
        self.client.get("/predict/1/", secure=True)
        self.assertEqual(Prediction.objects.count(), 0)
        self.classify.assert_not_called()

    def test_log_has_numbers_but_never_the_text(self):
        with self.assertLogs("predictor", level="INFO") as logs:
            self.post_home(TEXT)
        joined = "\n".join(logs.output)
        self.assertIn(f"Prediction {Prediction.objects.get().pk} saved", joined)
        self.assertIn("category=Sports", joined)
        self.assertNotIn(TEXT[:30], joined)


class DetailTests(FlowTestCase):
    def make_prediction(self, user, text=TEXT, warnings=()):
        result = good_result("Crime")
        return Prediction.objects.create(
            user=user, text=text, word_count=40, category="Crime", confidence=result["confidence"],
            probabilities=result["probabilities"], warnings=list(warnings), model_version=self.version,
        )

    def test_owner_sees_the_result(self):
        prediction = self.make_prediction(self.user, warnings=["This text is short."])
        self.client.force_login(self.user)
        response = self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.assertContains(response, 'data-cat="crime"')  # step 10: the h1 is now the headline, the category a label
        self.assertContains(response, "94.0%")
        self.assertContains(response, "This text is short.")
        for name in CATEGORIES:
            self.assertContains(response, name)

    def test_someone_elses_prediction_is_404(self):
        other = User.objects.create_user("other", password=PASSWORD)
        prediction = self.make_prediction(other)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(f"/predict/{prediction.pk}/", secure=True).status_code, 404)

    def test_guest_is_sent_to_login(self):
        prediction = self.make_prediction(self.user)
        response = self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.assertRedirects(response, f"/login/?next=/predict/{prediction.pk}/", fetch_redirect_response=False)

    def test_text_is_html_escaped(self):
        prediction = self.make_prediction(self.user, text=TEXT + ' <script>alert("x")</script>')
        self.client.force_login(self.user)
        response = self.client.get(f"/predict/{prediction.pk}/", secure=True)
        self.assertNotContains(response, "<script>alert")
        self.assertContains(response, "&lt;script&gt;alert")


class OpenRedirectTests(FlowTestCase):
    def test_login_ignores_a_next_to_another_site(self):
        self.post_home(TEXT)
        response = self.login(next_url="//evil.example")
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("evil.example", response["Location"])
        self.assertEqual(response["Location"], "/")

    def test_register_ignores_a_next_to_another_site(self):
        response = self.client.post(
            "/register/",
            {"username": "newbie", "password1": PASSWORD, "password2": PASSWORD, "next": "//evil.example"},
            secure=True,
        )
        self.assertEqual(response["Location"], "/")


@tag("model")
@override_settings(STORAGES=PLAIN_STATIC)
class RealModelFlowTests(TestCase):
    """The whole path with the real LSTM: guest text -> login -> saved prediction."""

    def test_guest_text_is_classified_by_the_real_model_after_login(self):
        services._predictor = None
        make_model_version()
        User.objects.create_user("karim", password=PASSWORD)
        self.client.post("/", {"text": make_bangla_text(80)}, secure=True)
        self.client.post("/login/", {"username": "karim", "password": PASSWORD, "next": "/"}, secure=True)
        response = self.client.get("/", secure=True)
        prediction = Prediction.objects.get()
        self.assertRedirects(response, f"/predict/{prediction.pk}/", fetch_redirect_response=False)
        self.assertIn(prediction.category, CATEGORIES)
        self.assertEqual(prediction.word_count, 80)
        self.assertAlmostEqual(sum(prediction.probabilities.values()), 1, places=2)
