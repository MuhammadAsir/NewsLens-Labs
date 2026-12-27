"""Data Story data, read straight from the saved files in ml_artifacts (no database).

One function per chart. Each returns plain data (no colours); the API and the /story/ page both use them.
Files are read once per process (lru_cache) and checked: column names and category names must match,
otherwise DataSourceError (the API turns it into a 503). error_examples.csv and fresh_predictions.csv
are never read here.
"""
import csv
import json
from collections import Counter
from functools import lru_cache

from django.conf import settings

from predictor.constants import CATEGORIES

SPLITS = ["train", "validation", "test"]
LENGTH_BINS = [25, 50, 100]
LENGTH_MAX_RANGE = (500, 3000)
LENGTH_DEFAULTS = {"bin": 50, "max": 1500, "category": None, "split": None}
TOP_WORDS_LIMIT = (1, 30)
TOP_WORDS_DEFAULT_LIMIT = 15


class DataSourceError(Exception):
    """A Data Story file is missing or not in the expected shape. The message names the file (for the log)."""


class InvalidQuery(ValueError):
    """A query value is not allowed. The message is safe to show."""


def artifacts_dir():
    return settings.BASE_DIR / "ml_artifacts"


def clear_cache():
    for loader in (_read_csv, _read_json, _article_lengths):
        loader.cache_clear()


# --- Reading and checking files -------------------------------------------------------

@lru_cache(maxsize=None)
def _read_csv(relative, columns):
    """Rows of a CSV as dicts. `columns` is the exact header (a tuple)."""
    path = artifacts_dir() / relative
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:  # utf-8-sig: some files start with a BOM
            reader = csv.reader(f)
            header = next(reader, None)
            if header is None or tuple(header) != columns:
                raise DataSourceError(f"{relative}: expected columns {list(columns)}, found {header}")
            rows = list(reader)
            if any(len(row) != len(columns) for row in rows):
                raise DataSourceError(f"{relative}: a row does not have {len(columns)} values")
            return [dict(zip(columns, row)) for row in rows]
    except OSError as exc:
        raise DataSourceError(f"{relative}: cannot read ({type(exc).__name__})") from exc


@lru_cache(maxsize=None)
def _read_json(relative):
    path = artifacts_dir() / relative
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise DataSourceError(f"{relative}: cannot read ({type(exc).__name__})") from exc
    except json.JSONDecodeError as exc:
        raise DataSourceError(f"{relative}: not valid JSON ({exc})") from exc


def _number(value, relative, kind=int):
    try:
        return kind(value)
    except (TypeError, ValueError):
        raise DataSourceError(f"{relative}: {value!r} is not a number") from None


def _check_names(found, expected, what, relative):
    if sorted(found) != sorted(expected):
        raise DataSourceError(f"{relative}: {what} {sorted(set(found))} do not match {sorted(expected)}")


def _percent(part, whole):
    return round(part / whole * 100, 1) if whole else 0.0


def max_len():
    relative = "model/model_config.json"
    value = _read_json(relative).get("max_len")
    if not isinstance(value, int) or value <= 0:
        raise DataSourceError(f"{relative}: max_len is missing or not a positive whole number")
    return value


# --- 1. Dataset size (a table, not a chart) ----------------------------------------------

def split_counts():
    relative = "data_story/split_counts.csv"
    rows = _read_csv(relative, ("split", "original_rows", "cleaned_rows"))
    _check_names([r["split"] for r in rows], SPLITS, "splits", relative)
    by_split = {r["split"]: r for r in rows}
    return {"splits": [
        {"split": s,
         "original_rows": _number(by_split[s]["original_rows"], relative),
         "cleaned_rows": _number(by_split[s]["cleaned_rows"], relative)}
        for s in SPLITS
    ]}


# --- 2. Category balance -----------------------------------------------------------------

def category_counts():
    relative = "data_story/category_counts.csv"
    rows = _read_csv(relative, ("split", "category", "count"))
    counts = {(r["split"], r["category"]): _number(r["count"], relative) for r in rows}
    if len(counts) != len(rows) or sorted(counts) != sorted((s, c) for s in SPLITS for c in CATEGORIES):
        raise DataSourceError(f"{relative}: expected one row for every split and category")
    result = []
    for s in SPLITS:
        numbers = [counts[(s, c)] for c in CATEGORIES]
        total = sum(numbers)
        result.append({"split": s, "total": total, "counts": numbers,
                       "percent": [_percent(n, total) for n in numbers]})
    return {"categories": CATEGORIES, "splits": SPLITS, "rows": result}


# --- 3. Article lengths ----------------------------------------------------------------------

@lru_cache(maxsize=None)
def _article_lengths():
    """{(split, category): Counter(word_count -> number of articles)}. Small, even for 60,000 rows."""
    relative = "data_story/article_lengths.csv"
    rows = _read_csv(relative, ("split", "category", "word_count", "character_count"))
    lengths = {}
    for r in rows:
        if r["split"] not in SPLITS or r["category"] not in CATEGORIES:
            raise DataSourceError(f"{relative}: unknown split or category {r['split']!r}, {r['category']!r}")
        words = _number(r["word_count"], relative)
        if words < 0:
            raise DataSourceError(f"{relative}: negative word_count {words}")
        lengths.setdefault((r["split"], r["category"]), Counter())[words] += 1
    return lengths


def length_params(query):
    """Check ?bin=&max=&category=&split= (missing or empty means the default). Raises InvalidQuery."""
    params = dict(LENGTH_DEFAULTS)
    for key in ("bin", "max"):
        raw = query.get(key, "")
        if raw != "":
            if not (raw.isascii() and raw.isdigit()):  # "²" and "৫" are digits to isdigit()
                raise InvalidQuery(f"'{key}' must be a whole number.")
            params[key] = int(raw)
    if params["bin"] not in LENGTH_BINS:
        raise InvalidQuery(f"'bin' must be one of {LENGTH_BINS}.")
    low, high = LENGTH_MAX_RANGE
    if not low <= params["max"] <= high or params["max"] % params["bin"]:
        raise InvalidQuery(f"'max' must be between {low} and {high} and a multiple of 'bin'.")
    params["category"] = _choice(query, "category", CATEGORIES)
    params["split"] = _choice(query, "split", SPLITS)
    return params


def _choice(query, key, allowed):
    value = query.get(key, "")
    if value == "":
        return None
    if value not in allowed:
        raise InvalidQuery(f"'{key}' must be one of {allowed}, or empty for all.")
    return value


def article_length_bins(bin=50, max=1500, category=None, split=None):  # noqa: A002 (names match the query)
    """Histogram of word counts in [0, max). Longer articles are counted in over_max, not drawn."""
    reads = max_len()
    words = Counter()
    for (s, c), counter in _article_lengths().items():
        if (split is None or s == split) and (category is None or c == category):
            words.update(counter)
    total = sum(words.values())
    bins = [{"start": start, "end": start + bin - 1,
             "count": sum(n for w, n in words.items() if start <= w < start + bin)}
            for start in range(0, max, bin)]
    over_max_len = sum(n for w, n in words.items() if w > reads)
    return {
        "bin": bin, "max": max, "category": category, "split": split,
        "bins": bins, "total": total,
        "over_max": sum(n for w, n in words.items() if w >= max),
        "max_len": reads, "over_max_len": over_max_len,
        "over_max_len_percent": _percent(over_max_len, total),
    }


# --- 4. Top words per category ----------------------------------------------------------------

def top_words_params(query):
    category = query.get("category", "")
    if category not in CATEGORIES:
        raise InvalidQuery(f"'category' is required and must be one of {CATEGORIES}.")
    raw = query.get("limit", "")
    limit = TOP_WORDS_DEFAULT_LIMIT
    if raw != "":
        low, high = TOP_WORDS_LIMIT
        if not (raw.isascii() and raw.isdigit()) or not low <= int(raw) <= high:
            raise InvalidQuery(f"'limit' must be a whole number from {low} to {high}.")
        limit = int(raw)
    return {"category": category, "limit": limit}


def top_words(category, limit=TOP_WORDS_DEFAULT_LIMIT):
    relative = "data_story/top_words_by_category.csv"
    rows = _read_csv(relative, ("category", "word", "count"))
    _check_names({r["category"] for r in rows}, CATEGORIES, "categories", relative)
    words = [{"word": r["word"], "count": _number(r["count"], relative)} for r in rows if r["category"] == category]
    words.sort(key=lambda w: -w["count"])  # largest first (stable, so ties keep the file order)
    return {"category": category, "limit": limit, "words": words[:limit]}


# --- 5. Confusion matrix (test split) ---------------------------------------------------------

def confusion_matrix():
    relative = "metrics/confusion_matrix.csv"
    rows = _read_csv(relative, ("", *CATEGORIES))  # the first column has no name: it holds the true category
    if [r[""] for r in rows] != CATEGORIES:
        raise DataSourceError(f"{relative}: rows must be the categories in the order {CATEGORIES}")
    counts = [[_number(r[c], relative) for c in CATEGORIES] for r in rows]
    return {"categories": CATEGORIES, "counts": counts,
            "row_percent": [[_percent(n, sum(row)) for n in row] for row in counts]}


# --- 6. Precision, recall and F1 per category ---------------------------------------------------

def category_scores():
    relative = "metrics/classification_report.json"
    report = _read_json(relative)
    result = []
    for c in CATEGORIES:
        scores = report.get(c) if isinstance(report, dict) else None
        if not isinstance(scores, dict) or not {"precision", "recall", "f1-score", "support"} <= set(scores):
            raise DataSourceError(f"{relative}: missing scores for {c!r}")
        values = [_number(scores[k], relative, float) for k in ("precision", "recall", "f1-score")]
        if not all(0 <= v <= 1 for v in values):
            raise DataSourceError(f"{relative}: scores for {c!r} must be between 0 and 1")
        result.append({"category": c, "precision": round(values[0], 3), "recall": round(values[1], 3),
                       "f1": round(values[2], 3), "support": int(_number(scores["support"], relative, float))})
    return {"categories": result}


# --- 7. LSTM against Logistic Regression ---------------------------------------------------------

def model_comparison():
    relative = "metrics/model_comparison.csv"
    rows = _read_csv(relative, ("model", "test_accuracy", "test_macro_f1", "test_weighted_f1",
                                "fresh_accuracy", "fresh_macro_f1", "trainable_parameters"))
    models = []
    for kind, marker in (("lstm", "LSTM"), ("lr", "Logistic")):  # same rule as seed_model_version
        found = [r for r in rows if marker in r["model"]]
        if len(found) != 1:
            raise DataSourceError(f"{relative}: need exactly one row whose name contains {marker!r}")
        row = found[0]
        accuracy = {k: _number(row[k], relative, float) for k in ("test_accuracy", "fresh_accuracy")}
        if not all(0 <= v <= 1 for v in accuracy.values()):
            raise DataSourceError(f"{relative}: accuracy must be between 0 and 1")
        models.append({"kind": kind, "name": row["model"],
                       "test_accuracy_percent": round(accuracy["test_accuracy"] * 100, 1),
                       "fresh_accuracy_percent": round(accuracy["fresh_accuracy"] * 100, 1)})
    fresh = _read_json("metrics/fresh_metrics.json").get("n_articles")
    if not isinstance(fresh, int) or fresh <= 0:
        raise DataSourceError("metrics/fresh_metrics.json: n_articles is missing or not a positive whole number")
    return {"models": models, "fresh_articles": fresh}


# --- The Data Story's top cards (UI refresh U3; not an API chart) -------------------------------

def dataset_overview():
    """Stat cards, the split table, the donut and Quick Info, all added up from the two count files.

    Nothing new is read: split_counts.csv and category_counts.csv, as for charts 1 and 2.
    """
    splits = split_counts()["splits"]
    counts = category_counts()
    original = sum(s["original_rows"] for s in splits)
    cleaned = sum(s["cleaned_rows"] for s in splits)

    def change(before, after):  # signed percent, and its size for "↓ 0.7%"
        value = _percent(after - before, before)
        return {"change_percent": value, "change_size": abs(value)}

    rows = [dict(s, **change(s["original_rows"], s["cleaned_rows"])) for s in splits]
    per_category = [sum(row["counts"][i] for row in counts["rows"]) for i in range(len(CATEGORIES))]
    articles = sum(per_category)
    return {
        "split_count": len(splits),
        "original_rows": original,
        "cleaned_rows": cleaned,
        **change(original, cleaned),
        "splits": rows,
        # Whole percents of the cleaned rows, e.g. [80, 10, 10]; the page shows them as they come out
        "split_ratio": [round(s["cleaned_rows"] / cleaned * 100) if cleaned else 0 for s in splits],
        "articles": articles,
        "categories": [{"category": c, "count": n, "percent": _percent(n, articles)}
                       for c, n in zip(CATEGORIES, per_category)],
    }
