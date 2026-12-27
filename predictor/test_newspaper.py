"""Step 10: the newspaper front page (partials/newspaper.html) and the headline filter."""
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import dateformat, timezone

from newslens_site.testing import PLAIN_STATIC

from .constants import CATEGORIES
from .models import Prediction
from .templatetags.newspaper import category_key, first_sentence
from .test_services import good_result
from .test_views import make_model_version
from .testing import make_bangla_text

User = get_user_model()


class FirstSentenceTests(SimpleTestCase):
    def test_stops_after_the_first_sentence_mark_and_keeps_it(self):
        self.assertEqual(first_sentence("ঢাকায় বৃষ্টি হয়েছে। আজ আবার হবে।"), "ঢাকায় বৃষ্টি হয়েছে।")
        self.assertEqual(first_sentence("কী হলো? জানা নেই।"), "কী হলো?")
        self.assertEqual(first_sentence("জয়! দল খুশি।"), "জয়!")

    def test_stops_before_a_new_line(self):
        self.assertEqual(first_sentence("প্রথম লাইন\nদ্বিতীয় লাইন।"), "প্রথম লাইন")

    def test_leading_space_is_ignored(self):
        self.assertEqual(first_sentence("  \n শিরোনাম। বাকি"), "শিরোনাম।")

    def test_long_text_without_a_mark_is_cut_at_a_space_with_an_ellipsis(self):
        text = make_bangla_text(100)
        headline = first_sentence(text)
        self.assertTrue(headline.endswith("…"))
        self.assertLessEqual(len(headline) - 1, 160)
        self.assertTrue(text.startswith(headline[:-1]))
        self.assertEqual(text[len(headline) - 1], " ")  # cut at a space, not in the middle of a word

    def test_a_mark_after_160_characters_is_not_used(self):
        text = "ক" * 170 + "। বাকি"
        self.assertEqual(first_sentence(text), "ক" * 160 + "…")  # no space at all: hard cut

    def test_short_text_without_a_mark_is_kept_whole(self):
        self.assertEqual(first_sentence("ছোট লেখা"), "ছোট লেখা")

    def test_category_key_matches_app_css(self):
        self.assertEqual([category_key(c) for c in CATEGORIES],
                         ["business", "technology", "crime", "entertainment", "international", "sports", "lifestyle"])


@override_settings(STORAGES=PLAIN_STATIC)
class NewspaperPageTests(TestCase):
    def setUp(self):
        self.version = make_model_version()
        self.user = User.objects.create_user("mitu", password="pw-12345-xyz-Mitu")
        self.client.force_login(self.user)

    def make(self, text, warnings=(), word_count=40):
        result = good_result("International Affairs")
        return Prediction.objects.create(
            user=self.user, text=text, word_count=word_count, category="International Affairs",
            confidence=result["confidence"], probabilities=result["probabilities"], warnings=list(warnings),
            model_version=self.version,
        )

    def get(self, prediction):
        return self.client.get(f"/predict/{prediction.pk}/", secure=True)

    def test_front_page_parts(self):
        prediction = self.make("ঢাকায় বৃষ্টি হয়েছে। " + make_bangla_text(30))
        response = self.get(prediction)
        self.assertTemplateUsed(response, "partials/newspaper.html")
        self.assertContains(response, 'class="masthead"')
        self.assertContains(response, "The page for your article")
        self.assertContains(response, dateformat.format(timezone.localtime(prediction.created_at), "l, j F Y"))
        self.assertContains(response, f'title="{self.version.name}"')
        self.assertContains(response, 'data-cat="international"')
        self.assertContains(response, "94.0% sure")
        self.assertContains(response, ">ঢাকায় বৃষ্টি হয়েছে।</h1>")
        self.assertContains(response, "NewsLens does not write headlines.")
        self.assertContains(response, "Another article")

    def test_all_seven_categories_and_six_other_sections(self):
        response = self.get(self.make(make_bangla_text(30)))
        for name in CATEGORIES:
            self.assertContains(response, name)
        self.assertContains(response, "No article in this section", count=6)
        self.assertContains(response, '<progress class="progress cat-progress"', count=6)

    def test_warnings_are_shown_as_stored(self):
        response = self.get(self.make(make_bangla_text(30), warnings=["Only the first 300 of 412 words were read."]))
        self.assertContains(response, "Only the first 300 of 412 words were read.")

    def test_user_text_is_escaped_in_headline_and_body(self):
        response = self.get(self.make('<script>alert("x")</script> ' + make_bangla_text(30)))
        self.assertNotContains(response, "<script>alert")
        self.assertContains(response, "&lt;script&gt;alert", count=3)  # summary line, headline, body
