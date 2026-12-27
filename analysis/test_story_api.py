"""Step 12: the Data Story API. Expected values are read from the files here, never typed in."""
import csv
import json
import shutil
import tempfile
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings

from analysis import story
from newslens_site.testing import PLAIN_STATIC
from predictor.constants import CATEGORIES

ARTIFACTS = Path(settings.BASE_DIR) / "ml_artifacts"
SPLITS = ["train", "validation", "test"]


def read_csv(relative):
    with open(ARTIFACTS / relative, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_json(relative):
    return json.loads((ARTIFACTS / relative).read_text(encoding="utf-8"))


@override_settings(STORAGES=PLAIN_STATIC)  # the 404 page uses {% static %}; without collectstatic there is no manifest
class ApiTestCase(SimpleTestCase):
    """No database: the Data Story reads files only."""

    def setUp(self):
        story.clear_cache()
        self.addCleanup(story.clear_cache)

    def get(self, chart, **params):
        return self.client.get(f"/api/story/{chart}/", params, secure=True)

    def assertError(self, response, status, code):
        self.assertEqual(response.status_code, status)
        body = response.json()
        self.assertEqual(set(body), {"error"})
        self.assertEqual(body["error"]["code"], code)
        self.assertTrue(body["error"]["message"])


class SplitAndCategoryCountTests(ApiTestCase):
    def test_split_counts_match_the_file_in_split_order(self):
        rows = {r["split"]: r for r in read_csv("data_story/split_counts.csv")}
        data = self.get("split-counts").json()
        self.assertEqual([s["split"] for s in data["splits"]], SPLITS)
        for item in data["splits"]:
            self.assertEqual(item["original_rows"], int(rows[item["split"]]["original_rows"]))
            self.assertEqual(item["cleaned_rows"], int(rows[item["split"]]["cleaned_rows"]))

    def test_category_counts_have_counts_and_rounded_percent_per_split(self):
        rows = read_csv("data_story/category_counts.csv")
        data = self.get("category-counts").json()
        self.assertEqual(data["categories"], CATEGORIES)
        self.assertEqual([r["split"] for r in data["rows"]], SPLITS)
        for row in data["rows"]:
            expected = [next(int(r["count"]) for r in rows if r["split"] == row["split"] and r["category"] == c)
                        for c in CATEGORIES]
            self.assertEqual(row["counts"], expected)
            self.assertEqual(row["total"], sum(expected))
            self.assertEqual(row["percent"], [round(n / sum(expected) * 100, 1) for n in expected])


class ArticleLengthTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.rows = read_csv("data_story/article_lengths.csv")
        self.max_len = read_json("model/model_config.json")["max_len"]

    def expected(self, bin_size, max_words, category=None, split=None):
        words = [int(r["word_count"]) for r in self.rows
                 if (category is None or r["category"] == category) and (split is None or r["split"] == split)]
        bins = [sum(1 for w in words if start <= w < start + bin_size) for start in range(0, max_words, bin_size)]
        over_len = sum(1 for w in words if w > self.max_len)
        return words, bins, over_len

    def test_defaults_are_bin_50_max_1500_all_articles(self):
        data = self.get("article-length-bins").json()
        words, bins, over_len = self.expected(50, 1500)
        self.assertEqual((data["bin"], data["max"], data["category"], data["split"]), (50, 1500, None, None))
        self.assertEqual([b["count"] for b in data["bins"]], bins)
        self.assertEqual(data["bins"][0], {"start": 0, "end": 49, "count": bins[0]})
        self.assertEqual(data["total"], len(words))
        self.assertEqual(data["over_max"], sum(1 for w in words if w >= 1500))
        self.assertEqual(sum(bins) + data["over_max"], data["total"])
        self.assertEqual(data["max_len"], self.max_len)
        self.assertEqual(data["over_max_len"], over_len)
        self.assertEqual(data["over_max_len_percent"], round(over_len / len(words) * 100, 1))

    def test_category_and_split_filter_together(self):
        data = self.get("article-length-bins", bin=100, max=3000, category="Sports", split="test").json()
        words, bins, over_len = self.expected(100, 3000, "Sports", "test")
        self.assertEqual((data["category"], data["split"]), ("Sports", "test"))
        self.assertEqual([b["count"] for b in data["bins"]], bins)
        self.assertEqual(len(data["bins"]), 30)
        self.assertEqual(data["total"], len(words))
        self.assertEqual(data["over_max_len"], over_len)

    def test_empty_filters_mean_all(self):
        self.assertEqual(self.get("article-length-bins", category="", split="").json()["total"], len(self.rows))

    def test_invalid_values_give_400(self):
        cases = [
            {"bin": "7"}, {"bin": "abc"}, {"bin": "50.0"},
            {"max": "499"}, {"max": "3001"}, {"max": "1234", "bin": "100"}, {"max": "-500"},
            {"category": "Politics"}, {"category": "sports"}, {"split": "dev"},
        ]
        for params in cases:
            with self.subTest(params=params):
                self.assertError(self.get("article-length-bins", **params), 400, "invalid_query")


class TopWordTests(ApiTestCase):
    def file_words(self, category):
        rows = [r for r in read_csv("data_story/top_words_by_category.csv") if r["category"] == category]
        return sorted(((r["word"], int(r["count"])) for r in rows), key=lambda item: -item[1])

    def test_default_limit_is_15_and_largest_first(self):
        data = self.get("top-words", category="Crime").json()
        self.assertEqual((data["category"], data["limit"]), ("Crime", 15))
        self.assertEqual([(w["word"], w["count"]) for w in data["words"]], self.file_words("Crime")[:15])

    def test_limit_30_returns_all_saved_words(self):
        data = self.get("top-words", category="Lifestyle", limit=30).json()
        self.assertEqual(len(data["words"]), len(self.file_words("Lifestyle")))

    def test_invalid_values_give_400(self):
        for params in [{}, {"category": ""}, {"category": "Politics"}, {"category": "Crime", "limit": "0"},
                       {"category": "Crime", "limit": "31"}, {"category": "Crime", "limit": "ten"}]:
            with self.subTest(params=params):
                self.assertError(self.get("top-words", **params), 400, "invalid_query")


class ModelResultTests(ApiTestCase):
    def test_confusion_matrix_counts_and_row_percent(self):
        with open(ARTIFACTS / "metrics/confusion_matrix.csv", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        data = self.get("confusion-matrix").json()
        self.assertEqual(data["categories"], CATEGORIES)
        self.assertEqual(data["counts"], [[int(n) for n in row[1:]] for row in rows[1:]])
        for counts, percents in zip(data["counts"], data["row_percent"]):
            self.assertEqual(percents, [round(n / sum(counts) * 100, 1) for n in counts])

    def test_category_scores_come_from_the_classification_report(self):
        report = read_json("metrics/classification_report.json")
        data = self.get("category-scores").json()
        self.assertEqual([c["category"] for c in data["categories"]], CATEGORIES)
        for item in data["categories"]:
            source = report[item["category"]]
            self.assertEqual(item["precision"], round(source["precision"], 3))
            self.assertEqual(item["recall"], round(source["recall"], 3))
            self.assertEqual(item["f1"], round(source["f1-score"], 3))
            self.assertEqual(item["support"], int(source["support"]))

    def test_model_comparison_puts_lstm_first_with_fresh_article_count(self):
        rows = read_csv("metrics/model_comparison.csv")
        data = self.get("model-comparison").json()
        self.assertEqual([m["kind"] for m in data["models"]], ["lstm", "lr"])
        lstm = next(r for r in rows if "LSTM" in r["model"])
        self.assertEqual(data["models"][0]["name"], lstm["model"])
        self.assertEqual(data["models"][0]["test_accuracy_percent"], round(float(lstm["test_accuracy"]) * 100, 1))
        self.assertEqual(data["models"][0]["fresh_accuracy_percent"], round(float(lstm["fresh_accuracy"]) * 100, 1))
        self.assertEqual(data["fresh_articles"], read_json("metrics/fresh_metrics.json")["n_articles"])


class ApiRulesTests(ApiTestCase):
    def test_only_get_is_allowed(self):
        response = self.client.post("/api/story/split-counts/", secure=True)
        self.assertError(response, 405, "method_not_allowed")

    def test_unknown_chart_is_404(self):
        self.assertEqual(self.get("error-examples").status_code, 404)


class BrokenFileTests(ApiTestCase):
    """A copy of the needed files in a temp folder; one file is then removed or broken."""

    NEEDED = [
        "data_story/split_counts.csv", "data_story/category_counts.csv", "data_story/article_lengths.csv",
        "data_story/top_words_by_category.csv", "metrics/confusion_matrix.csv",
        "metrics/classification_report.json", "metrics/model_comparison.csv", "metrics/fresh_metrics.json",
        "model/model_config.json",
    ]

    def setUp(self):
        super().setUp()
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for relative in self.NEEDED:
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ARTIFACTS / relative, self.root / relative)
        patcher = mock.patch.object(story, "artifacts_dir", return_value=self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def assertUnavailable(self, chart, filename, **params):
        with self.assertLogs("analysis", "ERROR") as logs:
            response = self.get(chart, **params)
        self.assertError(response, 503, "data_unavailable")
        self.assertNotIn(filename, json.dumps(response.json()))  # the user does not see file names
        self.assertIn(filename, "\n".join(logs.output))          # the log does

    def test_copied_files_work(self):
        self.assertEqual(self.get("split-counts").status_code, 200)

    def test_missing_file(self):
        (self.root / "data_story/split_counts.csv").unlink()
        self.assertUnavailable("split-counts", "split_counts.csv")

    def test_wrong_column_name(self):
        path = self.root / "data_story/category_counts.csv"
        path.write_text(path.read_text(encoding="utf-8-sig").replace("count", "total", 1), encoding="utf-8")
        self.assertUnavailable("category-counts", "category_counts.csv")

    def test_unknown_category_name(self):
        path = self.root / "data_story/top_words_by_category.csv"
        path.write_text(path.read_text(encoding="utf-8-sig").replace("Sports", "Sport"), encoding="utf-8-sig")
        self.assertUnavailable("top-words", "top_words_by_category.csv", category="Crime")

    def test_confusion_matrix_labels_out_of_order(self):
        path = self.root / "metrics/confusion_matrix.csv"
        text = path.read_text(encoding="utf-8-sig")
        path.write_text(text.replace("Business,Technology", "Technology,Business", 1), encoding="utf-8-sig")
        self.assertUnavailable("confusion-matrix", "confusion_matrix.csv")

    def test_not_a_number(self):
        path = self.root / "data_story/article_lengths.csv"
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        lines[1] = "train,Business,many,10"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.assertUnavailable("article-length-bins", "article_lengths.csv")

    def test_broken_json(self):
        (self.root / "metrics/classification_report.json").write_text("{not json", encoding="utf-8")
        self.assertUnavailable("category-scores", "classification_report.json")

    def test_model_comparison_without_an_lstm_row(self):
        path = self.root / "metrics/model_comparison.csv"
        path.write_text(path.read_text(encoding="utf-8-sig").replace("LSTM", "RNN"), encoding="utf-8")
        self.assertUnavailable("model-comparison", "model_comparison.csv")
