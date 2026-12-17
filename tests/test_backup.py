import tempfile
import unittest
from pathlib import Path

from src import jsonfmt


class BackupNamingTest(unittest.TestCase):
    def test_suffix_keeps_directory(self):
        path = Path("/tmp/data/config.json")
        self.assertEqual(jsonfmt.backup_path(path, ".orig"), Path("/tmp/data/config.json.orig"))

    def test_backup_written_before_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text('{"a":1}', encoding="utf-8")
            result = jsonfmt.format_file(path, suffix=".keep")
            backup = Path(result["backup"])
            self.assertEqual(backup.name, "config.json.keep")
            self.assertEqual(backup.read_text(encoding="utf-8"), '{"a":1}')
            self.assertTrue(jsonfmt.is_formatted(path))


if __name__ == "__main__":
    unittest.main()
