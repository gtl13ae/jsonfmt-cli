import tempfile
import unittest
from pathlib import Path

from src import jsonfmt


class RenderDocumentTest(unittest.TestCase):
    def test_indent_two_spaces(self):
        self.assertEqual(jsonfmt.render_document({"a": 1}), '{\n  "a": 1\n}\n')

    def test_sort_keys_orders_nested_objects(self):
        value = {"b": {"z": 1, "a": 2}, "a": 3}
        text = jsonfmt.render_document(value, sort_keys=True)
        self.assertEqual(text, '{\n  "a": 3,\n  "b": {\n    "a": 2,\n    "z": 1\n  }\n}\n')

    def test_trailing_newline_always_present(self):
        self.assertTrue(jsonfmt.render_document([]).endswith("\n"))

    def test_negative_indent_rejected(self):
        with self.assertRaises(jsonfmt.FormatError):
            jsonfmt.render_document({}, indent=-1)


class ParseDocumentTest(unittest.TestCase):
    def test_reports_line_and_column(self):
        with self.assertRaises(jsonfmt.FormatError) as caught:
            jsonfmt.parse_document('{"a": }', Path("broken.json"))
        self.assertEqual(caught.exception.status, jsonfmt.EXIT_PARSE_ERROR)
        self.assertIn("line 1", str(caught.exception))

    def test_missing_file_is_io_error(self):
        with self.assertRaises(jsonfmt.FormatError) as caught:
            jsonfmt.read_document(Path("does-not-exist.json"))
        self.assertEqual(caught.exception.status, jsonfmt.EXIT_IO_ERROR)


class BackupPathTest(unittest.TestCase):
    def test_default_suffix_appended(self):
        self.assertEqual(jsonfmt.backup_path(Path("config.json")), Path("config.json.bak"))

    def test_empty_suffix_rejected(self):
        with self.assertRaises(jsonfmt.FormatError):
            jsonfmt.backup_path(Path("config.json"), "")


class FormatFileTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_rewrites_and_keeps_backup(self):
        path = self.write("config.json", '{"b":1,"a":2}')
        result = jsonfmt.format_file(path, sort_keys=True)
        self.assertTrue(result["written"])
        self.assertEqual(path.read_text(encoding="utf-8"), '{\n  "a": 2,\n  "b": 1\n}\n')
        backup = Path(result["backup"])
        self.assertEqual(backup.read_text(encoding="utf-8"), '{"b":1,"a":2}')

    def test_unchanged_file_skips_backup(self):
        path = self.write("config.json", '{\n  "a": 1\n}\n')
        result = jsonfmt.format_file(path)
        self.assertFalse(result["changed"])
        self.assertIsNone(result["backup"])

    def test_backup_disabled(self):
        path = self.write("config.json", '{"a":1}')
        result = jsonfmt.format_file(path, backup=False)
        self.assertIsNone(result["backup"])
        self.assertFalse((self.root / "config.json.bak").exists())

    def test_custom_suffix(self):
        path = self.write("config.json", '{"a":1}')
        result = jsonfmt.format_file(path, suffix=".orig")
        self.assertTrue(Path(result["backup"]).name.endswith(".orig"))

    def test_invalid_json_leaves_file_untouched(self):
        path = self.write("broken.json", "{")
        with self.assertRaises(jsonfmt.FormatError):
            jsonfmt.format_file(path)
        self.assertEqual(path.read_text(encoding="utf-8"), "{")


class IsFormattedTest(unittest.TestCase):
    def test_detects_compact_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text('{"a":1}', encoding="utf-8")
            self.assertFalse(jsonfmt.is_formatted(path))

    def test_accepts_canonical_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(jsonfmt.render_document({"a": 1}), encoding="utf-8")
            self.assertTrue(jsonfmt.is_formatted(path))


if __name__ == "__main__":
    unittest.main()
