import logging
from datetime import datetime, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from .constants import CATEGORIES
from .batch import run_batch, write_results_csv
from .forms import ArticleForm, BatchUploadForm
from .models import BatchJob, Prediction
from .services import (
    InvalidArticle, ModelNotReady, PredictionError, get_active_model_version, get_predictor, save_prediction,
)

logger = logging.getLogger("predictor")

# Session keys (DESIGN.md §2). The text waits here while a guest logs in or registers.
PENDING = "pending_article"
PENDING_AT = "pending_article_at"
TRIED = "pending_article_tried"  # set once the automatic try after login has run: never try twice by itself

MODEL_ERROR = "The model could not classify this text right now. Please try again."
HOME_TEMPLATE = "predictor/home.html"


def home(request):
    if request.method == "POST":
        form = ArticleForm(request.POST)
        if not form.is_valid():
            return render(request, HOME_TEMPLATE, {"form": form})  # 200, the text stays in the box
        text = form.cleaned_data["text"]
        if not request.user.is_authenticated:
            # A guest never runs the model. Keep the text and ask them to log in.
            request.session[PENDING] = text
            request.session[PENDING_AT] = timezone.now().isoformat()
            request.session.pop(TRIED, None)  # new text: one automatic try again
            return redirect(f"{reverse('login')}?next={reverse('home')}")  # fixed path, not from user input
        return _classify(request, form, text, automatic=False)

    text = _pending_text(request)
    if text is None:
        return render(request, HOME_TEMPLATE, {"form": ArticleForm()})
    if not request.user.is_authenticated or request.session.get(TRIED):
        # Guest, or the automatic try already failed: show the kept text, do not run the model.
        return render(request, HOME_TEMPLATE, {"form": ArticleForm(initial={"text": text})})

    form = ArticleForm({"text": text})
    if not form.is_valid():  # check again: the rules may have changed since the guest sent it
        _forget_pending(request.session)
        return render(request, HOME_TEMPLATE, {"form": form})
    request.session[TRIED] = True
    return _classify(request, form, form.cleaned_data["text"], automatic=True)


def _classify(request, form, text, automatic):
    """Save the prediction and redirect (POST-redirect-GET). On failure show the form with the text."""
    try:
        prediction = save_prediction(request.user, text)
    except InvalidArticle as exc:
        form.add_error("text", str(exc))
        if automatic:
            _forget_pending(request.session)
        return render(request, HOME_TEMPLATE, {"form": form})
    except ModelNotReady:
        logger.error("No active LSTM model version. Run: python manage.py seed_model_version")
        return _model_error(request, form)
    except PredictionError:  # classify() already logged it, without the text
        return _model_error(request, form)

    _forget_pending(request.session)  # only after a successful save
    if automatic:
        messages.success(request, "Your saved text was classified.")
    return redirect("prediction_detail", pk=prediction.pk)


def _model_error(request, form):
    """503 with the text still in the box. The kept text in the session is not touched."""
    form.add_error(None, MODEL_ERROR)
    # SessionMiddleware does not save the session for 5xx responses, so save it here;
    # otherwise the "tried" mark is lost and every visit to Home would run the model again.
    request.session.save()
    return render(request, HOME_TEMPLATE, {"form": form}, status=503)


def _pending_text(request):
    """The kept text, or None. Text older than PENDING_ARTICLE_TTL_MINUTES is removed with a message."""
    text = request.session.get(PENDING)
    if text is None:
        return None
    minutes = settings.PENDING_ARTICLE_TTL_MINUTES
    try:
        saved_at = datetime.fromisoformat(request.session.get(PENDING_AT, ""))
    except (TypeError, ValueError):
        saved_at = None
    if saved_at is None or timezone.now() - saved_at > timedelta(minutes=minutes):
        _forget_pending(request.session)
        messages.info(request, f"Your saved text expired after {minutes} minutes. Please paste it again.")
        return None
    return text


def _forget_pending(session):
    for key in (PENDING, PENDING_AT, TRIED):
        session.pop(key, None)


@login_required
def prediction_detail(request, pk):
    # for_user: someone else's prediction gives 404 (not 403), so ids of other users are not revealed.
    prediction = get_object_or_404(Prediction.objects.for_user(request.user).select_related("model_version"), pk=pk)
    probabilities = sorted(prediction.probabilities.items(), key=lambda item: item[1], reverse=True)
    return render(request, "predictor/prediction_detail.html", {
        "prediction": prediction,
        "probabilities": [(name, round(value * 100, 1)) for name, value in probabilities],
    })


HISTORY_PAGE_SIZE = 20


@login_required
def history(request):
    """The user's own predictions, newest first, 20 per page, optional ?category= filter."""
    predictions = (
        Prediction.objects.for_user(request.user)  # never .all(): only this user's rows
        .select_related("model_version")
        .order_by("-created_at", "-pk")
    )
    category = request.GET.get("category", "")
    if category not in CATEGORIES:  # anything else is ignored: show all
        category = ""
    if category:
        predictions = predictions.filter(category=category)
    page = Paginator(predictions, HISTORY_PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "predictor/history.html", {"page": page, "category": category, "categories": CATEGORIES})


@login_required
@require_POST  # GET gives 405: a link or an <img> can never delete anything
def prediction_delete(request, pk):
    # for_user again: someone else's prediction gives 404, the same as one that does not exist.
    prediction = get_object_or_404(Prediction.objects.for_user(request.user), pk=pk)
    prediction.delete()
    logger.info("Prediction %s deleted by user %s", pk, request.user.pk)
    messages.success(request, "The prediction was deleted.")
    return redirect("history")


RECENT_JOBS = 10
BATCH_PAGE_SIZE = 50
BATCH_TEMPLATE = "predictor/batch.html"


@login_required
@require_http_methods(["GET", "POST"])
def batch(request):
    """Upload a CSV. The whole file is checked first; a wrong file creates nothing."""
    if request.method == "POST":
        form = BatchUploadForm(request.POST, request.FILES)
        if form.is_valid():
            if not _model_is_ready():
                form.add_error(None, MODEL_ERROR)
                return render(request, BATCH_TEMPLATE, _batch_context(request, form), status=503)
            data = form.cleaned_data["file"]
            job = run_batch(request.user, data["name"], data["texts"])
            logger.info("Batch job %s: %s rows, %s errors, %s", job.pk, job.total_rows, job.error_rows, job.status)
            return redirect("batch_detail", pk=job.pk)  # POST-redirect-GET: refresh does not upload again
    else:
        form = BatchUploadForm()
    return render(request, BATCH_TEMPLATE, _batch_context(request, form))


def _model_is_ready():
    """The active LSTM version in the DB and the loaded model files. Checked before any job is created."""
    try:
        get_active_model_version("lstm")
        get_predictor()
    except ModelNotReady:
        logger.error("No active LSTM model version. Run: python manage.py seed_model_version")
        return False
    except Exception as exc:
        logger.exception("The predictor could not be loaded (error=%s)", type(exc).__name__)
        return False
    return True


def _batch_context(request, form):
    jobs = BatchJob.objects.filter(user=request.user).order_by("-created_at", "-pk")[:RECENT_JOBS]
    return {"form": form, "jobs": jobs}


@login_required
def batch_detail(request, pk):
    # user=request.user: someone else's job gives 404, the same as one that does not exist.
    job = get_object_or_404(BatchJob, pk=pk, user=request.user)
    page = Paginator(job.results.order_by("row_number"), BATCH_PAGE_SIZE).get_page(request.GET.get("page"))
    return render(request, "predictor/batch_detail.html", {"job": job, "page": page})


@login_required
def batch_download(request, pk):
    """The results as a CSV file. A failed job gives the rows saved before the problem."""
    job = get_object_or_404(BatchJob, pk=pk, user=request.user)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    # A fixed name: the user's own file name never goes into a header.
    response["Content-Disposition"] = f'attachment; filename="batch-{job.pk}-results.csv"'
    response.write("\ufeff")  # BOM, so Excel shows Bangla correctly (utf-8-sig)
    write_results_csv(job, response)
    return response
