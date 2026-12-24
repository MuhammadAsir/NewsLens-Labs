"""Model Card and Fresh-data (step 14): MODEL_CARD.md and fresh_predictions.csv, only read, never changed.

fresh_predictions.csv has no article text (only labels, scores, dates and links), so it can be shown.
The file with the full fresh articles and error_examples.csv are never read: they hold copyrighted news text.
Problems raise story.DataSourceError; the views show a short notice instead of that part of the page.
"""
import re
from datetime import date
from urllib.parse import urlsplit

from django.conf import settings
from markdown.extensions import toc
from django.utils.safestring import mark_safe

from predictor.constants import CATEGORIES

from . import story
from .team_text import markdown_to_html

FRESH_FILE = "fresh/fresh_predictions.csv"
FRESH_COLUMNS = ("true_label", "source_url", "publication_date", "predicted_label", "confidence", "correct")


def model_card_path():
    return settings.BASE_DIR / "MODEL_CARD.md"


def _card_id(value, separator):
    """Heading ids from the file start with "card-", so "## Bias" cannot clash with the page's own id="bias"."""
    return "card-" + toc.slugify(value, separator)


def _has_heading(source, word):
    """True if a Markdown heading line (# ...) contains the word, in any case."""
    return any(line.lstrip().startswith("#") and word in line.lower() for line in source.splitlines())


def model_card():
    """{"html", "has_bias", "has_misuse"} from MODEL_CARD.md."""
    path = model_card_path()
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise story.DataSourceError(f"MODEL_CARD.md: cannot read ({type(exc).__name__})") from exc
    html = markdown_to_html(source, extensions=["tables", "toc"], extension_configs={"toc": {
        "baselevel": 2,  # the file's "#" becomes h2 under the page h1
        "slugify": _card_id,
    }})
    return {
        # mark_safe is safe here: the file is the repo's own text and raw HTML is turned off in markdown_to_html,
        # so a tag in the file comes out escaped. This is the only mark_safe for the Model Card.
        "html": mark_safe(html),
        "has_bias": _has_heading(source, "bias"),
        "has_misuse": _has_heading(source, "misuse"),
    }


def is_web_link(url):
    """Only http(s) links with a host become <a href>. javascript:, data: and the rest stay plain text."""
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def _fresh_row(raw):
    for key in ("true_label", "predicted_label"):
        if raw[key] not in CATEGORIES:
            raise story.DataSourceError(f"{FRESH_FILE}: unknown category {raw[key]!r}")
    confidence = story._number(raw["confidence"], FRESH_FILE, float)
    if not 0 <= confidence <= 1:
        raise story.DataSourceError(f"{FRESH_FILE}: confidence {confidence} is not between 0 and 1")
    if raw["correct"] not in ("True", "False"):
        raise story.DataSourceError(f"{FRESH_FILE}: correct must be True or False, found {raw['correct']!r}")
    correct = raw["correct"] == "True"
    if correct != (raw["true_label"] == raw["predicted_label"]):
        raise story.DataSourceError(f"{FRESH_FILE}: 'correct' does not match the two labels")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw["publication_date"]):
        raise story.DataSourceError(f"{FRESH_FILE}: date {raw['publication_date']!r} is not YYYY-MM-DD")
    try:
        published = date.fromisoformat(raw["publication_date"])
    except ValueError:
        raise story.DataSourceError(f"{FRESH_FILE}: date {raw['publication_date']!r} does not exist") from None
    return {
        "true_label": raw["true_label"],
        "predicted_label": raw["predicted_label"],
        "confidence_percent": round(confidence * 100, 1),
        "confidence": confidence,
        "correct": correct,
        "source_url": raw["source_url"],
        "is_link": is_web_link(raw["source_url"]),
        "publication_date": published,
    }


def fresh_predictions():
    """All rows (file order), the wrong ones (most confident first) and the counts."""
    rows = [_fresh_row(r) for r in story._read_csv(FRESH_FILE, FRESH_COLUMNS)]
    if not rows:
        raise story.DataSourceError(f"{FRESH_FILE}: no rows")
    wrong = sorted((r for r in rows if not r["correct"]), key=lambda r: -r["confidence"])
    return {
        "rows": rows,
        "wrong": wrong,
        "total": len(rows),
        "wrong_count": len(wrong),
        "accuracy_percent": round((len(rows) - len(wrong)) / len(rows) * 100, 1),
    }


def fresh_article_count():
    """n_articles from fresh_metrics.json."""
    value = story._read_json("metrics/fresh_metrics.json").get("n_articles")
    if not isinstance(value, int) or value <= 0:
        raise story.DataSourceError("metrics/fresh_metrics.json: n_articles is missing or not a positive whole number")
    return value


def technology_lifestyle():
    """How often each of the two was predicted as the other on the test split (rows of the matrix = true)."""
    matrix = story.confusion_matrix()
    tech, life = CATEGORIES.index("Technology"), CATEGORIES.index("Lifestyle")
    return {"lifestyle_as_technology": matrix["counts"][life][tech],
            "technology_as_lifestyle": matrix["counts"][tech][life]}


def higher_scores(comparison):
    """For each of test and fresh: the name of the model with the higher accuracy, or None if equal."""
    lstm, lr = comparison["models"]  # story.model_comparison() returns LSTM first, then LR
    result = {}
    for key in ("test_accuracy_percent", "fresh_accuracy_percent"):
        if lstm[key] == lr[key]:
            result[key] = None
        else:
            result[key] = (lstm if lstm[key] > lr[key] else lr)["name"]
    return result
