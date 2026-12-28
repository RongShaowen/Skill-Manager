"""Taxonomy classification + overrides tests (P1-5/6, C3)."""

import tempfile
import unittest
from pathlib import Path

from core.taxonomy import (
    TaxonomyError, classify, load_overrides, load_taxonomy,
    parse_taxonomy, save_override,
)


class TaxonomySchemaTest(unittest.TestCase):
    def test_shipped_taxonomy_loads(self):
        taxonomy = load_taxonomy()
        self.assertIn("unclassified", taxonomy.category_ids())
        self.assertEqual(len(taxonomy.categories), 11)

    def test_missing_unclassified_rejected(self):
        with self.assertRaises(TaxonomyError):
            parse_taxonomy({"version": 1, "confidence_threshold": 0.6,
                            "categories": [{"id": "x",
                                            "label_key": "category.x"}]})


class ClassifyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.taxonomy = load_taxonomy()

    def test_user_override_beats_everything_and_survives_rescan(self):
        # Rule would say doc_writing, frontmatter says research,
        # user said presentation: user wins, every rescan.
        for _ in range(2):
            result = classify(
                self.taxonomy, "docx-helper", "write documents",
                frontmatter={"category": "research"},
                override="presentation")
            self.assertEqual(result.category, "presentation")
            self.assertEqual(result.source, "user_override")

    def test_frontmatter_beats_rules(self):
        result = classify(self.taxonomy, "docx-helper", "",
                          frontmatter={"category": "research"})
        self.assertEqual((result.category, result.source),
                         ("research", "frontmatter"))

    def test_frontmatter_tags_fallback(self):
        result = classify(self.taxonomy, "thing", "",
                          frontmatter={"tags": ["unknown-tag", "research"]})
        self.assertEqual(result.category, "research")

    def test_unknown_declared_category_falls_through(self):
        result = classify(self.taxonomy, "docx-helper", "",
                          frontmatter={"category": "not-a-category"})
        self.assertEqual(result.category, "doc_writing")
        self.assertEqual(result.source, "rules")

    def test_rules_name_match(self):
        result = classify(self.taxonomy, "pptx-maker",
                          "build slides and presentation decks")
        self.assertEqual(result.category, "presentation")
        self.assertGreaterEqual(result.confidence, 0.6)

    def test_low_confidence_is_unclassified_not_forced(self):
        result = classify(self.taxonomy, "mystery", "does various things")
        self.assertEqual(result.category, "unclassified")
        self.assertEqual(result.source, "unknown")

    def test_description_only_weak_match_unclassified(self):
        result = classify(self.taxonomy, "helper", "mentions python once")
        self.assertEqual(result.category, "unclassified")


class OverridesPersistenceTest(unittest.TestCase):
    def test_round_trip_and_clear(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "overrides.json"
            self.assertEqual(load_overrides(path), {})
            save_override("claude_code/user/docx", "presentation", path)
            self.assertEqual(load_overrides(path),
                             {"claude_code/user/docx": "presentation"})
            save_override("claude_code/user/docx", None, path)
            self.assertEqual(load_overrides(path), {})

    def test_corrupt_file_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "overrides.json"
            path.write_text("{broken", encoding="utf-8")
            self.assertEqual(load_overrides(path), {})


if __name__ == "__main__":
    unittest.main()
