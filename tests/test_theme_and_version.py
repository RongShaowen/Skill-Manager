"""Theme token integrity (FR-11) and version single source (FR-07)."""

import re
import unittest
from pathlib import Path

from _version import __version__
from ui.theme import COLORS, SOURCE_BADGE_COLORS, SIDEBAR_W, DETAIL_W

ROOT = Path(__file__).resolve().parent.parent
HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
COLORS_USE_RE = re.compile(r"""COLORS\[["']([a-z_]+)["']\]""")


def source_files():
    for rel in ("app.py", "main.py"):
        yield ROOT / rel
    for pkg in ("ui", "core", "utils"):
        yield from sorted((ROOT / pkg).glob("*.py"))


class ThemeTest(unittest.TestCase):
    def test_every_colors_key_used_exists(self):
        # Regression: sidebar once referenced COLORS["bg_sidebar"]
        # which did not exist, crashing startup with KeyError.
        missing = {}
        for path in source_files():
            text = path.read_text(encoding="utf-8")
            for key in COLORS_USE_RE.findall(text):
                if key not in COLORS:
                    missing.setdefault(key, []).append(path.name)
        self.assertEqual(missing, {})

    def test_no_hardcoded_hex_outside_theme(self):
        offenders = {}
        for path in source_files():
            if path.name == "theme.py":
                continue
            hits = HEX_RE.findall(path.read_text(encoding="utf-8"))
            if hits:
                offenders[path.relative_to(ROOT).as_posix()] = hits
        self.assertEqual(offenders, {})

    def test_old_dark_tokens_gone(self):
        for key in COLORS:
            self.assertFalse(key.startswith("accent_"), key)
            self.assertFalse(key.startswith("src_"), key)
            self.assertNotIn(key, ("glow", "glow_gold"))
        self.assertEqual(COLORS["bg_dark"], "#F5F2EB")
        self.assertEqual(COLORS["primary"], "#2B59C3")

    def test_source_badge_pairs_are_hex(self):
        for source, (fg, bg) in SOURCE_BADGE_COLORS.items():
            self.assertRegex(fg, r"^#[0-9A-Fa-f]{6}$", source)
            self.assertRegex(bg, r"^#[0-9A-Fa-f]{6}$", source)

    def test_dimensions_match_prd(self):
        self.assertEqual(SIDEBAR_W, 224)
        self.assertEqual(DETAIL_W, 348)


class VersionTest(unittest.TestCase):
    def test_version_is_2_0_0(self):
        self.assertEqual(__version__, "2.0.0")

    def test_installer_default_matches(self):
        iss = (ROOT / "installer.iss").read_text(encoding="utf-8")
        match = re.search(r'#define MyAppVersion "([\d.]+)"', iss)
        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), __version__)

    def test_no_hardcoded_version_in_app_or_sidebar(self):
        for rel in ("app.py", "ui/sidebar.py"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("from _version import __version__", text, rel)
            self.assertNotRegex(text, r'__version__\s*=\s*"', rel)
            self.assertNotIn("from app import __version__", text, rel)

    def test_changelog_has_current_version(self):
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn(f"## v{__version__}", changelog)


if __name__ == "__main__":
    unittest.main()
