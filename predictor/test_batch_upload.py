"""Step 11 (upload + validate): BatchUploadForm accepts a whole good file or rejects it with a message."""
import csv
import io
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings

from .forms import BatchUploadForm, clean_filename
from .testing import make_bangla_text


def csv_bytes(rows, header=("text",), encoding="utf-8"):
    """A CSV file written with csv.writer (our own invented Bangla text)."""
    out = io.StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(header)
    for row in rows:
        writer.writerow(row if isinstance(row, (list, tuple)) else [row])
    return out.getvalue().encode(encoding)


def upload(content, name="articles.csv"):
    return SimpleUploadedFile(name, content, content_type="text/csv")


class BatchUploadFormTests(SimpleTestCase):
    def check(self, content, name="articles.csv"):
        form = BatchUploadForm(data={}, files={"file": upload(content, name)})
        return form, form.is_valid()

    def error(self, content, name="articles.csv"):
        form, valid = self.check(content, name)
        self.assertFalse(valid)
        return form.errors["file"][0]

    def test_good_csv_with_three_rows(self):
        texts = [make_bangla_text(25, topic) for topic in ("sports", "business", "technology")]
        form, valid = self.check(csv_bytes(texts))
        self.assertTrue(valid, form.errors)
        self.assertEqual(form.cleaned_data["file"], {"name": "articles.csv", "texts": texts})

    def test_header_is_trimmed_and_case_insensitive_and_other_columns_are_ignored(self):
        text = make_bangla_text(25)
        form, valid = self.check(csv_bytes([["7", text]], header=("id", " Text ")))
        self.assertTrue(valid, form.errors)
        self.assertEqual(form.cleaned_data["file"]["texts"], [text])

    def test_excel_bom_is_accepted(self):
        form, valid = self.check(csv_bytes([make_bangla_text(25)], encoding="utf-8-sig"))
        self.assertTrue(valid, form.errors)

    def test_newline_inside_quotes_is_one_row_and_blank_lines_are_not_rows(self):
        text = make_bangla_text(12) + "\n" + make_bangla_text(12)
        content = csv_bytes([text]) + b"\r\n\r\n"
        form, valid = self.check(content)
        self.assertTrue(valid, form.errors)
        self.assertEqual(form.cleaned_data["file"]["texts"], [text])

    def test_missing_text_column(self):
        self.assertEqual(self.error(csv_bytes(["x"], header=("article",))), 'The file needs a column named "text".')

    def test_two_text_columns(self):
        self.assertEqual(self.error(csv_bytes([["a", "b"]], header=("Text", "text "))),
                         "The file has more than one text column.")

    def test_empty_file(self):
        self.assertEqual(self.error(b""), "The file is empty.")

    def test_header_only(self):
        self.assertEqual(self.error(csv_bytes([])), "The file has no rows to classify.")

    @override_settings(BATCH_MAX_ROWS=200)
    def test_201_rows_rejected_whole_and_200_accepted(self):
        self.assertEqual(self.error(csv_bytes(["লেখা"] * 201)),
                         "The file has more than 200 rows. Please split it into smaller files.")
        form, valid = self.check(csv_bytes(["লেখা"] * 200))
        self.assertTrue(valid, form.errors)

    @override_settings(BATCH_MAX_BYTES=1024 * 1024)
    def test_big_file_rejected_by_size_before_reading(self):
        big = upload(csv_bytes(["ক" * 400_000]))  # about 1.2 MB
        big.file = mock.Mock(read=mock.Mock(side_effect=AssertionError("the file was read")))  # size check comes first
        form = BatchUploadForm(data={}, files={"file": big})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["file"][0], "The file is too big (max 1 MB).")

    @override_settings(BATCH_MAX_BYTES=1024 * 1024)
    def test_big_file_with_a_wrong_size_rejected_after_reading(self):
        big = upload(csv_bytes(["ক" * 400_000]))  # about 1.2 MB
        big.size = 10  # a lying size: read(max + 1) still catches it
        form = BatchUploadForm(data={}, files={"file": big})
        self.assertFalse(form.is_valid())
        self.assertIn("The file is too big", form.errors["file"][0])

    def test_wrong_encoding(self):
        self.assertEqual(self.error(csv_bytes([make_bangla_text(25)], encoding="utf-16")), "The file must be UTF-8.")

    def test_nul_byte(self):
        self.assertEqual(self.error(b"text\nabc\x00def\n"),
                         "The file contains NUL bytes. Please save it as a plain CSV file.")

    def test_not_a_csv_name(self):
        self.assertEqual(self.error(csv_bytes(["x"]), name="articles.xlsx"), "Please choose a CSV file (.csv).")

    def test_upper_case_extension_is_fine(self):
        form, valid = self.check(csv_bytes(["লেখা"]), name="ARTICLES.CSV")
        self.assertTrue(valid, form.errors)

    def test_help_text_reads_the_limits_from_settings(self):
        self.assertEqual(BatchUploadForm().fields["file"].help_text,
                         "CSV · UTF-8 · a text column · up to 200 rows · up to 2 MB")


class CleanFilenameTests(SimpleTestCase):
    def test_folder_and_control_characters_are_removed(self):
        self.assertEqual(clean_filename("C:\\Users\\me\\news\x07\n.csv"), "news.csv")
        self.assertEqual(clean_filename("../../etc/খবর.csv"), "খবর.csv")

    def test_bangla_joiners_are_kept(self):
        self.assertEqual(clean_filename("র\u200dযাব.csv"), "র\u200dযাব.csv")

    def test_long_name_is_cut_to_255_and_keeps_the_extension(self):
        name = clean_filename("ক" * 300 + ".csv")
        self.assertEqual(len(name), 255)
        self.assertTrue(name.endswith(".csv"))

    def test_nothing_left_or_wrong_extension(self):
        for name in (".csv", "\x01.csv", "notes.txt", "csv", ""):
            self.assertIsNone(clean_filename(name), name)
