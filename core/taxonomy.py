"""Capability taxonomy and classification engine (P1-5/6, C3).

Priority, highest first: user override -> frontmatter declaration
-> keyword rules -> unclassified. A rescan never overwrites a user
override; only the user changing or clearing it does. Confidence
and matched keywords are diagnostics for logs/debug only and must
not be shown in the product UI (ROADMAP section 1.4).
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from utils.logger import get_logger

_log = get_logger("taxonomy")

UNCLASSIFIED = "unclassified"
OVERRIDES_SCHEMA_VERSION = 1


class TaxonomyError(ValueError):
    pass


@dataclass(frozen=True)
class Category:
    id: str
    label_key: str
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class Taxonomy:
    version: int
    confidence_threshold: float
    categories: tuple[Category, ...]

    def category_ids(self) -> tuple[str, ...]:
        return tuple(c.id for c in self.categories)

    def has(self, category_id: str) -> bool:
        return category_id in self.category_ids()


@dataclass(frozen=True)
class Classification:
    category: str
    source: str  # user_override | frontmatter | rules | unknown
    confidence: float  # diagnostic only, never shown in UI
    matched: tuple[str, ...] = ()  # diagnostic only


def _taxonomy_candidates() -> list[Path]:
    candidates = [Path(__file__).resolve().parent.parent
                  / "data" / "taxonomy.yaml"]
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        candidates.append(Path(bundle) / "data" / "taxonomy.yaml")
    return candidates


def load_taxonomy(path: str | Path | None = None) -> Taxonomy:
    if path is None:
        for candidate in _taxonomy_candidates():
            if candidate.is_file():
                path = candidate
                break
        else:
            raise TaxonomyError("taxonomy.yaml not found")
    return parse_taxonomy(yaml.safe_load(
        Path(path).read_text(encoding="utf-8")))


def parse_taxonomy(raw: object) -> Taxonomy:
    if not isinstance(raw, dict) or raw.get("version") != 1:
        raise TaxonomyError("unsupported taxonomy version")
    threshold = raw.get("confidence_threshold")
    if not isinstance(threshold, (int, float)) \
            or not 0 < threshold <= 1:
        raise TaxonomyError("confidence_threshold must be in (0, 1]")
    entries = raw.get("categories")
    if not isinstance(entries, list) or not entries:
        raise TaxonomyError("categories must be a non-empty list")
    categories, seen = [], set()
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("id") \
                or not entry.get("label_key"):
            raise TaxonomyError(f"bad category entry: {entry!r}")
        if entry["id"] in seen:
            raise TaxonomyError(f"duplicate category: {entry['id']}")
        seen.add(entry["id"])
        keywords = entry.get("keywords") or []
        categories.append(Category(
            id=str(entry["id"]), label_key=str(entry["label_key"]),
            keywords=tuple(str(k).lower() for k in keywords)))
    if UNCLASSIFIED not in seen:
        raise TaxonomyError("taxonomy must include unclassified")
    return Taxonomy(version=1, confidence_threshold=float(threshold),
                    categories=tuple(categories))


def classify(taxonomy: Taxonomy, name: str, description: str = "",
             frontmatter: dict | None = None,
             override: str | None = None) -> Classification:
    """Classify one skill. Unknown declared categories are ignored
    (fall through) rather than trusted blindly."""
    if override and taxonomy.has(override):
        return Classification(override, "user_override", 1.0)
    declared = _frontmatter_category(taxonomy, frontmatter)
    if declared:
        return Classification(declared, "frontmatter", 1.0)
    return _classify_by_rules(taxonomy, name, description)


def _frontmatter_category(taxonomy: Taxonomy,
                          frontmatter: dict | None) -> str | None:
    if not frontmatter:
        return None
    category = frontmatter.get("category")
    if isinstance(category, str) and taxonomy.has(category):
        return category
    tags = frontmatter.get("tags")
    if isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and taxonomy.has(tag):
                return tag
    return None


def _classify_by_rules(taxonomy: Taxonomy, name: str,
                       description: str) -> Classification:
    name_l = name.lower()
    desc_l = description.lower()
    best: tuple[str, float, tuple[str, ...]] | None = None
    for category in taxonomy.categories:
        if category.id == UNCLASSIFIED:
            continue
        matched, score = [], 0.0
        for keyword in category.keywords:
            if keyword in name_l:
                matched.append(keyword)
                score += 0.6
            elif keyword in desc_l:
                matched.append(keyword)
                score += 0.3
        confidence = min(score, 1.0)
        if matched and (best is None or confidence > best[1]):
            best = (category.id, confidence, tuple(matched))
    if best and best[1] >= taxonomy.confidence_threshold:
        return Classification(best[0], "rules", best[1], best[2])
    confidence = best[1] if best else 0.0
    matched = best[2] if best else ()
    _log.debug("unclassified skill %r (best confidence %.2f)",
               name, confidence)
    return Classification(UNCLASSIFIED, "unknown", confidence, matched)


# ── User overrides persistence (P1-6) ──────────────────────────
# Stored outside skill directories; classifying never writes into
# a skill's own files.

def default_overrides_path() -> Path:
    return Path.home() / ".skill_manager" / "overrides.json"


def load_overrides(path: str | Path | None = None) -> dict[str, str]:
    path = Path(path) if path else default_overrides_path()
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        _log.warning("overrides unreadable (%s); ignoring", exc)
        return {}
    if not isinstance(raw, dict) \
            or raw.get("schema_version") != OVERRIDES_SCHEMA_VERSION:
        _log.warning("overrides schema mismatch; ignoring")
        return {}
    overrides = raw.get("category_overrides")
    if not isinstance(overrides, dict):
        return {}
    return {str(k): str(v) for k, v in overrides.items()}


def save_override(skill_key: str, category: str | None,
                  path: str | Path | None = None) -> dict[str, str]:
    """Set (or clear with category=None) one user override.
    Returns the full override map after the change."""
    path = Path(path) if path else default_overrides_path()
    overrides = load_overrides(path)
    if category is None:
        overrides.pop(skill_key, None)
    else:
        overrides[skill_key] = category
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"schema_version": OVERRIDES_SCHEMA_VERSION,
               "category_overrides": overrides}
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    os.replace(tmp, path)
    return overrides
