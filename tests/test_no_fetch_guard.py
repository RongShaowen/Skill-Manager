"""Guard tests: check_no_fetch must fail on injected violations.

Banned strings are assembled dynamically so this test file itself
does not trip the guard when it scans the repository.
"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GUARD = REPO_ROOT / "scripts" / "check_no_fetch.py"

REQ = "req" + "uests"
DL_SYMBOL = "download" + "_skill"
ZIP = "Zip" + "File"
KEY = "btn_" + "download"
EXC = "#" + " no-fetch-" + "exception: "


def run_guard(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(GUARD), "--root", str(root)],
        capture_output=True, text=True)


class GuardTest(unittest.TestCase):
    def make_tree(self, files: dict[str, str]) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def test_clean_tree_passes(self):
        root = self.make_tree({
            "app.py": "import os\n\nprint(os.getcwd())\n",
            "requirements.txt": "customtkinter==6.0.0\nPyYAML==6.0.2\n",
        })
        result = run_guard(root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_network_import_fails(self):
        root = self.make_tree({"core/x.py": f"import {REQ}\n"})
        result = run_guard(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("network client import", result.stdout)

    def test_download_symbol_and_zip_fail(self):
        root = self.make_tree({
            "ui/x.py": f"def f():\n    return {DL_SYMBOL}(url)\n",
            "core/y.py": f"import zipfile\nzf = zipfile.{ZIP}('a.zip')\n",
        })
        result = run_guard(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("download symbol", result.stdout)
        self.assertIn("ZipFile extraction", result.stdout)

    def test_i18n_key_and_requirement_fail(self):
        root = self.make_tree({
            "utils/i18n.py": f'STRINGS = {{"{KEY}": "x"}}\n',
            "requirements.txt": f"{REQ}>=2.31.0\n",
        })
        result = run_guard(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("i18n key", result.stdout)
        self.assertIn("network client dependency", result.stdout)

    def test_exception_outside_core_ui_is_allowed_but_capped(self):
        ok = self.make_tree({
            "tools/x.py": f"import {REQ}  {EXC}one-off migration script\n",
        })
        self.assertEqual(run_guard(ok).returncode, 0)

        too_many = self.make_tree({
            f"tools/x{i}.py": f"import {REQ}  {EXC}reason {i}\n"
            for i in range(4)
        })
        result = run_guard(too_many)
        self.assertEqual(result.returncode, 1)
        self.assertIn("too many", result.stdout)

    def test_exception_inside_core_is_rejected(self):
        root = self.make_tree({
            "core/x.py": f"import {REQ}  {EXC}not allowed here\n",
        })
        result = run_guard(root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not allowed", result.stdout)

    def test_repository_itself_is_clean(self):
        result = run_guard(REPO_ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
