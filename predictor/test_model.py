"""Tests that load the real saved models (slow). Skip them with: manage.py test --exclude-tag model"""
from django.test import SimpleTestCase, tag

from newslens_predict import InvalidArticle

from .constants import CATEGORIES
from .services import classify, get_predictor
from .testing import make_bangla_text


@tag("model")
class RealModelTests(SimpleTestCase):
    def test_predictor_categories_match_constants(self):
        self.assertEqual(get_predictor().categories, CATEGORIES)

    def test_three_simple_sentences_give_a_valid_result_for_both_models(self):
        for topic in ("sports", "business", "technology"):
            text = make_bangla_text(80, topic)
            for model in ("lstm", "lr"):
                with self.subTest(topic=topic, model=model):
                    result = classify(text, model=model)  # classify already validates the shape
                    self.assertIn(result["category"], CATEGORIES)
                    self.assertEqual(result["word_count"], 80)

    def test_short_text_gets_a_warning(self):
        self.assertTrue(classify(make_bangla_text(10), model="lstm")["warnings"])

    def test_english_and_empty_text_are_invalid_articles(self):
        for model in ("lstm", "lr"):
            for text in ("hello world", "", "   "):
                with self.subTest(model=model, text=text):
                    with self.assertRaises(InvalidArticle):
                        classify(text, model=model)
