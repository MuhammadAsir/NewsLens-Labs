import csv
import json
import shutil
import tempfile
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import ModelVersion, Prediction

REAL = settings.BASE_DIR / "ml_artifacts"
FILES = ["test_metrics.json", "fresh_metrics.json", "lr_metrics.json", "model_comparison.csv"]


def seed(*args, root=None):
    out = StringIO()
    options = ["--artifacts-dir", str(root)] if root else []
    call_command("seed_model_version", *options, *args, stdout=out)
    return out.getvalue()


def snapshot():
    return list(ModelVersion.objects.order_by("pk").values())


class RealFilesTests(TestCase):
    def test_creates_two_active_versions_from_the_real_files(self):
        seed()
        lstm = ModelVersion.objects.get(kind="lstm", is_active=True)
        lr = ModelVersion.objects.get(kind="lr", is_active=True)
        test = json.loads((REAL / "metrics" / "test_metrics.json").read_text(encoding="utf-8"))
        fresh = json.loads((REAL / "metrics" / "fresh_metrics.json").read_text(encoding="utf-8"))
        lr_json = json.loads((REAL / "metrics" / "lr_metrics.json").read_text(encoding="utf-8"))
        with open(REAL / "metrics" / "model_comparison.csv", encoding="utf-8-sig", newline="") as f:
            names = [row["model"] for row in csv.DictReader(f)]
        self.assertIn(lstm.name, names)
        self.assertIn(lr.name, names)
        self.assertEqual(lstm.test_accuracy, test["test_accuracy"])
        self.assertEqual(lstm.fresh_macro_f1, fresh["fresh_macro_f1"])
        self.assertEqual(lr.fresh_accuracy, lr_json["fresh_accuracy"])
        self.assertEqual(len(lstm.artifact_sha256), 64)
        self.assertNotEqual(lstm.artifact_sha256, lr.artifact_sha256)

    def test_second_run_changes_nothing(self):
        seed()
        before = snapshot()
        output = seed()
        self.assertEqual(snapshot(), before)
        self.assertIn("already up to date", output)

    def test_dry_run_writes_nothing(self):
        output = seed("--dry-run")
        self.assertEqual(ModelVersion.objects.count(), 0)
        self.assertIn("would", output)


class TempFilesTestCase(TestCase):
    """A copy of the metrics files with tiny stand-in model files, so we can break things safely."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "metrics").mkdir()
        (self.root / "model").mkdir()
        for name in FILES:
            shutil.copy(REAL / "metrics" / name, self.root / "metrics" / name)
        shutil.copy(REAL / "model" / "model_config.json", self.root / "model" / "model_config.json")
        (self.root / "model" / "bangla_news_lstm_state_dict.pt").write_bytes(b"lstm weights v1")
        (self.root / "model" / "lr_pipeline.joblib").write_bytes(b"lr pipeline v1")

    def seed(self, *args):
        return seed(*args, root=self.root)

    def edit_json(self, relative, change):
        path = self.root / relative
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def edit_csv(self, change):
        path = self.root / "metrics" / "model_comparison.csv"
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames, rows = reader.fieldnames, list(reader)
        rows = change(rows) or rows
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

    def set_lstm_csv_accuracy(self, value):
        def change(rows):
            for row in rows:
                if "LSTM" in row["model"]:
                    row["test_accuracy"] = value
        self.edit_csv(change)

    def assert_fails_and_writes_nothing(self, message_part):
        with self.assertRaises(CommandError) as caught:
            self.seed()
        self.assertIn(message_part, str(caught.exception))
        self.assertEqual(ModelVersion.objects.count(), 0)


class ValidationTests(TempFilesTestCase):
    def test_untouched_copy_works(self):
        self.seed()
        self.assertEqual(ModelVersion.objects.filter(is_active=True).count(), 2)

    def test_missing_key(self):
        self.edit_json("metrics/test_metrics.json", lambda d: d.pop("test_macro_f1"))
        self.assert_fails_and_writes_nothing("missing key 'test_macro_f1'")

    def test_value_outside_0_to_1(self):
        self.edit_json("metrics/fresh_metrics.json", lambda d: d.update(fresh_accuracy=82.86))
        self.assert_fails_and_writes_nothing("between 0 and 1")

    def test_value_is_not_a_number(self):
        self.edit_json("metrics/lr_metrics.json", lambda d: d.update(test_accuracy="0.93"))
        self.assert_fails_and_writes_nothing("between 0 and 1")

    def test_missing_n_articles(self):
        self.edit_json("metrics/fresh_metrics.json", lambda d: d.pop("n_articles"))
        self.assert_fails_and_writes_nothing("n_articles")

    def test_csv_with_three_rows(self):
        self.edit_csv(lambda rows: rows + [rows[0]])
        self.assert_fails_and_writes_nothing("exactly 2 rows")

    def test_csv_number_differs_from_json(self):
        self.set_lstm_csv_accuracy("0.5000")
        self.assert_fails_and_writes_nothing("does not match")

    def test_csv_without_an_lstm_row(self):
        def change(rows):
            for row in rows:
                row["model"] = row["model"].replace("LSTM", "network")
        self.edit_csv(change)
        self.assert_fails_and_writes_nothing("one 'LSTM' row")

    def test_label_names_in_wrong_order(self):
        def swap(d):
            d["label_names"]["0"], d["label_names"]["1"] = d["label_names"]["1"], d["label_names"]["0"]
        self.edit_json("model/model_config.json", swap)
        self.assert_fails_and_writes_nothing("CATEGORIES")

    def test_six_labels(self):
        self.edit_json("model/model_config.json", lambda d: d["label_names"].pop("6"))
        self.assert_fails_and_writes_nothing("exactly 7")

    def test_improved_false(self):
        self.edit_json("model/model_config.json", lambda d: d.update(improved=False))
        self.assert_fails_and_writes_nothing("improved")

    def test_missing_model_file(self):
        (self.root / "model" / "lr_pipeline.joblib").unlink()
        self.assert_fails_and_writes_nothing("Missing model file")

    def test_broken_json(self):
        (self.root / "metrics" / "test_metrics.json").write_text("{not json", encoding="utf-8")
        self.assert_fails_and_writes_nothing("not valid JSON")


class HashTests(TempFilesTestCase):
    def test_new_model_file_replaces_the_active_version_and_keeps_old_predictions(self):
        self.seed()
        old = ModelVersion.objects.get(kind="lstm", is_active=True)
        user = get_user_model().objects.create_user("rahim", password="pw-12345-xyz")
        prediction = Prediction.objects.create(
            user=user, text="x", word_count=1, category="Sports", confidence=0.9,
            probabilities={}, model_version=old)

        (self.root / "model" / "bangla_news_lstm_state_dict.pt").write_bytes(b"lstm weights v2")
        self.seed()

        old.refresh_from_db()
        new = ModelVersion.objects.get(kind="lstm", is_active=True)
        self.assertFalse(old.is_active)
        self.assertNotEqual(new.pk, old.pk)
        self.assertNotEqual(new.artifact_sha256, old.artifact_sha256)
        prediction.refresh_from_db()
        self.assertEqual(prediction.model_version_id, old.pk)
        self.assertTrue(ModelVersion.objects.get(kind="lr").is_active)  # LR file did not change

    def test_same_file_but_different_numbers_is_refused(self):
        self.seed()
        before = snapshot()
        self.edit_json("metrics/test_metrics.json", lambda d: d.update(test_accuracy=0.5))
        self.set_lstm_csv_accuracy("0.5000")
        with self.assertRaises(CommandError):
            self.seed()
        self.assertEqual(snapshot(), before)
