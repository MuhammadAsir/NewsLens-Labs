"""Fill ModelVersion from the saved metrics files. Checks everything first, writes nothing if a check fails."""
import csv
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from predictor.constants import CATEGORIES
from predictor.models import ModelVersion

TOLERANCE = 1e-4  # the CSV is rounded to 4 decimals
CSV_COLUMNS = {"model", "test_accuracy", "test_macro_f1", "test_weighted_f1",
               "fresh_accuracy", "fresh_macro_f1", "trainable_parameters"}
METRIC_KEYS = {
    "test_metrics.json": ["test_accuracy", "test_macro_f1"],
    "fresh_metrics.json": ["fresh_accuracy", "fresh_macro_f1"],
    "lr_metrics.json": ["test_accuracy", "test_macro_f1", "fresh_accuracy", "fresh_macro_f1"],
}
SCORE_FIELDS = ["test_accuracy", "test_macro_f1", "fresh_accuracy", "fresh_macro_f1"]
ARTIFACT_FILES = {"lstm": "bangla_news_lstm_state_dict.pt", "lr": "lr_pipeline.joblib"}


def read_json(path):
    if not path.is_file():
        raise CommandError(f"Missing file: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CommandError(f"{path.name} is not valid JSON: {exc}")


def check_scores(name, data, keys):
    for key in keys:
        if key not in data:
            raise CommandError(f"{name}: missing key '{key}'")
        value = data[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise CommandError(f"{name}: '{key}' must be a number between 0 and 1, got {value!r}")


def sha256_of(path):
    if not path.is_file():
        raise CommandError(f"Missing model file: {path}")
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Command(BaseCommand):
    help = "Create the active LSTM and LR ModelVersion records from ml_artifacts (checks first)."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Check and report, write nothing.")
        parser.add_argument("--artifacts-dir", default=str(settings.BASE_DIR / "ml_artifacts"),
                            help="Folder with metrics/ and model/ (default: ml_artifacts).")

    def handle(self, *args, **options):
        root = Path(options["artifacts_dir"])
        versions = self.load_and_check(root)  # raises CommandError before anything is written
        with transaction.atomic():
            for kind, wanted in versions.items():
                self.apply(kind, wanted, dry_run=options["dry_run"])
        if options["dry_run"]:
            self.stdout.write("Dry run: nothing was written.")

    # --- read and check ----------------------------------------------------------
    def load_and_check(self, root):
        metrics = {name: read_json(root / "metrics" / name) for name in METRIC_KEYS}
        for name, keys in METRIC_KEYS.items():
            check_scores(name, metrics[name], keys)
        n_articles = metrics["fresh_metrics.json"].get("n_articles")
        if isinstance(n_articles, bool) or not isinstance(n_articles, int) or n_articles < 1:
            raise CommandError("fresh_metrics.json: 'n_articles' must be a positive whole number")

        config = read_json(root / "model" / "model_config.json")
        names = config.get("label_names")
        if not isinstance(names, dict) or len(names) != 7:
            raise CommandError("model_config.json: label_names must have exactly 7 entries")
        if [names.get(str(i)) for i in range(7)] != CATEGORIES:
            raise CommandError("model_config.json: label_names differ from predictor/constants.py CATEGORIES")
        if config.get("improved") is not True:
            raise CommandError("model_config.json: 'improved' must be true")

        rows = self.read_comparison(root / "metrics" / "model_comparison.csv")
        lstm_rows = [r for r in rows if "lstm" in r["model"].lower()]
        lr_rows = [r for r in rows if "logistic" in r["model"].lower()]
        if len(lstm_rows) != 1 or len(lr_rows) != 1:
            raise CommandError("model_comparison.csv: need exactly one 'LSTM' row and one 'Logistic' row")

        lstm_scores = {**{k: metrics["test_metrics.json"][k] for k in ("test_accuracy", "test_macro_f1")},
                       **{k: metrics["fresh_metrics.json"][k] for k in ("fresh_accuracy", "fresh_macro_f1")}}
        lr_scores = {k: metrics["lr_metrics.json"][k] for k in SCORE_FIELDS}
        for label, row, scores in (("LSTM", lstm_rows[0], lstm_scores), ("LR", lr_rows[0], lr_scores)):
            for key in SCORE_FIELDS:
                if abs(float(row[key]) - scores[key]) > TOLERANCE:
                    raise CommandError(f"{label}: model_comparison.csv {key}={row[key]} does not match the JSON value {scores[key]}")

        return {
            "lstm": {"name": lstm_rows[0]["model"], **lstm_scores,
                     "artifact_sha256": sha256_of(root / "model" / ARTIFACT_FILES["lstm"])},
            "lr": {"name": lr_rows[0]["model"], **lr_scores,
                   "artifact_sha256": sha256_of(root / "model" / ARTIFACT_FILES["lr"])},
        }

    def read_comparison(self, path):
        if not path.is_file():
            raise CommandError(f"Missing file: {path}")
        with open(path, encoding="utf-8-sig", newline="") as handle:  # the file starts with a BOM
            reader = csv.DictReader(handle)
            missing = CSV_COLUMNS - set(reader.fieldnames or [])
            if missing:
                raise CommandError(f"model_comparison.csv: missing columns {sorted(missing)}")
            rows = list(reader)
        if len(rows) != 2:
            raise CommandError(f"model_comparison.csv: expected exactly 2 rows, found {len(rows)}")
        for row in rows:
            for key in CSV_COLUMNS - {"model", "trainable_parameters"}:
                try:
                    value = float(row[key])
                except (TypeError, ValueError):
                    raise CommandError(f"model_comparison.csv: '{key}' is not a number: {row[key]!r}")
                if not 0 <= value <= 1:
                    raise CommandError(f"model_comparison.csv: '{key}' must be between 0 and 1, got {value}")
        return rows

    # --- write ---------------------------------------------------------------------
    def apply(self, kind, wanted, dry_run):
        active = ModelVersion.objects.filter(kind=kind, is_active=True).first()
        if active and active.artifact_sha256 == wanted["artifact_sha256"]:
            differences = ["name"] if active.name != wanted["name"] else []
            differences += [f for f in SCORE_FIELDS if abs(getattr(active, f) - wanted[f]) > 1e-9]
            if differences:
                raise CommandError(f"{kind}: same model file but the saved {differences} differ from the metrics files. "
                                   "Nothing was changed; check the files.")
            self.stdout.write(f"{kind}: already up to date (hash {wanted['artifact_sha256'][:12]}...)")
            return

        action = "replace the active record with a new one" if active else "create the first active record"
        self.stdout.write(f"{kind}: {'would ' if dry_run else ''}{action}: {wanted['name']}")
        if dry_run:
            return
        if active:
            ModelVersion.objects.filter(pk=active.pk).update(is_active=False)  # old Predictions keep pointing to it
        ModelVersion.objects.create(kind=kind, is_active=True, **wanted)
