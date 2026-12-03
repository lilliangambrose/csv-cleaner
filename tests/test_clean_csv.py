import io
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory

from clean_csv import CleanError, clean, main, render_csv


class CleanerTests(unittest.TestCase):
    def test_sample_output(self):
        examples = Path(__file__).resolve().parents[1] / "examples"

        with (examples / "messy_entries.csv").open(newline="") as source:
            headers, rows, report = clean(source)

        expected = (
            "entry_id,title,category\n"
            "E101,Morning Light,Landscape\n"
            "E102,City Rain,Street\n"
            'E103,"Light, Shadow",Portrait\n'
        )

        self.assertEqual(render_csv(headers, rows), expected)
        self.assertEqual(report.rows_read, 7)
        self.assertEqual(report.rows_written, 3)
        self.assertEqual(report.empty_rows_removed, 2)
        self.assertEqual(report.duplicate_rows_removed, 2)
        self.assertEqual(report.cells_trimmed, 8)
        self.assertEqual(report.headers_renamed, 3)

        self.assertEqual(
            report.rows_read,
            report.rows_written
            + report.empty_rows_removed
            + report.duplicate_rows_removed,
        )

    def test_repeat_cleaning(self):
        source = io.StringIO(
            " ID , Name \n"
            " 1 , Alice \n"
            "1,Alice\n"
        )

        first_headers, first_rows, _ = clean(source)
        first = render_csv(first_headers, first_rows)

        headers, rows, report = clean(io.StringIO(first))

        self.assertEqual(render_csv(headers, rows), first)
        self.assertEqual(report.cells_trimmed, 0)
        self.assertEqual(report.duplicate_rows_removed, 0)
        self.assertEqual(report.headers_renamed, 0)

    def test_quoted_fields_and_unicode(self):
        source = io.StringIO(
            'title,note\n'
            '" Café, Daylight ","line one\nline two"\n'
        )

        headers, rows, _ = clean(source)

        self.assertEqual(
            rows,
            [["Café, Daylight", "line one\nline two"]],
        )

        second_headers, second_rows, _ = clean(
            io.StringIO(render_csv(headers, rows))
        )

        self.assertEqual(
            (second_headers, second_rows),
            (headers, rows),
        )

    def test_same_id_with_different_data(self):
        source = io.StringIO(
            "id,title\n"
            "1,Alpha\n"
            "1,Beta\n"
        )

        _, rows, report = clean(source)

        self.assertEqual(rows, [["1", "Alpha"], ["1", "Beta"]])
        self.assertEqual(report.duplicate_rows_removed, 0)

    def test_empty_rows(self):
        source = io.StringIO(
            "id,name\n"
            "\n"
            " , \n"
            "1,Alice\n"
        )

        _, rows, report = clean(source)

        self.assertEqual(rows, [["1", "Alice"]])
        self.assertEqual(report.empty_rows_removed, 2)

    def test_invalid_headers(self):
        cases = (
            "",
            "\n",
            "id, \n",
            " Entry ID ,entry_id\n",
        )

        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(CleanError):
                    clean(io.StringIO(text))

    def test_invalid_csv(self):
        cases = (
            "id,name\n1\n",
            "id,name\n1,Alice,extra\n",
            'id,name\n1,"unfinished\n',
        )

        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(CleanError):
                    clean(io.StringIO(text))

    def test_values_and_order(self):
        source = io.StringIO(
            "ID,code\n"
            "2,001\n"
            "1,002\n"
            "2,001\n"
        )

        headers, rows, report = clean(source)

        self.assertEqual(headers, ["id", "code"])
        self.assertEqual(rows, [["2", "001"], ["1", "002"]])
        self.assertEqual(report.duplicate_rows_removed, 1)

    def test_existing_output_is_preserved(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            destination = Path(directory) / "output.csv"

            source.write_text("id,name\n1,Alice\n", encoding="utf-8")
            destination.write_text(
                "existing output\n",
                encoding="utf-8",
            )
            original_output = destination.read_bytes()

            with redirect_stderr(io.StringIO()):
                status = main([
                    str(source),
                    "--output",
                    str(destination),
                ])

            self.assertEqual(status, 1)
            self.assertEqual(
                destination.read_bytes(),
                original_output,
            )

    def test_invalid_input_creates_no_output(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            destination = Path(directory) / "output.csv"

            source.write_text("id,name\n1\n", encoding="utf-8")
            original = source.read_bytes()

            with redirect_stderr(io.StringIO()):
                status = main([
                    str(source),
                    "--output",
                    str(destination),
                ])

            self.assertEqual(status, 1)
            self.assertFalse(destination.exists())
            self.assertEqual(source.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
