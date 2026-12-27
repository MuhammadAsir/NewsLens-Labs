from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from newslens_predict import BANGLA_WORD_PATTERN

from .forms import ArticleForm
from .testing import make_bangla_text
from .validators import count_bangla_words, validate_article_text


class CountBanglaWordsTests(SimpleTestCase):
    def test_digits_are_not_words_here_but_are_for_the_predictor(self):
        # The difference is on purpose: the minimum uses letters, Prediction.word_count uses the predictor.
        self.assertEqual(count_bangla_words("১২৩ ৪৫৬"), 0)
        self.assertEqual(len(BANGLA_WORD_PATTERN.findall("১২৩ ৪৫৬")), 2)

    def test_a_word_with_a_letter_and_digits_counts(self):
        self.assertEqual(count_bangla_words("১২৩টি বই"), 2)

    def test_signs_alone_and_english_do_not_count(self):
        self.assertEqual(count_bangla_words("া ি ্ hello world"), 0)

    def test_generated_text_counts_every_word(self):
        self.assertEqual(count_bangla_words(make_bangla_text(37)), 37)


class ValidateArticleTextTests(SimpleTestCase):
    def assertRejected(self, text, code):
        with self.assertRaises(ValidationError) as caught:
            validate_article_text(text)
        self.assertEqual(caught.exception.code, code)

    def test_rejected_texts(self):
        cases = [
            ("", "empty"), ("   \n ", "empty"),
            ("১২৩ ৪৫৬", "no_bangla"), ("hello world", "no_bangla"),
            (make_bangla_text(19), "too_short"),
            (make_bangla_text(20) + " " + "ক" * 20001, "too_long"),
        ]
        for text, code in cases:
            with self.subTest(code=code, text=text[:20]):
                self.assertRejected(text, code)

    def test_twenty_words_pass_and_the_text_is_stripped(self):
        text = make_bangla_text(20)
        self.assertEqual(validate_article_text(f"  \n{text}\n  "), text)

    def test_exactly_the_maximum_length_passes_and_one_more_is_rejected(self):
        base = make_bangla_text(20) + " "
        at_limit = base + "ক" * (20000 - len(base))
        self.assertEqual(len(at_limit), 20000)
        self.assertEqual(validate_article_text(at_limit), at_limit)
        self.assertRejected(at_limit + "ক", "too_long")

    @override_settings(ARTICLE_MIN_WORDS=5, ARTICLE_MAX_CHARS=100)
    def test_limits_come_from_settings(self):
        self.assertEqual(validate_article_text(make_bangla_text(5)), make_bangla_text(5))
        self.assertRejected(make_bangla_text(4), "too_short")
        self.assertRejected(make_bangla_text(5) + "ক" * 100, "too_long")

    def test_messages_are_english_and_use_the_numbers_from_settings(self):
        with self.assertRaises(ValidationError) as caught:
            validate_article_text(make_bangla_text(3))
        self.assertEqual(caught.exception.messages, ["The text must have at least 20 Bangla words."])


class ArticleFormTests(SimpleTestCase):
    def test_valid_form_gives_the_stripped_text(self):
        form = ArticleForm({"text": "  " + make_bangla_text(25) + "  "})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data["text"], make_bangla_text(25))

    def test_invalid_form_has_the_error_on_the_text_field(self):
        form = ArticleForm({"text": "hello world"})
        self.assertFalse(form.is_valid())
        self.assertIn("No Bangla words were found", form.errors["text"][0])

    def test_textarea_has_no_maxlength_so_a_long_paste_is_not_cut_silently(self):
        self.assertNotIn("maxlength", str(ArticleForm()["text"]))
