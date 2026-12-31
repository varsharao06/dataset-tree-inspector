"""Exercise the comparison with copies of existing repository files."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from compare_archive import compare

HERE = Path(__file__).resolve().parent


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.folder = root / "workspace"
        self.folder.mkdir()
        self.archive = root / "export.zip"
        with ZipFile(self.archive, "w") as z:
            for name in ("inventory.py", "recorded.json", ".gitignore"):
                z.write(HERE / name, "package/" + name)
                (self.folder / name).write_bytes((HERE / name).read_bytes())

    def report(self):
        return compare(self.archive, self.folder, unwrap=True)

    def cli(self):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(HERE / "compare_archive.py"),
                str(self.archive),
                str(self.folder),
                "--unwrap",
            ],
            check=False,
            capture_output=True,
            text=True,
        )

    def test_matching_metadata(self):
        before = self.archive.read_bytes()
        result = self.cli()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)["same_path_and_size"], 3)
        self.assertEqual(before, self.archive.read_bytes())

    def test_strict_by_default(self):
        r = compare(self.archive, self.folder)
        self.assertEqual(r["same_path_and_size"], 0)
        self.assertEqual(r["directories_only_in_zip"], 1)
        self.assertEqual(r["status"], "different")

    def test_rename_with_unchanged_totals(self):
        (self.folder / "inventory.py").rename(self.folder / "compare_archive.py")
        r = self.report()
        self.assertEqual(r["folder_minus_zip_bytes"], 0)
        self.assertEqual((r["files_only_in_zip"], r["files_only_in_folder"]), (1, 1))
        self.assertEqual(self.cli().returncode, 1)

    def test_size_change(self):
        (self.folder / "inventory.py").write_bytes(
            (HERE / "recorded.json").read_bytes()
        )
        self.assertEqual(self.report()["size_mismatch"], 1)

    def test_hidden_file(self):
        (self.folder / ".gitignore").unlink()
        self.assertEqual(self.report()["files_only_in_zip"], 1)

    def test_empty_directory(self):
        (self.folder / "extra").mkdir()
        self.assertEqual(self.report()["directories_only_in_folder"], 1)

    def test_multiple_roots(self):
        with ZipFile(self.archive, "a") as z:
            z.write(HERE / ".gitignore", ".gitignore")
        with self.assertRaises(ValueError):
            self.report()

    def test_names_omitted(self):
        output = self.cli().stdout
        for token in (str(self.folder), self.archive.name, "package", "inventory.py"):
            self.assertNotIn(token, output)

    def test_missing_archive(self):
        self.archive.unlink()
        result = self.cli()
        self.assertEqual(result.returncode, 2)
        self.assertNotIn(str(self.archive), result.stderr)

    def test_skipped_entry_is_incomplete(self):
        try:
            (self.folder / "alias").symlink_to(self.folder / "inventory.py")
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.assertEqual(self.report()["status"], "incomplete")
        self.assertEqual(self.cli().returncode, 2)

    def test_archive_inside_folder(self):
        inside = self.archive.rename(self.folder / self.archive.name)
        with self.assertRaises(ValueError):
            compare(inside, self.folder)
