"""Checks for the text of one article. Batch CSV (step 11) must call this same function, not a copy."""
import unicodedata

from django.conf import settings
from django.core.exceptions import ValidationError
from newslens_predict import BANGLA_WORD_PATTERN


def _has_bangla_letter(piece):
    # unicodedata.name gives e.g. "BENGALI LETTER KA", "BENGALI DIGIT ONE", "BENGALI VOWEL SIGN AA".
    return any(unicodedata.name(ch, "").startswith("BENGALI LETTER") for ch in piece)


def count_bangla_words(text):
    """Bangla words that contain at least one Bangla letter.

    The predictor's own tokenizer also counts digit runs like "১২৩" as words, so "১২৩ ৪৫৬"
    must not pass the minimum. Prediction.word_count still comes from the predictor (on purpose).
    """
    pieces = BANGLA_WORD_PATTERN.findall(unicodedata.normalize("NFC", text))
    return sum(1 for piece in pieces if _has_bangla_letter(piece))


def validate_article_text(text):
    """Return the stripped text, or raise ValidationError with a message for the user."""
    text = (text or "").strip()
    if not text:
        raise ValidationError("Please paste a news article.", code="empty")
    if len(text) > settings.ARTICLE_MAX_CHARS:
        raise ValidationError(
            f"The text is too long (max {settings.ARTICLE_MAX_CHARS:,} characters).", code="too_long"
        )
    words = count_bangla_words(text)
    if words == 0:
        raise ValidationError(
            "No Bangla words were found. Please paste a news article written in Bangla.", code="no_bangla"
        )
    if words < settings.ARTICLE_MIN_WORDS:
        raise ValidationError(
            f"The text must have at least {settings.ARTICLE_MIN_WORDS} Bangla words.", code="too_short"
        )
    return text
