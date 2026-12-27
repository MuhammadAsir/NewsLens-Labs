"""The team's explanation for each Data Story section: analysis/story_text/<chart>.md, shown as Markdown.

The team writes these files (rules.md); the code only leaves a placeholder. Raw HTML inside a file is shown as
plain text, so a stray tag cannot break the page or run a script.
"""
from pathlib import Path

import markdown
from django.utils.safestring import mark_safe

TEXT_DIR = Path(__file__).resolve().parent / "story_text"
PLACEHOLDER = "Explanation to be written by the team."
CHARTS = ["split-counts", "category-counts", "article-lengths", "top-words",
          "confusion-matrix", "category-scores", "model-comparison"]


def text_dir():
    return TEXT_DIR


def markdown_to_html(source, **options):
    """Markdown to HTML with raw HTML turned off. `options` go to markdown.Markdown (e.g. extensions)."""
    md = markdown.Markdown(**options)
    md.preprocessors.deregister("html_block")  # <div>...</div> blocks
    md.inlinePatterns.deregister("html")       # <script> and other inline tags
    return md.convert(source)  # what is left is escaped by Markdown itself


def status(chart):
    """'missing', 'placeholder' or 'written'."""
    path = text_dir() / f"{chart}.md"
    if not path.is_file():
        return "missing"
    return "placeholder" if PLACEHOLDER in path.read_text(encoding="utf-8") else "written"


def section_text(chart):
    """{"placeholder": True} or {"placeholder": False, "html": safe HTML}."""
    if status(chart) != "written":
        return {"placeholder": True}
    source = (text_dir() / f"{chart}.md").read_text(encoding="utf-8")
    return {"placeholder": False, "html": mark_safe(markdown_to_html(source))}  # raw HTML is off, see above
