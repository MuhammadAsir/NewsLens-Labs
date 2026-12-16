import csv
import io
import os
import unicodedata

from django import forms
from django.conf import settings

from .validators import validate_article_text


class ArticleForm(forms.Form):
    # No max_length here: it would add a maxlength attribute, and the browser would cut a long paste
    # silently. The length limit is checked (with a message) in validate_article_text.
    text = forms.CharField(
        label="Article",
        widget=forms.Textarea(attrs={
            "rows": 6, "lang": "bn",
            "placeholder": "এখানে একটি পুরো বাংলা সংবাদ paste করুন…",
        }),
        error_messages={"required": "Please paste a news article."},
    )

    def clean_text(self):
        return validate_article_text(self.cleaned_data["text"])


def max_megabytes():
    return f"{settings.BATCH_MAX_BYTES / (1024 * 1024):g}"  # 2097152 -> "2"


def clean_filename(name):
    """Only the file name: no folder, no control characters, at most 255 characters. None if nothing is left."""
    name = os.path.basename((name or "").replace("\\", "/"))
    # Only Cc (control characters). Not Cf: Bangla needs ZWJ/ZWNJ.
    name = "".join(ch for ch in name if unicodedata.category(ch) != "Cc").strip()
    stem, extension = os.path.splitext(name)
    if not stem or extension.lower() != ".csv":
        return None
    return stem[:255 - len(extension)] + extension


class BatchUploadForm(forms.Form):
    file = forms.FileField(
        label="CSV file",
        widget=forms.FileInput(attrs={"accept": ".csv"}),  # only a hint for the browser; the server checks
        error_messages={"required": "Please choose a CSV file.", "empty": "The file is empty."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["file"].help_text = (
            f"CSV · UTF-8 · a text column · up to {settings.BATCH_MAX_ROWS} rows · up to {max_megabytes()} MB"
        )

    def clean_file(self):
        """Return {"name": ..., "texts": [...]} or raise ValidationError. The whole file passes, or nothing."""
        upload = self.cleaned_data["file"]
        too_big = forms.ValidationError(f"The file is too big (max {max_megabytes()} MB).")
        if upload.size > settings.BATCH_MAX_BYTES:
            raise too_big  # before reading anything

        name = clean_filename(upload.name)
        if name is None:
            raise forms.ValidationError("Please choose a CSV file (.csv).")

        raw = upload.read(settings.BATCH_MAX_BYTES + 1)  # never trust size alone
        if len(raw) > settings.BATCH_MAX_BYTES:
            raise too_big
        try:
            content = raw.decode("utf-8-sig")  # -sig: drops the BOM that Excel adds
        except UnicodeDecodeError:
            raise forms.ValidationError("The file must be UTF-8.")
        if "\x00" in content:
            raise forms.ValidationError("The file contains NUL bytes. Please save it as a plain CSV file.")

        try:
            return {"name": name, "texts": read_texts(content)}
        except csv.Error:
            raise forms.ValidationError("The file could not be read as CSV.")


def read_texts(content):
    """The "text" cell of every data row. Raises ValidationError for a wrong header or row count."""
    reader = csv.DictReader(io.StringIO(content, newline=""))  # comma, quotes and newlines inside quotes
    if reader.fieldnames is None:
        raise forms.ValidationError("The file is empty.")
    columns = [name for name in reader.fieldnames if (name or "").strip().lower() == "text"]
    if not columns:
        raise forms.ValidationError('The file needs a column named "text".')
    if len(columns) > 1:
        raise forms.ValidationError("The file has more than one text column.")

    texts = []
    for row in reader:  # DictReader already skips fully blank lines
        if len(texts) == settings.BATCH_MAX_ROWS:
            raise forms.ValidationError(
                f"The file has more than {settings.BATCH_MAX_ROWS} rows. Please split it into smaller files."
            )
        texts.append(row[columns[0]] or "")  # a short row gives None
    if not texts:
        raise forms.ValidationError("The file has no rows to classify.")
    return texts
