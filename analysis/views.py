"""Data Story: the API (step 12, one read-only GET endpoint per chart) and the /story/ page (step 13).
Model Card and Fresh-data pages (step 14)."""
import logging

from django.shortcuts import render
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import analyst_required
from predictor.constants import CATEGORIES
from predictor.models import ModelVersion

from . import model_card, story, team_text

logger = logging.getLogger("analysis")


class InvalidQueryParameter(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "invalid_query"
    default_detail = "A query value is not allowed."


class DataUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "data_unavailable"
    default_detail = "The Data Story data is not available right now."


class StoryApiView(APIView):
    """Subclasses only say how to read the query and which story function to call."""

    permission_classes = [AllowAny]
    http_method_names = ["get", "options"]
    load = None  # story function

    def params(self, query):
        return {}

    def get(self, request):
        try:
            params = self.params(request.query_params)
        except story.InvalidQuery as exc:
            raise InvalidQueryParameter(str(exc))
        try:
            data = type(self).load(**params)
        except story.DataSourceError as exc:
            logger.error("Data Story file problem: %s", exc)  # the file name goes to the log, not to the user
            raise DataUnavailable()
        return Response(data)


class SplitCounts(StoryApiView):
    load = story.split_counts


class CategoryCounts(StoryApiView):
    load = story.category_counts


class ArticleLengthBins(StoryApiView):
    load = story.article_length_bins

    def params(self, query):
        return story.length_params(query)


class TopWords(StoryApiView):
    load = story.top_words

    def params(self, query):
        return story.top_words_params(query)


class ConfusionMatrix(StoryApiView):
    load = story.confusion_matrix


class CategoryScores(StoryApiView):
    load = story.category_scores


class ModelComparison(StoryApiView):
    load = story.model_comparison


# --- The /story/ page (step 13) ------------------------------------------------------------

# The page has two forms that both choose a category, so its query names differ from the API's.
LENGTH_QUERY = {"bin": "lengths_bin", "max": "lengths_max", "category": "lengths_category", "split": "lengths_split"}
LENGTH_MAX_CHOICES = [1000, 1500, 2000, 3000]


def _length_choice(request):
    """(params, unknown) from ?lengths_*=. An unknown value means the defaults, with a notice."""
    query = {name: request.GET.get(page_name, "") for name, page_name in LENGTH_QUERY.items()}
    try:
        return story.length_params(query), False
    except story.InvalidQuery:
        return dict(story.LENGTH_DEFAULTS), True


def _words_choice(request):
    category = request.GET.get("words_category", "") or CATEGORIES[0]
    try:
        return story.top_words_params({"category": category}), False
    except story.InvalidQuery:
        return story.top_words_params({"category": CATEGORIES[0]}), True


def story_page(request):
    length_params, length_unknown = _length_choice(request)
    word_params, word_unknown = _words_choice(request)
    try:  # read in page order, so the first broken file is the one logged
        splits = story.split_counts()["splits"]
        counts = story.category_counts()
        matrix = story.confusion_matrix()
        overview = story.dataset_overview()
        context = {
            "splits": splits,
            "overview": overview,
            # The donut's data, added up on the server (story.js only draws it; the API stays as it is)
            "balance": {"articles": overview["articles"], "categories": overview["categories"]},
            "balance_rows": [  # one table row per category: (count, percent) for each split
                {"category": c, "cells": [(row["counts"][i], row["percent"][i]) for row in counts["rows"]]}
                for i, c in enumerate(counts["categories"])
            ],
            "lengths": story.article_length_bins(**length_params),
            "words": story.top_words(**word_params),
            "matrix_rows": [
                {"category": c, "cells": list(zip(matrix["counts"][i], matrix["row_percent"][i]))}
                for i, c in enumerate(matrix["categories"])
            ],
            "scores": story.category_scores()["categories"],
            "comparison": story.model_comparison(),
        }
    except story.DataSourceError as exc:
        logger.error("Data Story file problem: %s", exc)
        return render(request, "analysis/story.html", {"unavailable": True}, status=503)

    context.update({
        "categories": CATEGORIES,
        "split_names": story.SPLITS,
        "bin_choices": story.LENGTH_BINS,
        "max_choices": sorted(set(LENGTH_MAX_CHOICES) | {length_params["max"]}),  # a valid max from the URL stays visible
        "length_unknown": length_unknown,
        "word_unknown": word_unknown,
        "texts": {chart.replace("-", "_"): team_text.section_text(chart) for chart in team_text.CHARTS},
    })
    return render(request, "analysis/story.html", context)


# --- The /model-card/ page (step 14) ------------------------------------------------------

def _part(load, what):
    """load() or None if its file is missing or broken (that part of the page shows a notice)."""
    try:
        return load()
    except story.DataSourceError as exc:
        logger.error("Model Card file problem (%s): %s", what, exc)
        return None


def model_card_page(request):
    version = ModelVersion.objects.filter(kind=ModelVersion.Kind.LSTM, is_active=True).first()
    comparison = _part(story.model_comparison, "comparison")
    context = {
        "version": version,
        "fresh_articles": _part(model_card.fresh_article_count, "fresh count"),
        "comparison": comparison,
        "higher": model_card.higher_scores(comparison) if comparison else None,
        "card": _part(model_card.model_card, "model card"),
        "fresh": _part(model_card.fresh_predictions, "fresh predictions"),
        "pair": _part(model_card.technology_lifestyle, "confusion matrix"),
    }
    return render(request, "analysis/model_card.html", context)


# --- The /predict/fresh/ page (step 14, analysts only) ------------------------------------

@analyst_required
def fresh_page(request):
    try:
        fresh = model_card.fresh_predictions()
    except story.DataSourceError as exc:
        logger.error("Fresh-data file problem: %s", exc)
        return render(request, "analysis/fresh.html", {"unavailable": True}, status=503)
    return render(request, "analysis/fresh.html", {"fresh": fresh})
