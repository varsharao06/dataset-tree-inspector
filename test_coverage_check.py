import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from coverage_check import EXTENSIONS, assess, check, recorded, summarize

ROOT = Path(__file__).resolve().parent


class Coverage(unittest.TestCase):
    def test_saved_copy_report(self):
        result = recorded()
        self.assertEqual(result["positive_download_http_status"], 404)
        self.assertTrue(result["printed_success"])
        self.assertEqual(result["counts"], {"positive": 0, "negative": 4275})
        self.assertEqual(result["missing_classes"], ["positive"])
        self.assertFalse(result["both_classes_present"])

    def test_report_status(self):
        proc = self.invoke("--recorded")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(json.loads(proc.stdout), recorded())

    @staticmethod
    def invoke(*args):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "coverage_check.py"), *args],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_invalid_counts(self):
        for n in (True, None, 0.5, -1):
            with self.assertRaises(ValueError):
                assess(n, 1)

    def test_both_empty_and_negative_absent(self):
        self.assertEqual(assess(0, 0)["missing_classes"], ["positive", "negative"])
        self.assertEqual(assess(1, 0)["missing_classes"], ["negative"])
        self.assertTrue(assess(1, 1)["both_classes_present"])

    def test_metadata_rules(self):
        # Directory index keys and sizes only. No image data is created.
        files = {(ext, "frame" + ext.upper()): 1 for ext in EXTENSIONS}
        files[("extra", "FRAME.png")] = 1
        files[("empty.tif",)] = 0
        files[("readme.txt",)] = 1
        summary = summarize(({"skipped": 2}, (set(), files)))
        self.assertEqual(summary["nonempty_candidates"], 7)
        self.assertEqual(summary["zero_byte_candidates"], 1)
        self.assertEqual(summary["repeated_basename_groups"], 1)
        self.assertEqual(summary["skipped_special_entries"], 2)

    def test_same_or_nested_source(self):
        with TemporaryDirectory() as d:
            nested = Path(d) / "nested"
            nested.mkdir()
            for a, b in [(d, d), (d, nested), (nested, d)]:
                with self.assertRaises(ValueError):
                    check(a, b)

    def test_folder_archive_and_privacy(self):
        with TemporaryDirectory() as d:
            folder = Path(d) / "private-folder"
            folder.mkdir()
            path = Path(d) / "private-input.zip"
            with ZipFile(path, "w") as z:
                z.write(ROOT / "inventory.py", "inventory.py")
            before = path.read_bytes()
            proc = self.invoke("--positive", folder, "--negative", path)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout)["total"], 0)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(folder.iterdir()), [])
            for value in (d, path.name, folder.name, "inventory.py"):
                self.assertNotIn(value, proc.stdout + proc.stderr)

    def test_missing_source(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "missing-input"
            proc = self.invoke("--positive", path, "--negative", ROOT)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("error", json.loads(proc.stdout))
            self.assertNotIn(str(path), proc.stdout + proc.stderr)
