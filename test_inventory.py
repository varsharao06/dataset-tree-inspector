import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from inventory import human_size, inventory, tree

HERE = Path(__file__).resolve().parent


class Checks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / "input"
        self.folder.mkdir()
        self.archive = self.root / "source.zip"
        with ZipFile(self.archive, "w") as z:
            for name in ["inventory.py", "recorded.json", ".gitignore"]:
                data = (HERE / name).read_bytes()
                (self.folder / name).write_bytes(data)
                z.writestr(name, data)

    def test_same_totals(self):
        self.assertEqual(inventory(self.folder), inventory(self.archive))

    def test_summary_hides_names(self):
        text = subprocess.check_output(
            [sys.executable, "-B", str(HERE / "inventory.py"), str(self.archive)],
            text=True,
        )
        self.assertEqual(json.loads(text)["files"], 3)
        for name in ("inventory.py", "recorded.json", ".gitignore", str(self.archive)):
            self.assertNotIn(name, text)

    def test_source_unchanged(self):
        before = self.archive.read_bytes()
        inventory(self.archive)
        self.assertEqual(before, self.archive.read_bytes())
        self.assertEqual(set(self.root.iterdir()), {self.folder, self.archive})

    def test_preview_controls(self):
        summary, index = inventory(self.folder)
        self.assertEqual(summary["types"]["no_extension"], 1)
        self.assertEqual(len(tree(index)), 2)
        self.assertEqual(len(tree(index, show_hidden=True)), 3)
        self.assertIn("1 more", tree(index, limit=1)[-1])
        self.assertEqual(summary["files"], 3)

    def test_folder_depth(self):
        child = self.folder / "nested"
        child.mkdir()
        (self.folder / "inventory.py").rename(child / "inventory.py")
        summary, index = inventory(self.folder)
        self.assertEqual(summary["folders"], 1)
        self.assertNotIn("inventory.py", str(tree(index, depth=1)))
        self.assertIn("inventory.py", str(tree(index, depth=2)))

    def test_unknown_suffix(self):
        (self.folder / "recorded.json").rename(self.folder / "data.unlisted")
        summary, _ = inventory(self.folder)
        self.assertEqual(summary["types"]["other"], 1)
        self.assertNotIn("unlisted", str(summary))

    def test_symlink(self):
        try:
            (self.folder / "loop").symlink_to(self.folder, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.assertEqual(inventory(self.folder)[0]["skipped"], 1)

    def test_limits(self):
        for opts in ({"depth": 0}, {"limit": 0}):
            with self.assertRaises(ValueError):
                tree(inventory(self.folder)[1], **opts)

    def test_conflict(self):
        with ZipFile(self.archive, "a") as z:
            z.write(HERE / "inventory.py", "recorded.json/inventory.py")
        with self.assertRaises(ValueError):
            inventory(self.archive)

    def test_recorded_totals(self):
        records = json.loads((HERE / "recorded.json").read_text())
        self.assertEqual(len(records), 4)
        for row in records.values():
            self.assertEqual(sum(row["types"].values()), row["files"])
        self.assertEqual(sum(row["bytes"] for row in records.values()), 617811)
        self.assertEqual(sum(row["files"] for row in records.values()), 85)

    def test_units(self):
        self.assertEqual(human_size(1024), "1.0 KiB")
