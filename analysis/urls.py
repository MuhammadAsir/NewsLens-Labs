from django.urls import path

from . import views

# /api/story/<chart>/ ; URL name story_api_<chart> with "_" for "-" (DESIGN.md §2).
API_VIEWS = {
    "split-counts": views.SplitCounts,
    "category-counts": views.CategoryCounts,
    "article-length-bins": views.ArticleLengthBins,
    "top-words": views.TopWords,
    "confusion-matrix": views.ConfusionMatrix,
    "category-scores": views.CategoryScores,
    "model-comparison": views.ModelComparison,
}

urlpatterns = [
    path("story/", views.story_page, name="story"),
    path("model-card/", views.model_card_page, name="model_card"),
    path("predict/fresh/", views.fresh_page, name="fresh"),
] + [
    path(f"api/story/{chart}/", view.as_view(), name=f"story_api_{chart.replace('-', '_')}")
    for chart, view in API_VIEWS.items()
]
