import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from src import jsonfmt


class CliTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)

    def write(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = jsonfmt.main(argv)
        return status, out.getvalue(), err.getvalue()

    def test_prints_formatted_document(self):
        path = self.write("config.json", '{"b":1,"a":2}')
        status, out, _ = self.run_cli([str(path), "--sort"])
        self.assertEqual(status, jsonfmt.EXIT_OK)
        self.assertEqual(out, '{\n  "a": 2,\n  "b": 1\n}\n')

    def test_in_place_reports_backup(self):
        path = self.write("config.json", '{"a":1}')
        status, _, err = self.run_cli([str(path), "--in-place"])
        self.assertEqual(status, jsonfmt.EXIT_OK)
        self.assertIn("backup", err)
        self.assertTrue((self.root / "config.json.bak").exists())

    def test_check_mode_reports_difference(self):
        path = self.write("config.json", '{"a":1}')
        status, _, err = self.run_cli([str(path), "--check"])
        self.assertEqual(status, jsonfmt.EXIT_DIFFERS)
        self.assertIn("not formatted", err)

    def test_check_mode_accepts_formatted_file(self):
        path = self.write("config.json", jsonfmt.render_document({"a": 1}))
        status, _, _ = self.run_cli([str(path), "--check"])
        self.assertEqual(status, jsonfmt.EXIT_OK)

    def test_parse_error_exit_code(self):
        path = self.write("broken.json", "{")
        status, _, err = self.run_cli([str(path)])
        self.assertEqual(status, jsonfmt.EXIT_PARSE_ERROR)
        self.assertIn("invalid JSON", err)

    def test_missing_file_exit_code(self):
        status, _, _ = self.run_cli([str(self.root / "absent.json")])
        self.assertEqual(status, jsonfmt.EXIT_IO_ERROR)

    def test_no_backup_flag(self):
        path = self.write("config.json", '{"a":1}')
        status, _, err = self.run_cli([str(path), "--in-place", "--no-backup"])
        self.assertEqual(status, jsonfmt.EXIT_OK)
        self.assertIn("no backup", err)
        self.assertFalse((self.root / "config.json.bak").exists())


if __name__ == "__main__":
    unittest.main()
