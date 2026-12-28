"""SkillInfo v2 scanner wiring tests (P1-2/3/4)."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import scanner


def make_skill(root: Path, rel: str, name: str, extra: str = ""):
    skill_dir = root / rel
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: a {name} skill\n{extra}---\nbody\n",
        encoding="utf-8")
    return str(skill_dir)


class ScannerV2Test(unittest.TestCase):
    def scan(self, entries):
        with mock.patch.object(scanner, "find_skill_dirs",
                               return_value=entries):
            return scanner.scan_all_skills()

    def test_attribution_and_category_resolved(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            path = make_skill(home, ".claude/skills/docx-helper",
                              "docx-helper")
            with mock.patch("core.harness_registry.os.path.expanduser",
                            return_value=str(home)):
                skills = self.scan([("claude", path)])
            self.assertEqual(len(skills), 1)
            s = skills[0]
            self.assertEqual(s.harness_id, "claude_code")
            self.assertEqual(s.callable_by, ["claude_code"])
            self.assertEqual(s.origin_scope, "installed")
            self.assertEqual(s.category, "doc_writing")
            self.assertTrue(s.writable)
            self.assertFalse(s.is_readonly)
            self.assertTrue(s.content_hash)
            self.assertEqual(s.id, "claude_code/user/docx-helper")

    def test_same_name_multiple_harnesses_kept_and_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            a = make_skill(home, ".claude/skills/pdf", "pdf")
            b = make_skill(home, ".codex/skills/pdf", "pdf")
            with mock.patch("core.harness_registry.os.path.expanduser",
                            return_value=str(home)):
                skills = self.scan([("claude", a), ("codex", b)])
            self.assertEqual(len(skills), 2)
            self.assertTrue(all(s.multi_registration for s in skills))
            self.assertEqual({s.harness_id for s in skills},
                             {"claude_code", "codex"})

    def test_builtin_bundled_readonly(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            path = make_skill(
                home,
                ".local/share/mimocode/builtin_skills/p/skills/core",
                "core")
            with mock.patch("core.harness_registry.os.path.expanduser",
                            return_value=str(home)):
                skills = self.scan([("builtin", path)])
            self.assertEqual(skills[0].origin_scope, "bundled")
            self.assertTrue(skills[0].is_readonly)

    def test_discovered_unknown_explicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = make_skill(Path(tmp), "elsewhere/mystery", "mystery")
            skills = self.scan([("discovered", path)])
            s = skills[0]
            self.assertEqual(s.harness_id, "unknown")
            self.assertEqual(s.origin_scope, "unknown")
            self.assertEqual(s.category, "unclassified")


if __name__ == "__main__":
    unittest.main()
