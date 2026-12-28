"""Harness registry data layer tests (P1-1, C2)."""

import os
import tempfile
import unittest
from pathlib import Path

from core.harness_registry import (
    RegistryError, invocation_text, load_registry, parse_registry,
    resolve_attribution,
)

HOME = "/home/tester"


def minimal_entry(**overrides):
    entry = {
        "id": "demo",
        "label_key": "harness.demo",
        "kind": "cli",
        "origin_scope": "installed",
        "roots": [{"scope": "user", "pattern": "~/.demo/skills/*"}],
        "evidence": "verified",
        "evidence_ref": "demo official docs",
        "writable": True,
        "sync_target": False,
        "invocation_style": "slash",
    }
    entry.update(overrides)
    return entry


class RegistrySchemaTest(unittest.TestCase):
    def test_shipped_registry_loads_and_validates(self):
        registry = load_registry()
        self.assertEqual(registry.version, 1)
        self.assertGreaterEqual(len(registry.harnesses), 14)

    def test_verified_requires_evidence_ref(self):
        with self.assertRaises(RegistryError):
            parse_registry({"version": 1, "harnesses": [
                minimal_entry(evidence_ref="  ")]})

    def test_speculative_paths_stay_inferred(self):
        registry = load_registry()
        for harness_id in ("github_copilot", "mcp_generic",
                           "continue_dev", "aider"):
            self.assertEqual(
                registry.get(harness_id).evidence, "inferred", harness_id)

    def test_bad_enums_and_duplicates_rejected(self):
        with self.assertRaises(RegistryError):
            parse_registry({"version": 1, "harnesses": [
                minimal_entry(invocation_style="telepathy")]})
        with self.assertRaises(RegistryError):
            parse_registry({"version": 1, "harnesses": [
                minimal_entry(), minimal_entry()]})
        with self.assertRaises(RegistryError):
            parse_registry({"version": 2, "harnesses": [minimal_entry()]})

    def test_project_root_must_use_placeholder(self):
        with self.assertRaises(RegistryError):
            parse_registry({"version": 1, "harnesses": [minimal_entry(
                roots=[{"scope": "project",
                        "pattern": "~/.demo/skills/*"}])]})


class AttributionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def resolve(self, path, **kw):
        return resolve_attribution(self.registry, path, home=HOME, **kw)

    def test_claude_user_skill(self):
        attr = self.resolve(f"{HOME}/.claude/skills/my-skill")
        self.assertEqual(attr.harness_id, "claude_code")
        self.assertEqual(attr.callable_by, ("claude_code",))
        self.assertEqual(attr.scope, "user")
        self.assertEqual(attr.evidence, "verified")
        self.assertEqual(attr.origin_scope, "installed")
        self.assertTrue(attr.writable)
        self.assertEqual(attr.invocation_style, "slash")

    def test_builtin_is_bundled_and_readonly(self):
        attr = self.resolve(
            f"{HOME}/.local/share/mimocode/builtin_skills/pack/skills/core")
        self.assertEqual(attr.harness_id, "mimocode_builtin")
        self.assertEqual(attr.origin_scope, "bundled")
        self.assertFalse(attr.writable)

    def test_shared_dir_origin_scope(self):
        attr = self.resolve(f"{HOME}/.agents/skills/shared-skill")
        self.assertEqual(attr.harness_id, "agents_shared")
        self.assertEqual(attr.origin_scope, "shared")

    def test_unknown_path_is_explicit_unknown(self):
        attr = self.resolve("/opt/somewhere/else/my-skill")
        self.assertEqual(attr.harness_id, "unknown")
        self.assertEqual(attr.callable_by, ("unknown",))
        self.assertEqual(attr.evidence, "unknown")
        self.assertFalse(attr.writable)

    def test_project_scope_expansion(self):
        path = "/work/proj/.claude/skills/proj-skill"
        self.assertEqual(self.resolve(path).harness_id, "unknown")
        attr = self.resolve(path, project_roots=("/work/proj",))
        self.assertEqual(attr.harness_id, "claude_code")
        self.assertEqual(attr.scope, "project")

    def test_symlink_makes_skill_callable_by_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            real = home / ".claude" / "skills" / "linked"
            real.mkdir(parents=True)
            link_parent = home / ".codex" / "skills"
            link_parent.mkdir(parents=True)
            try:
                os.symlink(real, link_parent / "linked",
                           target_is_directory=True)
            except OSError:
                self.skipTest("symlink not permitted in this environment")
            attr = resolve_attribution(
                self.registry, str(link_parent / "linked"), home=str(home))
            self.assertEqual(set(attr.callable_by),
                             {"claude_code", "codex"})

    def test_legacy_source_bridge(self):
        self.assertEqual(
            self.registry.by_legacy_source("claude").id, "claude_code")
        self.assertEqual(
            self.registry.by_legacy_source("builtin").id,
            "mimocode_builtin")
        self.assertIsNone(self.registry.by_legacy_source("discovered"))

    def test_sync_targets_match_current_behavior(self):
        self.assertEqual(
            {h.id for h in self.registry.sync_targets()},
            {"mimocode_user", "claude_code", "agents_shared"})

    def test_invocation_text_generated_not_fabricated(self):
        reg = self.registry
        self.assertEqual(
            invocation_text(reg.get("claude_code"), "pdf"), "/pdf")
        self.assertEqual(
            invocation_text(reg.get("codex"), "pdf"), "$pdf")
        self.assertEqual(
            invocation_text(reg.get("agents_shared"), "pdf"), "pdf")
        self.assertIsNone(invocation_text(reg.get("cursor"), "pdf"))


if __name__ == "__main__":
    unittest.main()
