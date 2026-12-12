"""Template tags for Home and the Result page (step 10). Numbers are read from files, never typed in.

Files are only read (ml_artifacts is protected). Each is read once and kept (lru_cache); restart to reload.
"""
import csv
import json
from functools import lru_cache

from django import template
from django.conf import settings

from ..constants import CATEGORIES

register = template.Library()

HEADLINE_MAX = 160
SENTENCE_ENDS = "।?!"


def model_config_path():
    return settings.BASE_DIR / "ml_artifacts" / "model" / "model_config.json"


def fresh_predictions_path():
    return settings.BASE_DIR / "ml_artifacts" / "fresh" / "fresh_predictions.csv"  # no article text in it


def fresh_metrics_path():
    return settings.BASE_DIR / "ml_artifacts" / "metrics" / "fresh_metrics.json"


@register.filter
def first_sentence(text, limit=HEADLINE_MAX):
    """The headline: the user's own first sentence. NewsLens never writes a headline itself.

    Stops after the first "।", "?" or "!" (kept), or before the first new line. If neither comes
    within `limit` characters, cut at the last space before the limit and add "…".
    """
    text = (text or "").strip()
    for i, ch in enumerate(text[:limit]):
        if ch == "\n":
            return text[:i].strip()
        if ch in SENTENCE_ENDS:
            return text[:i + 1]
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut[:cut.rindex(" ")]
    return cut.rstrip() + "…"


@register.filter
def category_key(name):
    """data-cat value in app.css (same rule as Prediction.category_key): "International Affairs" -> "international"."""
    return name.split()[0].lower()


@lru_cache(maxsize=None)
def _max_len(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["max_len"]


@register.simple_tag
def model_max_len():
    """How many words the LSTM reads (model_config.json)."""
    return _max_len(model_config_path())


@register.simple_tag
def category_total():
    return len(CATEGORIES)


@lru_cache(maxsize=None)
def _fresh_summary(path):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        return None
    wrong = [float(r["confidence"]) for r in rows if r["correct"].strip().lower() == "false"]
    if not rows or not wrong:
        return None
    return {"articles": len(rows), "wrong": len(wrong), "max_wrong_percent": round(max(wrong) * 100)}


@register.simple_tag
def fresh_summary():
    """Counts from fresh_predictions.csv for "What NN% means", or None (then the sentence is hidden)."""
    return _fresh_summary(fresh_predictions_path())


@lru_cache(maxsize=None)
def _fresh_article_count(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)["n_articles"]
    except (FileNotFoundError, KeyError):
        return None


@register.simple_tag
def fresh_article_count():
    return _fresh_article_count(fresh_metrics_path())


@register.simple_tag
def words_left_out(word_count):
    """Words after the first max_len that the model did not read (0 if none)."""
    return max(0, word_count - model_max_len())


@register.filter
def percent(value):
    """0.8286 -> 82.9 (one decimal), for the scores stored in ModelVersion."""
    return round(value * 100, 1)
