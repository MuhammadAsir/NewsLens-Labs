"""Step 13: the /story/ page, the team's Markdown text and the story_text_status command."""
import re
import shutil
import tempfile
from io import StringIO
from pathlib import Path
from unittest import mock

from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from analysis import story, team_text
from newslens_site.testing import PLAIN_STATIC
from predictor.constants import CATEGORIES

PLOTLY_SRC = "https://cdn.jsdelivr.net/npm/plotly.js-dist-min@4.3.1/plotly.min.js"
PLOTLY_SRI = "sha384-2dY9TdhIWbG8s33TJPPNN2Yo8Bn2ix8Ju4MmH3wjMYGsISIpKhitUz5QB1NO15i4"
# In page order (UI refresh U3): the mockup's two columns come one after the other in the HTML.
SECTIONS = ["Dataset Overview", "Class Distribution", "Category Balance", "Quick Info", "Article length", "Top words per category",
            "Confusion matrix", "Precision, recall and F1 per category", "LSTM and Logistic Regression"]


def grouped(number):
    return f"{number:,}"


@override_settings(STORAGES=PLAIN_STATIC)
class StoryPageTests(SimpleTestCase):
    def setUp(self):
        story.clear_cache()
        self.addCleanup(story.clear_cache)

    def page(self, **params):
        return self.client.get("/story/", params, secure=True)

    def section(self, html, section_id):
        match = re.search(rf'<section[^>]*id="{section_id}".*?</section>', html, re.S)
        self.assertIsNotNone(match, section_id)
        return match.group(0)

    def test_guest_gets_the_page_with_the_sections_in_order(self):
        response = self.page()
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "analysis/story.html")
        html = response.content.decode()
        positions = [html.index(f">{title}</h2>") for title in SECTIONS]
        self.assertEqual(positions, sorted(positions))
        self.assertIn('href="/story/" class="nav-link', html)
        self.assertRegex(html, r'data-tip="Data Story"\s+aria-current="page"')

    def test_seven_charts_with_role_img_and_a_label(self):  # six charts and the U3 donut
        html = self.page().content.decode()
        charts = re.findall(r'<div[^>]*class="story-chart[^"]*"[^>]*>', html)
        self.assertEqual(len(charts), 7)
        for chart in charts:
            self.assertIn('role="img"', chart)
            self.assertRegex(chart, r'aria-label="[^"]+"')
            self.assertRegex(chart, r'data-chart="[a-z-]+"')

    def test_plotly_comes_from_the_pinned_cdn_with_sri_on_this_page_only(self):
        html = self.page().content.decode()
        tag = re.search(rf'<script[^>]*src="{re.escape(PLOTLY_SRC)}"[^>]*>', html).group(0)
        self.assertIn(f'integrity="{PLOTLY_SRI}"', tag)
        self.assertIn('crossorigin="anonymous"', tag)
        self.assertIn("js/plotly_theme.js", html)
        self.assertIn("js/story.js", html)
        self.assertNotIn("plotly", self.client.get("/", secure=True).content.decode())

    def test_every_chart_has_a_numbers_table_and_a_load_failure_text(self):
        html = self.page().content.decode()
        self.assertEqual(html.count("<summary>Show the numbers</summary>"), 7)
        self.assertEqual(html.count("The chart could not load. The numbers are below."), 7)

    def test_dataset_size_table(self):
        html = self.section(self.page().content.decode(), "split-counts")
        for row in story.split_counts()["splits"]:
            self.assertIn(grouped(row["original_rows"]), html)
            self.assertIn(grouped(row["cleaned_rows"]), html)

    def test_page_head_and_stat_cards_are_added_up_from_the_file(self):
        html = self.page().content.decode()
        self.assertIn('<h1>Explore Your <span class="h1-accent">Dataset</span></h1>', html)
        self.assertIn("Understand the data, explore the distribution and see the model performance.", html)
        splits = story.split_counts()["splits"]
        original = sum(s["original_rows"] for s in splits)
        cleaned = sum(s["cleaned_rows"] for s in splits)
        change = round((cleaned - original) / original * 100, 1)
        self.assertIn(f'data-stat="splits">{len(splits)}</dd>', html)
        self.assertIn(f'data-stat="original">{grouped(original)}</dd>', html)
        self.assertIn(f'data-stat="cleaned">{grouped(cleaned)}</dd>', html)
        self.assertRegex(html, rf'(?s)data-stat="change">.*?{"-" if change < 0 else "+"}{abs(change)}%</dd>')
        self.assertNotIn("+0.0%", html)  # the mockup's made-up change under Original Samples

    def test_overview_table_has_each_splits_change(self):
        html = self.section(self.page().content.decode(), "split-counts")
        for row in story.split_counts()["splits"]:
            change = round((row["cleaned_rows"] - row["original_rows"]) / row["original_rows"] * 100, 1)
            self.assertIn(f'data-split="{row["split"]}"', html)
            self.assertIn(f"{abs(change)}%</td>", html)
        self.assertNotIn("Split View", html)  # the mockup's toggle does nothing, so it is not here

    def test_donut_shows_the_real_total_and_its_numbers(self):
        html = self.page().content.decode()
        counts = story.category_counts()
        total = sum(sum(row["counts"]) for row in counts["rows"])
        section = self.section(html, "category-balance")
        self.assertIn(f"data-balance-total>{grouped(total)}</td>", section)
        self.assertIn(f'"articles": {total}', section)  # the donut's middle (json_script)
        self.assertNotIn("per class", html)  # the mockup's "~25% per class (avg)" is false for 7 categories
        for i, name in enumerate(CATEGORIES):
            self.assertIn(f">{grouped(sum(row['counts'][i] for row in counts['rows']))}</td>", section)
        # "View Details" goes to a real place: the per-split chart of the same shares
        self.assertIn('href="#category-counts"', section)
        self.assertIn('id="category-counts"', html)

    def test_quick_info_ratio_is_worked_out_from_the_cleaned_rows(self):
        section = self.section(self.page().content.decode(), "quick-info")
        splits = story.split_counts()["splits"]
        cleaned = sum(s["cleaned_rows"] for s in splits)
        ratio = " / ".join(f"{round(s['cleaned_rows'] / cleaned * 100)}%" for s in splits)
        self.assertIn(f'data-quick="ratio">{ratio}</span>', section)
        self.assertIn(f'data-quick="cleaned">{grouped(cleaned)} samples</span>', section)
        self.assertIn("Text Classification", section)

    def test_category_balance_table_has_counts_and_percent(self):
        html = self.section(self.page().content.decode(), "category-counts")
        for row in story.category_counts()["rows"]:
            self.assertIn(f'{grouped(row["counts"][0])} ({row["percent"][0]}%)', html)

    def test_article_lengths_default_table_and_sentences(self):
        data = story.article_length_bins()
        html = self.section(self.page().content.decode(), "article-lengths")
        self.assertEqual(html.count('<tr data-bin>'), len(data["bins"]))
        self.assertIn(f'{data["over_max_len_percent"]}% of these articles are longer than {data["max_len"]} words', html)
        self.assertIn(f'{grouped(data["over_max"])} articles with 1,500 or more words are not shown', html)
        self.assertIn("Words are counted the way the model counts them", html)

    def test_article_lengths_controls_follow_the_query(self):
        data = story.article_length_bins(bin=100, max=2000, category="Sports", split="test")
        response = self.page(lengths_bin=100, lengths_max=2000, lengths_category="Sports", lengths_split="test")
        html = self.section(response.content.decode(), "article-lengths")
        self.assertEqual(html.count('<tr data-bin>'), 20)
        self.assertIn('<option value="Sports" selected>', html)
        self.assertIn('<option value="test" selected>', html)
        self.assertIn('<option value="100" selected>', html)
        self.assertIn('<option value="2000" selected>', html)
        self.assertIn(f'{data["over_max_len_percent"]}% of these articles', html)
        self.assertNotIn("Unknown value", html)

    def test_invalid_page_query_falls_back_to_the_default_with_a_message(self):
        for params in [{"lengths_bin": "7"}, {"lengths_max": "1234", "lengths_bin": "100"}, {"lengths_category": "Politics"}]:
            with self.subTest(params=params):
                response = self.page(**params)
                self.assertEqual(response.status_code, 200)
                html = self.section(response.content.decode(), "article-lengths")
                self.assertIn("Unknown value, showing the default.", html)
                self.assertEqual(html.count('<tr data-bin>'), 30)  # bin 50 up to 1500

    def test_top_words_default_is_business_and_query_changes_it(self):
        html = self.section(self.page().content.decode(), "top-words")
        first = story.top_words("Business")["words"][0]["word"]
        self.assertIn(f'<td lang="bn">{first}</td>', html)
        self.assertEqual(html.count("<tr data-word>"), 15)
        html = self.section(self.page(words_category="Crime").content.decode(), "top-words")
        self.assertIn(f'<td lang="bn">{story.top_words("Crime")["words"][0]["word"]}</td>', html)
        self.assertIn('<option value="Crime" selected>', html)
        html = self.section(self.page(words_category="Politics").content.decode(), "top-words")
        self.assertIn("Unknown value, showing the default.", html)
        self.assertIn('<option value="Business" selected>', html)

    def test_each_form_keeps_the_other_forms_values(self):
        html = self.page(lengths_bin=100, words_category="Crime").content.decode()
        lengths = self.section(html, "article-lengths")
        words = self.section(html, "top-words")
        self.assertIn('<input type="hidden" name="words_category" value="Crime">', lengths)
        self.assertIn('<input type="hidden" name="lengths_bin" value="100">', words)
        self.assertIn('action="#article-lengths"', lengths)
        self.assertIn('action="#top-words"', words)
        self.assertEqual(html.count(">Apply</button>"), 2)

    def test_model_result_tables(self):
        html = self.page().content.decode()
        matrix = self.section(html, "confusion-matrix")
        data = story.confusion_matrix()
        self.assertIn(f'{grouped(data["counts"][0][0])} ({data["row_percent"][0][0]}%)', matrix)
        scores = self.section(html, "category-scores")
        self.assertIn(f'{story.category_scores()["categories"][0]["f1"]:.3f}', scores)
        comparison = self.section(html, "model-comparison")
        models = story.model_comparison()
        self.assertLess(comparison.index(models["models"][0]["name"]), comparison.index(models["models"][1]["name"]))
        self.assertIn(f'{models["models"][0]["fresh_accuracy_percent"]}%', comparison)
        self.assertIn(f'{models["fresh_articles"]} fresh articles', comparison)

    def test_no_error_examples_or_fresh_article_details(self):
        html = self.page().content.decode()
        self.assertNotIn("prothomalo", html)
        self.assertNotIn("text_preview", html)

    def test_missing_data_gives_a_503_page_and_a_log_line(self):
        empty = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, empty)
        with mock.patch.object(story, "artifacts_dir", return_value=empty), self.assertLogs("analysis", "ERROR") as logs:
            response = self.page()
        self.assertEqual(response.status_code, 503)
        self.assertContains(response, "The Data Story is not available right now.", status_code=503)
        self.assertNotIn("ml_artifacts", response.content.decode())
        self.assertIn("split_counts.csv", "\n".join(logs.output))


@override_settings(STORAGES=PLAIN_STATIC)
class StoryTextTests(SimpleTestCase):
    def setUp(self):
        story.clear_cache()
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        for chart in team_text.CHARTS:
            (self.folder / f"{chart}.md").write_text(team_text.PLACEHOLDER + "\n", encoding="utf-8")
        patcher = mock.patch.object(team_text, "text_dir", return_value=self.folder)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_repository_has_one_file_per_section(self):
        for chart in team_text.CHARTS:
            self.assertTrue((team_text.TEXT_DIR / f"{chart}.md").is_file(), chart)

    def test_placeholder_is_shown_muted(self):
        html = self.client.get("/story/", secure=True).content.decode()
        self.assertEqual(html.count('class="story-placeholder"'), len(team_text.CHARTS))
        self.assertIn(team_text.PLACEHOLDER, html)

    def test_bangla_markdown_is_rendered(self):
        (self.folder / "top-words.md").write_text("### প্রধান শব্দ\n\n- প্রথম কথা\n- **দ্বিতীয়** কথা\n", encoding="utf-8")
        html = self.client.get("/story/", secure=True).content.decode()
        self.assertIn("<h3>প্রধান শব্দ</h3>", html)
        self.assertIn("<li><strong>দ্বিতীয়</strong> কথা</li>", html)

    def test_raw_html_is_shown_as_text(self):
        (self.folder / "category-counts.md").write_text(
            "Before <script>alert(1)</script> after.\n\n<div onclick=\"x()\">block</div>\n", encoding="utf-8")
        html = self.client.get("/story/", secure=True).content.decode()
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn('<div onclick="x()">', html)

    def test_status_command_lists_placeholder_missing_and_written(self):
        (self.folder / "top-words.md").write_text("Written by the team.\n", encoding="utf-8")
        (self.folder / "split-counts.md").unlink()
        out = StringIO()
        call_command("story_text_status", stdout=out)
        lines = out.getvalue()
        self.assertIn("written      top-words.md", lines)
        self.assertIn("missing      split-counts.md", lines)
        self.assertIn("placeholder  category-counts.md", lines)
        self.assertIn(f"{len(team_text.CHARTS) - 2} of {len(team_text.CHARTS)} files still have the placeholder", lines)
