"""Path-safety wiring tests for sync (PRD-P0 FR-02)."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from core import manager
from utils.security import audit_path_safe, is_safe_filename, sanitize_path


class SecurityHelpersTest(unittest.TestCase):
    def test_sanitize_path_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as base:
            self.assertEqual(
                sanitize_path(base, "my-skill"),
                os.path.realpath(os.path.join(base, "my-skill")))
            for evil in ("../evil", "..", "a/../../evil",
                         os.path.join(os.sep, "etc", "evil")):
                with self.assertRaises(ValueError, msg=evil):
                    sanitize_path(base, evil)

    def test_is_safe_filename(self):
        for good in ("my-skill", "skill_v2", "技能"):
            self.assertTrue(is_safe_filename(good), good)
        for bad in ("", ".", "..", "a/b", "a\\b", "a:b", " name", "name."):
            self.assertFalse(is_safe_filename(bad), bad)

    def test_audit_path_safe_hook(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "my-skill"
            skill.mkdir()
            self.assertTrue(audit_path_safe(str(skill)))
            self.assertFalse(audit_path_safe(str(Path(tmp) / "missing")))


class SyncSkillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.src = root / "src" / "my-skill"
        self.src.mkdir(parents=True)
        (self.src / "SKILL.md").write_text("# hi\n", encoding="utf-8")
        self.target_root = root / "claude" / "skills"
        self.target_root.mkdir(parents=True)
        patcher = mock.patch.dict(
            manager.SYNC_TARGETS, {"claude": str(self.target_root)},
            clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_sync_copies_into_target(self):
        dest = manager.sync_skill(str(self.src), "claude")
        # Compare resolved paths: sync_skill returns a realpath,
        # which on Windows expands 8.3 short names (RUNNER~1 ->
        # runneradmin) that tempfile paths may still contain.
        self.assertEqual(
            os.path.realpath(dest),
            os.path.realpath(self.target_root / "my-skill"))
        self.assertTrue((Path(dest) / "SKILL.md").is_file())

    def test_sync_rejects_missing_source(self):
        with self.assertRaises(FileNotFoundError):
            manager.sync_skill(str(self.src.parent / "nope"), "claude")

    def test_sync_rejects_root_path(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            manager.sync_skill(os.sep, "claude")

    def test_sync_unknown_target(self):
        with self.assertRaises(ValueError):
            manager.sync_skill(str(self.src), "nowhere")

    def test_get_sync_targets_no_prefix_false_positive(self):
        sibling = str(self.target_root) + "-evil" + os.sep + "my-skill"
        # A sibling directory sharing the target's name prefix is not
        # inside the target, so "claude" must remain a sync target.
        self.assertIn("claude", manager.get_sync_targets(sibling))
        inside = str(self.target_root / "my-skill")
        self.assertNotIn("claude", manager.get_sync_targets(inside))


if __name__ == "__main__":
    unittest.main()
