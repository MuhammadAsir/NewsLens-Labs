"""A safe wrapper around newslens_predict.py (that file is never changed).

- get_predictor(): the one shared NewsLensPredictor.
- classify(): predict + check the result. Errors are never hidden, and an LSTM
  failure never falls back to Logistic Regression.
"""
import logging
import threading
import time

from django.conf import settings
from django.db import transaction
from newslens_predict import InvalidArticle, NewsLensPredictor  # noqa: F401  (InvalidArticle is re-exported)

from .models import ModelVersion, Prediction

logger = logging.getLogger("predictor")

MODELS = ("lstm", "lr")
RESULT_KEYS = {"category", "confidence", "probabilities", "word_count", "warnings"}

_predictor = None
_lock = threading.Lock()
_models_used = set()  # which models have already been run once (to log the slow first call)


class PredictionError(Exception):
    """The model failed or returned something wrong. The message is safe to show."""


class ModelNotReady(Exception):
    """No active ModelVersion in the database (run seed_model_version)."""


def get_predictor():
    """Create the predictor once. Double-checked locking: cheap check first, lock only if empty."""
    global _predictor
    if _predictor is None:
        with _lock:
            if _predictor is None:  # check again: another thread may have created it while we waited
                model_dir = settings.BASE_DIR / "ml_artifacts" / "model"  # from BASE_DIR, not the current folder
                _predictor = NewsLensPredictor(model_dir)
                logger.info("Predictor created from %s", model_dir)
    return _predictor


def classify(text, model="lstm"):
    """Return the checked result dict. InvalidArticle passes through for the view to show."""
    if model not in MODELS:
        raise ValueError("model must be 'lstm' or 'lr'")
    started = time.perf_counter()
    try:
        predictor = get_predictor()
        result = predictor.predict(text, model=model)
    except InvalidArticle:
        raise
    except Exception as exc:
        # Log the error and traceback, never the article text. No fallback to the other model.
        logger.exception("Prediction failed (model=%s, error=%s)", model, type(exc).__name__)
        raise PredictionError("The model could not classify this text. Please try again later.") from exc

    if model not in _models_used:
        _models_used.add(model)
        logger.info("First %s prediction took %.2f s (includes loading the model)", model, time.perf_counter() - started)

    _validate_result(result, predictor.categories)
    return result


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _validate_result(result, categories):
    """Raise PredictionError unless the result has the exact shape and values we rely on."""
    problem = _find_problem(result, categories)
    if problem:
        logger.error("Model result rejected: %s", problem)
        raise PredictionError("The model returned an unexpected result.")


def _find_problem(result, categories):
    if not isinstance(result, dict) or set(result) != RESULT_KEYS:
        return "wrong keys"

    probabilities = result["probabilities"]
    if not isinstance(probabilities, dict) or set(probabilities) != set(categories) or len(probabilities) != len(categories):
        return "probabilities keys differ from the categories"
    if not all(_is_number(p) and 0 <= p <= 1 for p in probabilities.values()):
        return "a probability is not a number in [0, 1]"
    if abs(sum(probabilities.values()) - 1) > 1e-3:  # the predictor rounds to 4 decimals
        return "probabilities do not sum to 1"

    category = result["category"]
    if category not in probabilities or probabilities[category] != max(probabilities.values()):
        return "category is not the most likely one"
    if not _is_number(result["confidence"]) or abs(result["confidence"] - probabilities[category]) > 1e-4:
        return "confidence does not match the category probability"

    word_count = result["word_count"]
    if not isinstance(word_count, int) or isinstance(word_count, bool) or word_count < 1:
        return "word_count is not a positive integer"
    warnings = result["warnings"]
    if not isinstance(warnings, list) or not all(isinstance(w, str) for w in warnings):
        return "warnings is not a list of strings"
    return None


def get_active_model_version(kind="lstm"):
    version = ModelVersion.objects.filter(kind=kind, is_active=True).first()
    if version is None:
        raise ModelNotReady(f"No active {kind} model version. Run: python manage.py seed_model_version")
    return version


def save_prediction(user, text):
    """Classify text with the LSTM and store it for user. Returns the new Prediction.

    Raises ModelNotReady, InvalidArticle or PredictionError before anything is saved.
    Logs numbers only, never the text.
    """
    started = time.perf_counter()
    version = get_active_model_version("lstm")
    result = classify(text)  # always LSTM; no fallback to LR
    with transaction.atomic():  # the row is written whole or not at all
        prediction = Prediction.objects.create(
            user=user, text=text, word_count=result["word_count"], category=result["category"],
            confidence=result["confidence"], probabilities=result["probabilities"],
            warnings=result["warnings"], model_version=version,
        )
    logger.info(
        "Prediction %s saved: user=%s category=%s confidence=%.4f words=%s time=%dms",
        prediction.pk, user.pk, prediction.category, prediction.confidence, prediction.word_count,
        (time.perf_counter() - started) * 1000,
    )
    return prediction
