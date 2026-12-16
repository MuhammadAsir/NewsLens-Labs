"""Batch CSV (step 11): classify every row of a checked file inside the request (no background job).

One bad row never stops the others. Any other error marks the job failed. The job always ends
done or failed (try/finally), never stuck in running.
"""
import csv
import logging

from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import BatchJob, BatchResult
from .services import InvalidArticle, PredictionError, classify
from .validators import validate_article_text

logger = logging.getLogger("predictor")

SAVE_EVERY = 50  # BatchResult rows per bulk_create
PREVIEW_CHARS = 120  # BatchResult.text_preview max_length
ERROR_CHARS = 200  # BatchResult.error max_length
FAILED_MESSAGE = "Something went wrong while classifying the file. Rows saved before the problem are shown."


def make_preview(text):
    """Spaces and newlines become one space; cut to 120 characters with "…" at the end."""
    text = " ".join((text or "").split())
    if len(text) > PREVIEW_CHARS:
        text = text[:PREVIEW_CHARS - 1] + "…"
    return text


def classify_row(job, number, text):
    """An unsaved BatchResult: the category, or the error message for this one row."""
    result = BatchResult(job=job, row_number=number, text_preview=make_preview(text))
    try:
        clean = validate_article_text(text)  # the same check as one article on Home
        prediction = classify(clean, model="lstm")
    except ValidationError as exc:
        result.error = exc.messages[0][:ERROR_CHARS]
    except (InvalidArticle, PredictionError) as exc:  # classify() already logged a PredictionError
        result.error = str(exc)[:ERROR_CHARS]
    else:
        result.category = prediction["category"]
        result.confidence = prediction["confidence"]
    return result


def save_results(job, results):
    """bulk_create the waiting rows and count them, so the counts always match what is saved."""
    BatchResult.objects.bulk_create(results)
    errors = sum(1 for result in results if result.error)
    job.error_rows += errors
    job.done_rows += len(results) - errors
    results.clear()


def run_batch(user, filename, texts):
    """Create the job, classify every text and return the finished job (done or failed)."""
    job = BatchJob.objects.create(user=user, filename=filename, status=BatchJob.Status.RUNNING, total_rows=len(texts))
    waiting = []
    try:
        for number, text in enumerate(texts, start=1):
            waiting.append(classify_row(job, number, text))
            if len(waiting) == SAVE_EVERY:
                save_results(job, waiting)
        save_results(job, waiting)
        job.status = BatchJob.Status.DONE
    except Exception as exc:
        # The traceback and the error type, never the article text.
        logger.exception("Batch job %s failed (error=%s)", job.pk, type(exc).__name__)
        job.status = BatchJob.Status.FAILED
        job.error_message = FAILED_MESSAGE
    finally:
        if job.status == BatchJob.Status.RUNNING:  # e.g. the worker was stopped in the middle
            job.status = BatchJob.Status.FAILED
            job.error_message = FAILED_MESSAGE
        job.finished_at = timezone.now()
        job.save(update_fields=["status", "done_rows", "error_rows", "error_message", "finished_at"])
    return job


# A spreadsheet runs a cell that starts with one of these as a formula (CSV injection).
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
DOWNLOAD_COLUMNS = ["row_number", "text_preview", "category", "confidence", "error"]


def safe_cell(value):
    """The cell as text; a leading ' makes Excel or Sheets show it as text instead of running it."""
    text = "" if value is None else str(value)
    return "'" + text if text.startswith(FORMULA_START) else text


def write_results_csv(job, out):
    """Write the job's results to out (a file or an HttpResponse) with csv.writer, every cell made safe."""
    writer = csv.writer(out)
    writer.writerow(DOWNLOAD_COLUMNS)
    for row in job.results.order_by("row_number").values_list(*DOWNLOAD_COLUMNS):
        writer.writerow([safe_cell(value) for value in row])
