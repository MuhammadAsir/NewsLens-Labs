"""Step 10: the back of the page ("Behind the page") and the flip markup. JS behaviour: scripts/ui_check.mjs."""
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from newslens_site.testing import PLAIN_STATIC

from .models import Prediction
from .templatetags import newspaper
from .test_services import good_result
from .test_views import make_model_version
from .testing import make_bangla_text

User = get_user_model()
MISSING = Path("does-not-exist") / "nothing.csv"


@override_settings(STORAGES=PLAIN_STATIC)
class FlipPageTests(TestCase):
    def setUp(self):
        self.version = make_model_version()  # test_accuracy and fresh_accuracy = 0.5
        self.user = User.objects.create_user("rafi", password="pw-12345-xyz-Rafi")
        self.client.force_login(self.user)

    def get(self, word_count=40):
        result = good_result("Sports")
        prediction = Prediction.objects.create(
            user=self.user, text=make_bangla_text(40), word_count=word_count, category="Sports",
            confidence=result["confidence"], probabilities=result["probabilities"], warnings=[],
            model_version=self.version,
        )
        return self.client.get(f"/predict/{prediction.pk}/", secure=True)

    def test_flip_markup_works_without_js(self):
        response = self.get()
        self.assertContains(response, 'data-side="front"')
        self.assertContains(response, 'data-side="back"')
        self.assertContains(response, 'aria-pressed="false" data-flip-toggle hidden>Flip the page</button>', html=False)
        self.assertContains(response, "data-flip-back hidden>Flip back</button>")
        self.assertContains(response, 'id="back-title" class="font-heading" tabindex="-1">Behind the page</h2>')
        self.assertContains(response, 'id="front-title"')
        self.assertContains(response, "js/flip.js")
        self.assertNotContains(response, "flip-ready")  # added by flip.js only

    def test_fresh_sentence_uses_the_numbers_in_the_file(self):
        # fresh_predictions.csv today: 35 rows, 6 wrong, highest wrong confidence 0.9702.
        self.assertEqual(newspaper.fresh_summary(), {"articles": 35, "wrong": 6, "max_wrong_percent": 97})
        self.assertContains(self.get(), "On 35 fresh articles the model was wrong 6 times; "
                                        "its most confident wrong answer had 97% confidence.")

    def test_fresh_sentence_is_hidden_when_the_file_is_missing(self):
        with mock.patch.object(newspaper, "fresh_predictions_path", return_value=MISSING):
            response = self.get()
        self.assertNotContains(response, "fresh articles the model was wrong")
        self.assertContains(response, "not a promise that the answer is right")

    def test_model_scores_come_from_the_database(self):
        self.assertContains(self.get(), "Test accuracy 50.0% · Fresh accuracy 50.0% (on 35 fresh articles)")

    def test_fresh_article_count_is_hidden_when_its_file_is_missing(self):
        with mock.patch.object(newspaper, "fresh_metrics_path", return_value=MISSING):
            response = self.get()
        self.assertContains(response, "Fresh accuracy 50.0%</p>")

    def test_words_left_out_only_when_over_the_limit(self):
        self.assertContains(self.get(word_count=412), "The model read the first 300; the other 112 were not read.")
        self.assertContains(self.get(word_count=40), "The model read all of them (it reads up to 300).")

    def test_model_card_link_and_no_made_up_explanation(self):
        response = self.get()
        self.assertContains(response, 'href="/model-card/"')
        self.assertNotContains(response, "top words")
        self.assertNotContains(response, "Why this category")
