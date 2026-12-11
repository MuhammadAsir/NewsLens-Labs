import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase

from .constants import CATEGORIES
from .models import BatchJob, BatchResult, ModelVersion, Prediction, validate_basename


def make_version(kind="lstm", name="Bidirectional LSTM (improved)", is_active=False):
    return ModelVersion.objects.create(
        name=name, kind=kind, test_accuracy=0.5, test_macro_f1=0.5, fresh_accuracy=0.5,
        fresh_macro_f1=0.5, artifact_sha256="0" * 64, is_active=is_active,
    )


def make_prediction(user, version, **extra):
    values = dict(
        user=user, text="বাংলা সংবাদ", word_count=2, category="Sports", confidence=0.9,
        probabilities={"Sports": 0.9}, model_version=version,
    )
    values.update(extra)
    return Prediction.objects.create(**values)


class CategoriesTests(SimpleTestCase):
    def test_categories_match_model_config(self):
        path = Path(__file__).resolve().parent.parent / "ml_artifacts" / "model" / "model_config.json"
        names = json.loads(path.read_text(encoding="utf-8"))["label_names"]
        self.assertEqual(CATEGORIES, [names[str(i)] for i in range(len(names))])


class ModelVersionTests(TestCase):
    def test_str_is_name(self):
        self.assertEqual(str(make_version()), "Bidirectional LSTM (improved)")

    def test_only_one_active_per_kind(self):
        make_version("lstm", is_active=True)
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_version("lstm", name="another lstm", is_active=True)

    def test_active_lstm_and_active_lr_can_coexist(self):
        make_version("lstm", is_active=True)
        make_version("lr", name="TF-IDF + Logistic Regression (baseline)", is_active=True)
        self.assertEqual(ModelVersion.objects.filter(is_active=True).count(), 2)

    def test_many_inactive_of_same_kind_allowed(self):
        make_version("lstm")
        make_version("lstm", name="older lstm")
        self.assertEqual(ModelVersion.objects.count(), 2)


class PredictionTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("rahim", password="pw-12345-xyz")
        self.other = get_user_model().objects.create_user("karim", password="pw-12345-xyz")
        self.version = make_version()

    def test_str(self):
        self.assertEqual(str(make_prediction(self.user, self.version)), "Sports (0.90) for rahim")

    def test_confidence_must_be_between_0_and_1(self):
        for bad in (-0.1, 1.5):
            with self.assertRaises(IntegrityError), transaction.atomic():
                make_prediction(self.user, self.version, confidence=bad)
        make_prediction(self.user, self.version, confidence=0)
        make_prediction(self.user, self.version, confidence=1)

    def test_for_user_hides_other_users_predictions(self):
        mine = make_prediction(self.user, self.version)
        make_prediction(self.other, self.version)
        self.assertEqual(list(Prediction.objects.for_user(self.user)), [mine])

    def test_warnings_default_to_empty_list(self):
        self.assertEqual(make_prediction(self.user, self.version).warnings, [])

    def test_model_version_is_protected(self):
        make_prediction(self.user, self.version)
        with self.assertRaises(ProtectedError):
            self.version.delete()

    def test_deleting_user_deletes_predictions(self):
        make_prediction(self.user, self.version)
        self.user.delete()
        self.assertEqual(Prediction.objects.count(), 0)


class BatchTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("rahim", password="pw-12345-xyz")
        self.job = BatchJob.objects.create(user=self.user, filename="news.csv")

    def test_job_defaults_and_str(self):
        self.assertEqual(self.job.status, "pending")
        self.assertEqual((self.job.total_rows, self.job.done_rows, self.job.error_rows), (0, 0, 0))
        self.assertEqual(str(self.job), "news.csv (pending)")

    def test_filename_must_be_a_basename(self):
        validate_basename("news.csv")
        for bad in ("../news.csv", "folder/news.csv", "C:\\temp\\news.csv"):
            with self.assertRaises(ValidationError):
                validate_basename(bad)

    def test_result_str(self):
        ok = BatchResult.objects.create(job=self.job, row_number=1, text_preview="x", category="Crime", confidence=0.8)
        bad = BatchResult.objects.create(job=self.job, row_number=2, text_preview="y", error="No Bangla words")
        self.assertEqual(str(ok), f"{self.job.pk} row 1: Crime")
        self.assertEqual(str(bad), f"{self.job.pk} row 2: error")

    def test_row_number_is_unique_per_job(self):
        BatchResult.objects.create(job=self.job, row_number=1, text_preview="x", category="Crime", confidence=0.8)
        with self.assertRaises(IntegrityError), transaction.atomic():
            BatchResult.objects.create(job=self.job, row_number=1, text_preview="z", category="Sports", confidence=0.7)

    def test_same_row_number_in_different_jobs_is_fine(self):
        other = BatchJob.objects.create(user=self.user, filename="b.csv")
        BatchResult.objects.create(job=self.job, row_number=1, text_preview="x", category="Crime", confidence=0.8)
        BatchResult.objects.create(job=other, row_number=1, text_preview="x", category="Crime", confidence=0.8)
