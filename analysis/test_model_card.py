"""Step 14: the /model-card/ page, the /predict/fresh/ page and their safety rules.

Expected numbers are read from the same files in the test (never typed in), so the tests follow the files.
"""
import csv
import io
import json
import re
import shutil
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings

from analysis import model_card, story
from newslens_site.testing import PLAIN_STATIC
from predictor.constants import CATEGORIES

User = get_user_model()
PASSWORD = "pw-12345-xyz-Nadia"
ARTIFACTS = settings.BASE_DIR / "ml_artifacts"
FRESH_HEADER = "true_label,source_url,publication_date,predicted_label,confidence,correct\n"
SECTIONS = ["Scores", "LSTM and Logistic Regression", "Model card: Bangla NewsLens LSTM",
            "Limits and failures", "Bias", "Misuse", "Privacy"]


def fresh_rows():
    with open(ARTIFACTS / "fresh" / "fresh_predictions.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def read_json(relative):
    return json.loads((ARTIFACTS / relative).read_text(encoding="utf-8"))


def percent(value):
    return f"{round(float(value) * 100, 1)}%"


class CacheMixin:
    def setUp(self):
        super().setUp()
        story.clear_cache()
        self.addCleanup(story.clear_cache)

    def fake_artifacts(self, fresh_csv=None):
        """metrics/ and fresh_predictions.csv copied to a temp folder (no article text), optionally with a new fresh CSV."""
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        shutil.copytree(ARTIFACTS / "metrics", folder / "metrics", ignore=shutil.ignore_patterns("error_examples.csv"))
        (folder / "fresh").mkdir()
        (folder / "fresh" / "fresh_predictions.csv").write_text(
            fresh_csv if fresh_csv is not None else (ARTIFACTS / "fresh" / "fresh_predictions.csv").read_text(encoding="utf-8-sig"),
            encoding="utf-8")
        patcher = mock.patch.object(story, "artifacts_dir", return_value=folder)
        patcher.start()
        self.addCleanup(patcher.stop)
        story.clear_cache()
        return folder


@override_settings(STORAGES=PLAIN_STATIC)
class ModelCardPageTests(CacheMixin, TestCase):
    def setUp(self):
        super().setUp()
        call_command("seed_model_version", stdout=StringIO())  # ModelVersion from the real metrics files

    def page(self):
        return self.client.get("/model-card/", secure=True)

    def html(self):
        return self.page().content.decode()

    def section(self, html, section_id):
        match = re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S)
        self.assertIsNotNone(match, section_id)
        return match.group(0)

    def test_guest_gets_the_page_with_the_parts_in_order(self):
        response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "analysis/model_card.html")
        html = response.content.decode()
        positions = [html.index(f">{title}</h2>") for title in SECTIONS]
        self.assertEqual(positions, sorted(positions))
        self.assertRegex(html, r'data-tip="Model Card"\s+aria-current="page"')

    def test_scores_match_the_metrics_files(self):
        html = self.section(self.html(), "scores")
        test = read_json("metrics/test_metrics.json")["test_accuracy"]
        fresh = read_json("metrics/fresh_metrics.json")
        self.assertIn(f'data-score="test">{percent(test)}</dd>', html)
        self.assertIn(f'data-score="fresh">{percent(fresh["fresh_accuracy"])}</dd>', html)
        self.assertIn(f"n = {fresh['n_articles']} fresh articles", html)

    def test_comparison_matches_the_csv_and_says_which_is_higher(self):
        html = self.section(self.html(), "model-comparison")
        with open(ARTIFACTS / "metrics" / "model_comparison.csv", encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            self.assertIn(f"<th scope=\"row\">{row['model']}</th>", html)
            self.assertIn(percent(row["test_accuracy"]), html)
            self.assertIn(percent(row["fresh_accuracy"]), html)
        best_test = max(rows, key=lambda r: float(r["test_accuracy"]))["model"]
        best_fresh = max(rows, key=lambda r: float(r["fresh_accuracy"]))["model"]
        if best_test == best_fresh:  # one model ahead on both: one sentence
            self.assertIn(f"Higher on both: {best_test}.", html)
        else:
            self.assertIn(f"Higher on the test split: {best_test}.", html)
            self.assertIn(f"Higher on fresh articles: {best_fresh}.", html)
        self.assertIn('data-chart="model-comparison"', html)
        self.assertIn("<details class=\"mt-4\" open>", html)  # the numbers are not hidden here
        n = read_json("metrics/fresh_metrics.json")["n_articles"]
        self.assertIn(f"accuracy on fresh articles (n = {n})", html)
        self.assertNotIn(f"{n} fresh articles (n = {n})", html)  # the number only once

    def test_higher_sentence_names_each_split_when_the_leaders_differ(self):
        comparison = {"models": [{"name": "A", "test_accuracy_percent": 90.0, "fresh_accuracy_percent": 80.0},
                                 {"name": "B", "test_accuracy_percent": 85.0, "fresh_accuracy_percent": 80.0}]}
        self.assertEqual(model_card.higher_scores(comparison), {"test_accuracy_percent": "A", "fresh_accuracy_percent": None})

    def test_plotly_and_story_js_are_loaded(self):
        html = self.html()
        self.assertIn("plotly.js-dist-min@4.3.1/plotly.min.js", html)
        self.assertIn('integrity="sha384-', html)
        self.assertIn("js/story.js", html)

    def test_model_card_text_is_shown_as_it_is(self):
        html = self.section(self.html(), "model-card-text")
        self.assertIn('<h2 id="card-model-card-bangla-newslens-lstm">Model card: Bangla NewsLens LSTM</h2>', html)
        self.assertIn("<table>", html)  # the Results table
        source = (settings.BASE_DIR / "MODEL_CARD.md").read_text(encoding="utf-8")
        for heading in re.findall(r"^##\s+(.+)$", source, re.M):
            self.assertIn(f">{heading.strip()}</h3>", html)

    def test_wrong_fresh_answers_match_the_file_most_confident_first(self):
        html = self.section(self.html(), "limits")
        rows = fresh_rows()
        wrong = sorted((r for r in rows if r["correct"] == "False"), key=lambda r: -float(r["confidence"]))
        self.assertIn(f"{len(wrong)} of {len(rows)} fresh articles were classified wrongly.", html)
        self.assertEqual(html.count("data-wrong-row"), len(wrong))
        positions = [html.index(f'href="{r["source_url"]}"') for r in wrong]
        self.assertEqual(positions, sorted(positions))
        for r in wrong:
            self.assertIn(percent(r["confidence"]), html)
        self.assertEqual(html.count('rel="noopener noreferrer nofollow"'), len(wrong))
        self.assertEqual(html.count('target="_blank"'), len(wrong))

    def test_technology_lifestyle_sentence_comes_from_the_confusion_matrix(self):
        with open(ARTIFACTS / "metrics" / "confusion_matrix.csv", encoding="utf-8-sig", newline="") as f:
            matrix = {row[""]: row for row in csv.DictReader(f)}  # rows = true category
        html = self.section(self.html(), "limits")
        self.assertIn(f"Lifestyle → Technology {matrix['Lifestyle']['Technology']}, "
                      f"the other way {matrix['Technology']['Lifestyle']}.", html)
        self.assertIn('href="/story/#confusion-matrix"', html)

    def test_bias_and_misuse_placeholders_while_the_card_has_no_such_section(self):
        source = (settings.BASE_DIR / "MODEL_CARD.md").read_text(encoding="utf-8").lower()
        html = self.html()
        for word, section_id in (("bias", "bias"), ("misuse", "misuse")):
            headings = [line for line in source.splitlines() if line.startswith("#") and word in line]
            if headings:
                self.assertNotIn(f'<section id="{section_id}"', html)
            else:
                self.assertIn("To be written by the team", self.section(html, section_id))

    def test_privacy_note(self):
        html = self.section(self.html(), "privacy")
        self.assertIn('Predictions save your text; you can delete them from <a class="link" href="/predict/history/">History</a>.', html)

    def test_files_with_news_text_are_never_opened(self):
        opened = []
        real_open = io.open

        def recording_open(file, *args, **kwargs):
            opened.append(str(file))
            return real_open(file, *args, **kwargs)

        with mock.patch("builtins.open", recording_open), mock.patch("io.open", recording_open):
            self.page()
            self.client.force_login(User.objects.create_superuser("boss", password=PASSWORD))
            self.client.get("/predict/fresh/", secure=True)
        self.assertTrue(any("fresh_predictions.csv" in path for path in opened))  # the recording works
        for path in opened:
            self.assertNotIn("error_examples", path)
            self.assertNotIn("fresh_" + "samples", path)


@override_settings(STORAGES=PLAIN_STATIC)
class ModelCardFileTests(CacheMixin, TestCase):
    """MODEL_CARD.md itself, and what happens with a changed or missing file."""

    def page(self):
        return self.client.get("/model-card/", secure=True)

    def use_card(self, text):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        path = folder / "MODEL_CARD.md"
        if text is not None:
            path.write_text(text, encoding="utf-8")
        patcher = mock.patch.object(model_card, "model_card_path", return_value=path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_the_repository_model_card_has_no_raw_html(self):
        source = (settings.BASE_DIR / "MODEL_CARD.md").read_text(encoding="utf-8")
        for bad in ("<script", "<iframe", "onerror="):
            self.assertNotIn(bad, source.lower())
        self.assertIsNone(re.search(r"<[A-Za-z!/]", source), "MODEL_CARD.md has an HTML tag")

    def test_raw_html_in_the_card_is_shown_as_text(self):
        self.use_card("# Card\n\nBefore <script>alert(1)</script> after.\n\n<iframe src=\"x\"></iframe>\n\n"
                      "<img src=x onerror=\"alert(2)\">\n")
        html = self.page().content.decode()
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<iframe", html)
        self.assertNotIn("<img src=x", html)

    def test_bias_and_misuse_sections_in_the_card_remove_the_placeholders(self):
        self.use_card("# Card\n\n## Bias\n\nTeam text.\n\n## Misuse\n\nTeam text.\n")
        html = self.page().content.decode()
        self.assertNotIn('<section id="bias"', html)
        self.assertNotIn('<section id="misuse"', html)
        self.assertNotIn("To be written by the team", html)
        self.assertIn('<h3 id="card-bias">Bias</h3>', html)
        ids = re.findall(r'\sid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)), "every id on the page is unique")

    def test_missing_card_shows_a_notice_and_the_rest_of_the_page(self):
        self.use_card(None)
        with self.assertLogs("analysis", "ERROR") as logs:
            response = self.page()
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("The model card text is not available right now.", html)
        self.assertIn(">Limits and failures</h2>", html)
        self.assertNotIn("MODEL_CARD.md", html)
        self.assertIn("MODEL_CARD.md", "\n".join(logs.output))

    def test_no_active_model_version_shows_a_notice(self):
        self.assertContains(self.page(), "The model scores are not available right now.")

    def test_missing_fresh_file_shows_a_notice(self):
        with mock.patch.object(model_card, "FRESH_FILE", "fresh/does-not-exist.csv"), self.assertLogs("analysis", "ERROR"):
            response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The fresh predictions are not available right now.")
        self.assertNotContains(response, "data-wrong-row")

    def test_missing_comparison_hides_the_chart_and_plotly(self):
        folder = self.fake_artifacts()
        (folder / "metrics" / "model_comparison.csv").unlink()
        with self.assertLogs("analysis", "ERROR"):
            html = self.page().content.decode()
        self.assertIn("The model comparison is not available right now.", html)
        self.assertNotIn('data-chart="model-comparison"', html)
        self.assertNotIn("plotly.min.js", html)

    def test_broken_confusion_matrix_shows_a_notice(self):
        folder = self.fake_artifacts()
        (folder / "metrics" / "confusion_matrix.csv").write_text("a,b\n1,2\n", encoding="utf-8")
        with self.assertLogs("analysis", "ERROR"):
            self.assertContains(self.page(), "The confusion matrix is not available right now.")


@override_settings(STORAGES=PLAIN_STATIC)
class FreshLinkTests(CacheMixin, TestCase):
    """source_url becomes a link only for http(s)."""

    BAD = ["javascript:alert(1)", "JavaScript:alert(2)", " javascript:alert(3)", "java\tscript:alert(4)",
           "data:text/html,<b>x</b>", "vbscript:x", "//evil.example/x", "https:no-host"]

    def csv_with(self, urls):
        rows = "".join(f'Sports,"{u}",2026-12-01,Business,0.9,False\n' for u in urls)
        return FRESH_HEADER + rows + "Sports,https://example.com/ok,2026-12-01,Sports,0.8,True\n"

    def test_is_web_link(self):
        self.assertTrue(model_card.is_web_link("https://example.com/a"))
        self.assertTrue(model_card.is_web_link("http://example.com/a"))
        for url in self.BAD:
            self.assertFalse(model_card.is_web_link(url), url)

    def test_bad_urls_are_plain_text_on_both_pages(self):
        self.fake_artifacts(self.csv_with(self.BAD))
        analyst = User.objects.create_user("ana", password=PASSWORD)
        analyst.profile.role = "analyst"
        analyst.profile.save()
        self.client.force_login(analyst)
        for path in ("/model-card/", "/predict/fresh/"):
            html = self.client.get(path, secure=True).content.decode()
            self.assertNotRegex(html, r'href="\s*(?i:java\s*script|data|vbscript):', path)
            self.assertNotIn('href="//evil', html, path)
            self.assertIn("javascript:alert(1)", html, path)  # still shown, as text
            self.assertNotIn("<b>x</b>", html, path)  # escaped
        self.assertIn('href="https://example.com/ok"', html)  # the fresh page lists the correct row too


@override_settings(STORAGES=PLAIN_STATIC)
class FreshPageTests(CacheMixin, TestCase):
    def login(self, role=None, superuser=False):
        if superuser:
            user = User.objects.create_superuser("boss", password=PASSWORD)
        else:
            user = User.objects.create_user(role, password=PASSWORD)
            user.profile.role = role
            user.profile.save()
        self.client.force_login(user)

    def page(self):
        return self.client.get("/predict/fresh/", secure=True)

    def test_guest_is_sent_to_login(self):
        response = self.page()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/login/?next=/predict/fresh/")

    def test_normal_user_gets_403(self):
        self.login("user")
        self.assertEqual(self.page().status_code, 403)

    def test_analyst_and_superuser_get_the_page(self):
        self.login("analyst")
        response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "analysis/fresh.html")
        self.assertRegex(response.content.decode(), r'data-tip="Fresh-data"\s+aria-current="page"')
        self.client.logout()
        self.login(superuser=True)
        self.assertEqual(self.page().status_code, 200)

    def test_all_rows_and_the_summary_match_the_files(self):
        self.login("analyst")
        html = self.page().content.decode()
        rows = fresh_rows()
        wrong = [r for r in rows if r["correct"] == "False"]
        self.assertEqual(html.count("data-fresh-row"), len(rows))
        self.assertEqual(html.count("data-wrong-row"), len(wrong))
        self.assertEqual(len(rows), read_json("metrics/fresh_metrics.json")["n_articles"])
        accuracy = read_json("metrics/fresh_metrics.json")["fresh_accuracy"]
        self.assertIn(f"data-accuracy>{percent(accuracy)}</dd>", html)
        self.assertIn(f"data-wrong-count>{len(wrong)}</dd>", html)
        self.assertIn(f"of {len(rows)} articles", html)
        self.assertEqual(html.count('class="badge badge-error">No'), len(wrong))
        self.assertNotIn("badge-success", html)  # correct rows are plain text, only the mistakes stand out
        self.assertEqual(html.count('<td class="url-cell">'), len(rows) + len(wrong))
        for r in rows:
            self.assertIn(r["source_url"], html)
            self.assertIn(r["publication_date"], html)
        for title in ("True label", "Predicted", "Confidence", "Correct", "Source", "Date"):
            self.assertIn(f">{title}</th>", html)

    def test_wrong_columns_give_a_gentle_503(self):
        self.fake_artifacts("true_label,text,predicted_label\nSports,x,Sports\n")
        self.login("analyst")
        with self.assertLogs("analysis", "ERROR") as logs:
            response = self.page()
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "The fresh-data file is not available right now.", status_code=503)
        self.assertNotIn("ml_artifacts", response.content.decode())
        self.assertIn("fresh_predictions.csv", "\n".join(logs.output))

    def test_bad_values_are_rejected(self):
        bad_rows = [
            "Cooking,https://a.example/1,2026-12-01,Sports,0.9,False",   # unknown category
            "Sports,https://a.example/1,2026-12-01,Sports,1.5,True",     # confidence over 1
            "Sports,https://a.example/1,2026-12-01,Sports,0.9,yes",      # correct not True/False
            "Sports,https://a.example/1,2026-12-01,Sports,0.9,False",    # correct does not match the labels
            "Sports,https://a.example/1,01/12/2026,Sports,0.9,True",     # date format
            "Sports,https://a.example/1,2026-02-30,Sports,0.9,True",     # date does not exist
        ]
        for row in bad_rows + [None]:
            with self.subTest(row=row):
                self.fake_artifacts(FRESH_HEADER + (row + "\n" if row else ""))  # None: header only, no rows
                with self.assertRaises(story.DataSourceError):
                    model_card.fresh_predictions()

    def test_missing_file_gives_a_gentle_503(self):
        self.login("analyst")
        with mock.patch.object(model_card, "FRESH_FILE", "fresh/does-not-exist.csv"), self.assertLogs("analysis", "ERROR"):
            response = self.page()
        self.assertEqual(response.status_code, 503)


class NoArticleTextFileTests(TestCase):
    """The file with the full fresh articles is copyrighted: no .py or .html file may name it."""

    NAME = "fresh_" + "samples"  # built here so this file does not contain the word itself
    SKIP = {".venv", "node_modules", "staticfiles", ".git", "__pycache__"}

    def test_no_code_or_template_names_the_file(self):
        found = []
        for path in settings.BASE_DIR.rglob("*"):
            if self.SKIP & set(path.relative_to(settings.BASE_DIR).parts):
                continue
            if path.suffix in (".py", ".html") and path.is_file():
                if self.NAME in path.read_text(encoding="utf-8", errors="replace"):
                    found.append(str(path.relative_to(settings.BASE_DIR)))
        self.assertEqual(found, [])
