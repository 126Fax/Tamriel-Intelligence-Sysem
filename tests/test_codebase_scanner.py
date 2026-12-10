import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from src.analysis.codebase_scanner import compare_scans, main, scan_codebase


class CodebaseScannerTests(unittest.TestCase):
    def test_scan_finds_new_files_and_excludes_git_and_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "src").mkdir()
            (root / ".git").mkdir()
            (root / "src" / "__pycache__").mkdir()
            (root / "src" / "module.py").write_bytes(b"hello")
            (root / ".git" / "metadata").write_bytes(b"not source")
            (root / "src" / "__pycache__" / "module.pyc").write_bytes(b"bytecode")
            snapshot = root / "data" / "performance" / "snapshot.json"
            snapshot.parent.mkdir(parents=True)
            snapshot.write_text("snapshot", encoding="utf-8")

            sizes = scan_codebase(root, snapshot)

            self.assertEqual(sizes, {"src/module.py": 5})

    def test_compare_scans_reports_added_removed_and_resized_files(self):
        changes = compare_scans(
            {"new.py": 8, "resized.py": 10},
            {"deleted.py": 4, "resized.py": 6},
        )

        self.assertEqual(changes["added"], {"new.py": 8})
        self.assertEqual(changes["removed"], {"deleted.py": 4})
        self.assertEqual(changes["resized"], {"resized.py": (6, 10)})

    def test_repeated_run_reports_new_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            snapshot = root / "snapshot.json"
            (root / "existing.py").write_text("one", encoding="utf-8")

            with redirect_stdout(StringIO()):
                main(["--root", str(root), "--snapshot", str(snapshot)])

            (root / "added.py").write_text("new file", encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output):
                main(["--root", str(root), "--snapshot", str(snapshot)])

            self.assertIn("1 added, 0 removed, 0 resized", output.getvalue())
            self.assertIn("added.py", output.getvalue())


if __name__ == "__main__":
    unittest.main()
