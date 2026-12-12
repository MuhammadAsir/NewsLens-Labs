"""Step 9: history (own rows only, newest first, 20 per page, ?category= filter, no N+1) and delete."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import dateformat, timezone

from newslens_site.testing import PLAIN_STATIC

from .constants import CATEGORIES
from .models import Prediction
from .test_services import good_result
from .test_views import make_model_version
from .testing import make_bangla_text

User = get_user_model()
PASSWORD = "pw-12345-xyz-Nadia"


@override_settings(STORAGES=PLAIN_STATIC)
class HistoryTestCase(TestCase):
    def setUp(self):
        self.version = make_model_version()
        self.user = User.objects.create_user("nadia", password=PASSWORD)
        self.other = User.objects.create_user("other", password=PASSWORD)
        self.client.force_login(self.user)

    def make(self, user=None, category="Sports", text=None, minutes_ago=0):
        result = good_result(category)
        prediction = Prediction.objects.create(
            user=user or self.user, text=text or make_bangla_text(30), word_count=30, category=category,
            confidence=result["confidence"], probabilities=result["probabilities"], warnings=[],
            model_version=self.version,
        )
        # created_at is auto_now_add, so set it afterwards to control the order.
        Prediction.objects.filter(pk=prediction.pk).update(created_at=timezone.now() - timedelta(minutes=minutes_ago))
        return prediction

    def get_history(self, query=""):
        return self.client.get(f"/predict/history/{query}", secure=True)

    def shown(self, response):
        return [p.pk for p in response.context["page"].object_list]


class HistoryTests(HistoryTestCase):
    def test_login_is_required(self):
        self.client.logout()
        response = self.get_history()
        self.assertRedirects(response, "/login/?next=/predict/history/", fetch_redirect_response=False)

    def test_only_own_predictions_newest_first(self):
        old = self.make(minutes_ago=10)
        new = self.make(minutes_ago=1)
        theirs = self.make(user=self.other, text="অন্যের লেখা " + make_bangla_text(30))
        response = self.get_history()
        self.assertEqual(self.shown(response), [new.pk, old.pk])
        self.assertNotContains(response, f"/predict/{theirs.pk}/")
        self.assertNotContains(response, "অন্যের লেখা")

    def test_twenty_per_page(self):
        for minutes in range(25):
            self.make(minutes_ago=minutes)
        first = self.get_history()
        self.assertEqual(len(self.shown(first)), 20)
        self.assertContains(first, "Page 1 of 2")
        second = self.get_history("?page=2")
        self.assertEqual(len(self.shown(second)), 5)
        self.assertEqual(len(set(self.shown(first)) | set(self.shown(second))), 25)

    def test_category_filter(self):
        sports = self.make(category="Sports")
        crime = self.make(category="Crime")
        self.make(user=self.other, category="Crime")
        response = self.get_history("?category=Crime")
        self.assertEqual(self.shown(response), [crime.pk])
        self.assertNotIn(sports.pk, self.shown(response))
        self.assertContains(response, 'aria-current="page">Crime</a>')

    def test_category_with_a_space_works(self):
        intl = self.make(category="International Affairs")
        self.make(category="Sports")
        response = self.get_history("?category=International+Affairs")
        self.assertEqual(self.shown(response), [intl.pk])
        self.assertContains(response, 'data-cat="international"')

    def test_invalid_category_is_ignored(self):
        mine = [self.make(category="Sports").pk, self.make(category="Crime").pk]
        for query in ("?category=Politics", "?category=sports", "?category=", "?category=%3Cscript%3E"):
            with self.subTest(query=query):
                response = self.get_history(query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(sorted(self.shown(response)), sorted(mine))
                self.assertEqual(response.context["category"], "")

    def test_filter_is_kept_in_the_page_links(self):
        for minutes in range(21):
            self.make(category="International Affairs", minutes_ago=minutes)
        response = self.get_history("?category=International+Affairs")
        self.assertContains(response, "?category=International%20Affairs&amp;page=2")

    def test_row_shows_date_short_escaped_text_category_and_confidence(self):
        text = "<b>খবর</b> " + make_bangla_text(60)
        prediction = self.make(category="Sports", text=text)
        response = self.get_history()
        self.assertContains(response, "&lt;b&gt;খবর&lt;/b&gt;")
        self.assertNotContains(response, "<b>খবর</b>")
        self.assertNotContains(response, text)  # cut to about 80 characters
        self.assertContains(response, f'href="/predict/{prediction.pk}/"')
        self.assertContains(response, 'data-cat="sports"')
        self.assertContains(response, "94.0%")
        prediction.refresh_from_db()
        self.assertContains(response, dateformat.format(timezone.localtime(prediction.created_at), "j M Y, H:i"))

    def test_empty_history_has_one_sentence_and_a_home_link(self):
        response = self.get_history()
        self.assertContains(response, "You have not classified any article yet.")
        self.assertContains(response, 'href="/" class="btn btn-primary')

    def test_query_count_does_not_grow_with_rows(self):
        self.make()
        with CaptureQueriesContext(connection) as one:
            self.get_history()
        for minutes in range(19):
            self.make(minutes_ago=minutes + 1)
        with CaptureQueriesContext(connection) as twenty:
            self.get_history()
        self.assertEqual(len(one), len(twenty))  # no N+1: 20 rows cost the same as 1
        # 6 = session, user, COUNT (paginator), is_analyst (context processor), the page's rows, profile (drawer role)
        self.assertEqual(len(twenty), 6)

    def test_drawer_marks_history_as_the_current_page(self):
        response = self.get_history()
        self.assertContains(response, 'href="/predict/history/"')
        self.assertRegex(
            response.content.decode(),
            r'<a href="/predict/history/"[^>]*\n?\s*aria-current="page"',
        )
        self.assertNotRegex(response.content.decode(), r'<a href="/"[^>]*\n?\s*aria-current="page"')


class DeleteTests(HistoryTestCase):
    def url(self, prediction):
        return f"/predict/{prediction.pk}/delete/"

    def test_owner_deletes_with_post_and_sees_a_message_on_history(self):
        prediction = self.make()
        response = self.client.post(self.url(prediction), secure=True)
        self.assertRedirects(response, "/predict/history/", fetch_redirect_response=False)
        self.assertFalse(Prediction.objects.filter(pk=prediction.pk).exists())
        self.assertContains(self.get_history(), "The prediction was deleted.")

    def test_get_cannot_delete(self):
        prediction = self.make()
        self.assertEqual(self.client.get(self.url(prediction), secure=True).status_code, 405)
        self.assertTrue(Prediction.objects.filter(pk=prediction.pk).exists())

    def test_someone_elses_prediction_is_404_and_stays(self):
        theirs = self.make(user=self.other)
        self.assertEqual(self.client.post(self.url(theirs), secure=True).status_code, 404)
        self.assertTrue(Prediction.objects.filter(pk=theirs.pk).exists())

    def test_missing_prediction_is_404(self):
        self.assertEqual(self.client.post("/predict/999999/delete/", secure=True).status_code, 404)

    def test_guest_is_sent_to_login_and_nothing_is_deleted(self):
        prediction = self.make()
        self.client.logout()
        response = self.client.post(self.url(prediction), secure=True)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])
        self.assertTrue(Prediction.objects.filter(pk=prediction.pk).exists())

    def test_post_without_csrf_token_is_refused(self):
        prediction = self.make()
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(self.url(prediction), secure=True).status_code, 403)
        self.assertTrue(Prediction.objects.filter(pk=prediction.pk).exists())

    def test_detail_page_has_a_post_delete_form_with_csrf(self):
        prediction = self.make()
        response = self.client.get(f"/predict/{prediction.pk}/", secure=True)
        html = response.content.decode()
        form = html[html.index(f'action="{self.url(prediction)}"') - 30:]
        form = form[:form.index("</form>")]
        self.assertIn('method="post"', form)
        self.assertIn("csrfmiddlewaretoken", form)
        self.assertIn("Delete this prediction", form)
