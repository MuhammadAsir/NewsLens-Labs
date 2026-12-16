"""Step 11 (download): the results CSV, safe from CSV (formula) injection, only for the job's owner."""
import csv
import io
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings

from newslens_site.testing import PLAIN_STATIC

from .batch import run_batch, safe_cell
from .models import BatchResult
from .test_services import good_result
from .testing import make_bangla_text

User = get_user_model()
PASSWORD = "pw-12345-xyz-Shila"
ATTACK = '=HYPERLINK("http://example.com/x","click")'


class SafeCellTests(SimpleTestCase):
    def test_formula_starts_get_a_quote(self):
        for start in ("=", "+", "-", "@", "\t", "\r"):
            self.assertEqual(safe_cell(start + "1+1"), "'" + start + "1+1")

    def test_normal_values_are_unchanged(self):
        for value, expected in (("খেলা", "খেলা"), (0.94, "0.94"), (3, "3"), (None, ""), ("", ""), ("a=b", "a=b")):
            self.assertEqual(safe_cell(value), expected)


@override_settings(STORAGES=PLAIN_STATIC)
class BatchDownloadTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("shila", password=PASSWORD)
        self.other = User.objects.create_user("other", password=PASSWORD)
        self.client.force_login(self.user)
        with mock.patch("predictor.batch.classify", return_value=good_result("Business")):
            self.job = run_batch(self.user, 'my "news".csv', [make_bangla_text(25), ATTACK])

    def download(self, job=None):
        return self.client.get(f"/predict/batch/{(job or self.job).pk}/download/", secure=True)

    def rows(self, response):
        content = response.content.decode("utf-8")
        self.assertTrue(content.startswith("﻿"))  # BOM for Excel
        return list(csv.reader(io.StringIO(content[1:], newline="")))

    def test_file_headers(self):
        response = self.download()
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        # Fixed name: the user's file name (with its quotes) is not in the header.
        self.assertEqual(response["Content-Disposition"], f'attachment; filename="batch-{self.job.pk}-results.csv"')

    def test_columns_and_rows(self):
        rows = self.rows(self.download())
        self.assertEqual(rows[0], ["row_number", "text_preview", "category", "confidence", "error"])
        self.assertEqual(rows[1][0], "1")
        self.assertEqual(rows[1][2:4], ["Business", "0.94"])
        self.assertEqual(rows[1][4], "")
        self.assertEqual(rows[2][2:4], ["", ""])
        self.assertEqual(rows[2][4], "No Bangla words were found. Please paste a news article written in Bangla.")

    def test_hyperlink_cell_starts_with_a_quote(self):
        rows = self.rows(self.download())
        self.assertEqual(rows[2][1], "'" + ATTACK)

    def test_error_cell_is_made_safe_too(self):
        BatchResult.objects.filter(job=self.job, row_number=2).update(error="@SUM(1,2)")
        self.assertEqual(self.rows(self.download())[2][4], "'@SUM(1,2)")

    def test_detail_page_has_the_download_button(self):
        page = self.client.get(f"/predict/batch/{self.job.pk}/", secure=True)
        self.assertContains(page, f'href="/predict/batch/{self.job.pk}/download/"')

    def test_failed_job_downloads_its_saved_rows(self):
        with mock.patch("predictor.batch.classify", side_effect=[good_result("Sports")] * 50 + [RuntimeError("x")]):
            with self.assertLogs("predictor", level="ERROR"):
                job = run_batch(self.user, "big.csv", [make_bangla_text(25)] * 60)
        self.assertEqual(job.status, "failed")
        self.assertEqual(len(self.rows(self.download(job))), 1 + 50)

    def test_someone_elses_job_is_404(self):
        with mock.patch("predictor.batch.classify", return_value=good_result("Sports")):
            theirs = run_batch(self.other, "theirs.csv", [make_bangla_text(25)])
        self.assertEqual(self.download(theirs).status_code, 404)

    def test_login_is_required(self):
        self.client.logout()
        url = f"/predict/batch/{self.job.pk}/download/"
        response = self.client.get(url, secure=True)
        self.assertRedirects(response, f"/login/?next={url}", fetch_redirect_response=False)
