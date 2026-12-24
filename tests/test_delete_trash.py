"""Recoverable delete + core read-only enforcement (FR-09)."""

import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from core import manager


class DeleteSkillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.skills = root / "skills"
        self.trash = root / "trash"
        self.skills.mkdir()
        patcher = mock.patch.multiple(
            manager,
            TRASH_DIR=str(self.trash),
            TRASH_MANIFEST=str(self.trash / "trash_manifest.json"),
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def make_skill(self, name="my-skill", parent=None):
        skill = (parent or self.skills) / name
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("# hi\n", encoding="utf-8")
        return skill

    def test_delete_moves_to_trash_with_manifest(self):
        skill = self.make_skill()
        self.assertTrue(manager.delete_skill(str(skill), source="user"))
        self.assertFalse(skill.exists())
        entries = json.loads(
            (self.trash / "trash_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["name"], "my-skill")
        self.assertEqual(entry["original_path"], str(skill))
        self.assertTrue((Path(entry["trash_path"]) / "SKILL.md").is_file())

    def test_readonly_source_refused_in_core(self):
        for source in ("builtin", "compose"):
            skill = self.make_skill(name=f"s-{source}")
            self.assertFalse(manager.delete_skill(str(skill), source=source))
            self.assertTrue(skill.exists())

    def test_readonly_path_refused_without_source(self):
        builtin_root = (Path(manager.HOME) / ".local" / "share"
                        / "mimocode" / "builtin_skills")
        fake = str(builtin_root / "pack" / "skills" / "core-skill")
        self.assertTrue(manager._is_readonly_path(fake, None))
        self.assertTrue(manager._is_readonly_path(fake, "user"))

    def test_missing_skill_returns_false(self):
        self.assertFalse(
            manager.delete_skill(str(self.skills / "nope"), source="user"))

    def test_same_name_twice_gets_distinct_trash_dirs(self):
        first = self.make_skill()
        self.assertTrue(manager.delete_skill(str(first), source="user"))
        second = self.make_skill()
        self.assertTrue(manager.delete_skill(str(second), source="user"))
        entries = json.loads(
            (self.trash / "trash_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(entries), 2)
        self.assertNotEqual(entries[0]["trash_path"],
                            entries[1]["trash_path"])

    def test_expired_trash_pruned_on_next_delete(self):
        old = self.make_skill(name="old-skill")
        self.assertTrue(manager.delete_skill(str(old), source="user"))
        manifest = self.trash / "trash_manifest.json"
        entries = json.loads(manifest.read_text(encoding="utf-8"))
        entries[0]["deleted_at"] = (
            datetime.now(timezone.utc) - timedelta(days=31)).isoformat()
        manifest.write_text(json.dumps(entries), encoding="utf-8")
        old_trash = Path(entries[0]["trash_path"])
        self.assertTrue(old_trash.exists())

        new = self.make_skill(name="new-skill")
        self.assertTrue(manager.delete_skill(str(new), source="user"))
        self.assertFalse(old_trash.exists())
        entries = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual([e["name"] for e in entries], ["new-skill"])


if __name__ == "__main__":
    unittest.main()
