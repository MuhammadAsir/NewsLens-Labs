"""Step 11 (process): run_batch and the batch / batch_detail views."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from newslens_site.testing import PLAIN_STATIC

from .batch import FAILED_MESSAGE, make_preview, run_batch
from .models import BatchJob, BatchResult, Prediction
from .services import InvalidArticle, PredictionError
from .test_batch_upload import csv_bytes
from .test_services import good_result
from .test_views import make_model_version
from .testing import make_bangla_text

User = get_user_model()
PASSWORD = "pw-12345-xyz-Karim"
SHORT = "মাত্র কয়েকটা শব্দ"  # fewer than 20 Bangla words: the validator rejects it


class PreviewTests(TestCase):
    def test_spaces_and_newlines_become_one_space(self):
        self.assertEqual(make_preview("  এক\n\nদুই\t তিন  "), "এক দুই তিন")

    def test_long_text_is_cut_to_120_with_an_ellipsis(self):
        preview = make_preview("ক" * 500)
        self.assertEqual(len(preview), 120)
        self.assertTrue(preview.endswith("…"))
        self.assertEqual(make_preview("খ" * 120), "খ" * 120)


class RunBatchTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("karim", password=PASSWORD)
        patcher = mock.patch("predictor.batch.classify", return_value=good_result("Sports"))
        self.classify = patcher.start()
        self.addCleanup(patcher.stop)

    def results(self, job):
        return list(job.results.order_by("row_number").values_list("row_number", "category", "error"))

    def test_three_good_rows(self):
        texts = [make_bangla_text(25, topic) for topic in ("sports", "business", "technology")]
        job = run_batch(self.user, "news.csv", texts)
        self.assertEqual((job.status, job.total_rows, job.done_rows, job.error_rows), ("done", 3, 3, 0))
        self.assertIsNotNone(job.finished_at)
        self.assertEqual(self.results(job), [(1, "Sports", ""), (2, "Sports", ""), (3, "Sports", "")])
        self.classify.assert_called_with(texts[2], model="lstm")
        self.assertEqual(Prediction.objects.count(), 0)  # batch results never go to History

    def test_one_bad_row_does_not_stop_the_others(self):
        job = run_batch(self.user, "news.csv", [SHORT, make_bangla_text(25)])
        self.assertEqual((job.status, job.done_rows, job.error_rows), ("done", 1, 1))
        self.assertEqual(self.results(job), [
            (1, "", "The text must have at least 20 Bangla words."), (2, "Sports", ""),
        ])
        self.assertEqual(self.classify.call_count, 1)  # the bad row never reached the model
        bad = job.results.get(row_number=1)
        self.assertIsNone(bad.confidence)
        self.assertEqual(bad.text_preview, SHORT)

    def test_empty_cell_is_a_row_error(self):
        job = run_batch(self.user, "news.csv", ["   "])
        self.assertEqual(self.results(job), [(1, "", "Please paste a news article.")])

    def test_prediction_error_and_invalid_article_are_row_errors(self):
        self.classify.side_effect = [
            PredictionError("The model returned an unexpected result."),
            InvalidArticle("No Bangla words were found. Please paste a Bangla news article."),
            good_result("Crime"),
        ]
        job = run_batch(self.user, "news.csv", [make_bangla_text(25)] * 3)
        self.assertEqual((job.status, job.done_rows, job.error_rows), ("done", 1, 2))
        self.assertEqual(self.results(job), [
            (1, "", "The model returned an unexpected result."),
            (2, "", "No Bangla words were found. Please paste a Bangla news article."),
            (3, "Crime", ""),
        ])

    def test_unexpected_error_marks_the_job_failed_and_logs_no_text(self):
        secret = "গোপন " + make_bangla_text(25)
        self.classify.side_effect = RuntimeError("boom")
        with self.assertLogs("predictor", level="ERROR") as logs:
            job = run_batch(self.user, "news.csv", [secret])
        job.refresh_from_db()
        self.assertEqual((job.status, job.error_message), ("failed", FAILED_MESSAGE))
        self.assertIsNotNone(job.finished_at)
        self.assertIn("RuntimeError", logs.output[0])
        self.assertNotIn("গোপন", "\n".join(logs.output))

    def test_rows_are_saved_50_at_a_time_and_kept_when_the_job_fails(self):
        self.classify.side_effect = [good_result("Sports")] * 60 + [RuntimeError("boom")]
        with self.assertLogs("predictor", level="ERROR"):
            job = run_batch(self.user, "news.csv", [make_bangla_text(25)] * 70)
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.results.count(), 50)  # the first full group of 50; 51-60 were not saved yet
        self.assertEqual((job.done_rows, job.error_rows), (50, 0))  # counts match the saved rows

    def test_job_is_never_left_running(self):
        self.classify.side_effect = KeyboardInterrupt  # not an Exception: it passes through, finally still runs
        with self.assertRaises(KeyboardInterrupt):
            run_batch(self.user, "news.csv", [make_bangla_text(25)])
        job = BatchJob.objects.get()
        self.assertEqual(job.status, "failed")
        self.assertIsNotNone(job.finished_at)


@override_settings(STORAGES=PLAIN_STATIC)
class BatchViewTests(TestCase):
    def setUp(self):
        make_model_version()
        self.user = User.objects.create_user("karim", password=PASSWORD)
        self.other = User.objects.create_user("other", password=PASSWORD)
        self.client.force_login(self.user)
        for target, value in (("predictor.batch.classify", good_result("Sports")), ("predictor.views.get_predictor", object())):
            patcher = mock.patch(target, return_value=value)
            setattr(self, target.split(".")[-1], patcher.start())
            self.addCleanup(patcher.stop)

    def post(self, content, name="news.csv"):
        upload = SimpleUploadedFile(name, content, content_type="text/csv")
        return self.client.post("/predict/batch/", {"file": upload}, secure=True)

    def assert_nothing_created(self):
        self.assertEqual(BatchJob.objects.count(), 0)
        self.assertEqual(BatchResult.objects.count(), 0)

    def test_login_is_required(self):
        self.client.logout()
        for url in ("/predict/batch/", "/predict/batch/1/"):
            response = self.client.get(url, secure=True)
            self.assertRedirects(response, f"/login/?next={url}", fetch_redirect_response=False)

    def test_get_shows_the_form_and_the_limits(self):
        response = self.client.get("/predict/batch/", secure=True)
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertContains(response, 'accept=".csv"')
        self.assertContains(response, "up to 200 rows · up to 2 MB")
        self.assertContains(response, "You have not uploaded a file yet.")

    def test_drawer_marks_batch_as_the_current_page(self):
        html = self.client.get("/predict/batch/", secure=True).content.decode()
        self.assertIn('<a href="/predict/batch/" class="nav-link', html)
        link = html[html.index('href="/predict/batch/" class="nav-link'):]
        self.assertIn('aria-current="page"', link[:link.index(">")])
        history = html[html.index('href="/predict/history/"'):]
        self.assertNotIn('aria-current="page"', history[:history.index(">")])

    def test_home_tab_uses_the_batch_url(self):
        self.assertContains(self.client.get("/", secure=True), '<a href="/predict/batch/" class="tab">CSV batch</a>')
        self.client.logout()
        self.assertContains(self.client.get("/", secure=True), 'href="/login/?next=/predict/batch/" class="tab"')

    def test_good_file_redirects_to_the_job(self):
        texts = [make_bangla_text(25, topic) for topic in ("sports", "business", "technology")]
        response = self.post(csv_bytes(texts))
        job = BatchJob.objects.get()
        self.assertRedirects(response, f"/predict/batch/{job.pk}/", fetch_redirect_response=False)
        self.assertEqual((job.user, job.filename, job.status, job.done_rows), (self.user, "news.csv", "done", 3))

        page = self.client.get(f"/predict/batch/{job.pk}/", secure=True)
        self.assertContains(page, "badge-success")
        self.assertContains(page, "3 rows · 3 classified · 0 with an error")
        self.assertContains(page, texts[0][:50])
        listing = self.client.get("/predict/batch/", secure=True)
        self.assertContains(listing, f'href="/predict/batch/{job.pk}/"')

    def test_mixed_file_shows_the_row_error(self):
        self.post(csv_bytes([make_bangla_text(25), SHORT]))
        job = BatchJob.objects.get()
        page = self.client.get(f"/predict/batch/{job.pk}/", secure=True)
        self.assertContains(page, "1 classified · 1 with an error")
        self.assertContains(page, "⚠ The text must have at least 20 Bangla words.")

    @override_settings(BATCH_MAX_ROWS=200)
    def test_201_rows_create_nothing(self):
        response = self.post(csv_bytes([make_bangla_text(25)] * 201))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The file has more than 200 rows.")
        self.assert_nothing_created()
        self.classify.assert_not_called()

    @override_settings(BATCH_MAX_BYTES=1024 * 1024)
    def test_big_file_creates_nothing(self):
        response = self.post(csv_bytes(["ক" * 400_000]))
        self.assertContains(response, "The file is too big (max 1 MB).")
        self.assert_nothing_created()

    def test_wrong_files_create_nothing(self):
        cases = {
            b"": "The file is empty.",
            csv_bytes(["x"], header=("body",)): "The file needs a column named",
            csv_bytes(["লেখা"], encoding="utf-16"): "The file must be UTF-8.",
            b"text\nab\x00c\n": "The file contains NUL bytes.",
        }
        for content, message in cases.items():
            self.assertContains(self.post(content), message)
        self.assert_nothing_created()

    def test_no_active_model_version_gives_503_and_no_job(self):
        from .models import ModelVersion
        ModelVersion.objects.update(is_active=False)
        with self.assertLogs("predictor", level="ERROR"):
            response = self.post(csv_bytes([make_bangla_text(25)]))
        self.assertContains(response, "The model could not classify this text right now.", status_code=503)
        self.assert_nothing_created()

    def test_model_files_that_do_not_load_give_503_and_no_job(self):
        self.get_predictor.side_effect = FileNotFoundError("vocab.json")
        with self.assertLogs("predictor", level="ERROR"):
            response = self.post(csv_bytes([make_bangla_text(25)]))
        self.assertEqual(response.status_code, 503)
        self.assert_nothing_created()

    def test_classify_failure_marks_the_job_failed(self):
        self.classify.side_effect = RuntimeError("boom")  # a stub that fails in an unexpected way
        with self.assertLogs("predictor", level="ERROR"):
            response = self.post(csv_bytes([make_bangla_text(25)]))
        job = BatchJob.objects.get()
        self.assertRedirects(response, f"/predict/batch/{job.pk}/", fetch_redirect_response=False)
        self.assertEqual(job.status, "failed")
        page = self.client.get(f"/predict/batch/{job.pk}/", secure=True)
        self.assertContains(page, "badge-error")
        self.assertContains(page, FAILED_MESSAGE)

    def test_someone_elses_job_is_404(self):
        job = run_batch(self.other, "theirs.csv", [make_bangla_text(25)])
        self.assertEqual(self.client.get(f"/predict/batch/{job.pk}/", secure=True).status_code, 404)
        self.assertNotContains(self.client.get("/predict/batch/", secure=True), "theirs.csv")

    def test_results_are_paged_50_at_a_time(self):
        job = run_batch(self.user, "news.csv", [make_bangla_text(25)] * 120)
        first = self.client.get(f"/predict/batch/{job.pk}/", secure=True)
        self.assertEqual([r.row_number for r in first.context["page"].object_list], list(range(1, 51)))
        self.assertContains(first, "Page 1 of 3")
        last = self.client.get(f"/predict/batch/{job.pk}/?page=3", secure=True)
        self.assertEqual(len(last.context["page"].object_list), 20)
