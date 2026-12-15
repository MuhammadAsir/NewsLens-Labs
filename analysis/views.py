"""Data Story API (step 12): one read-only GET endpoint per chart. Plain data, no colours."""
import logging

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import story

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
