"""Harness registry: C2 attribution data layer (P1-1).

Single source of truth is ``data/harnesses.yaml`` (schema and rules
in docs/redesign/ROADMAP.md section 1.2). This module loads and
validates it and resolves a skill path to an attribution:
which harness it is registered in, who can call it, and how.

No UI code lives here. SkillInfo v2 migration (P1-2) consumes
``resolve_attribution``; until then the scanner keeps its legacy
``source``/``category`` fields untouched.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from utils.logger import get_logger

_log = get_logger("harness_registry")

EVIDENCE_LEVELS = ("verified", "inferred", "unknown")
INVOCATION_STYLES = ("slash", "mention", "natural_language", "none")
ORIGIN_SCOPES = ("shared", "bundled", "installed")
SCOPES = ("user", "project", "global")
REQUIRED_FIELDS = (
    "id", "label_key", "kind", "origin_scope", "roots",
    "evidence", "evidence_ref", "writable", "sync_target",
    "invocation_style",
)

UNKNOWN_HARNESS_ID = "unknown"


class RegistryError(ValueError):
    """Raised when harnesses.yaml fails schema/evidence validation."""


@dataclass(frozen=True)
class HarnessRoot:
    scope: str
    pattern: str


@dataclass(frozen=True)
class Harness:
    id: str
    label_key: str
    kind: str
    origin_scope: str
    roots: tuple[HarnessRoot, ...]
    evidence: str
    evidence_ref: str
    writable: bool
    sync_target: bool
    invocation_style: str
    legacy_source: str = ""


@dataclass(frozen=True)
class Attribution:
    """Resolved C2 conclusion for one skill path. Never empty:
    unresolvable paths get harness_id="unknown" explicitly."""

    harness_id: str
    callable_by: tuple[str, ...]
    scope: str  # user | project | global | unknown
    evidence: str  # verified | inferred | unknown
    origin_scope: str  # shared | bundled | installed | unknown
    writable: bool
    invocation_style: str


UNKNOWN_ATTRIBUTION = Attribution(
    harness_id=UNKNOWN_HARNESS_ID,
    callable_by=(UNKNOWN_HARNESS_ID,),
    scope="unknown",
    evidence="unknown",
    origin_scope="unknown",
    writable=False,
    invocation_style="none",
)


@dataclass
class HarnessRegistry:
    version: int
    harnesses: tuple[Harness, ...]
    _by_id: dict[str, Harness] = field(default_factory=dict, repr=False)
    _by_legacy_source: dict[str, Harness] = field(
        default_factory=dict, repr=False)

    def __post_init__(self):
        self._by_id = {h.id: h for h in self.harnesses}
        self._by_legacy_source = {
            h.legacy_source: h for h in self.harnesses if h.legacy_source
        }

    def get(self, harness_id: str) -> Harness | None:
        return self._by_id.get(harness_id)

    def by_legacy_source(self, source: str) -> Harness | None:
        """Bridge from the scanner's legacy ``source`` names (P1-2)."""
        return self._by_legacy_source.get(source)

    def sync_targets(self) -> tuple[Harness, ...]:
        return tuple(h for h in self.harnesses if h.sync_target)


def _registry_candidates() -> list[Path]:
    """Where harnesses.yaml may live: source tree or PyInstaller bundle."""
    candidates = [Path(__file__).resolve().parent.parent
                  / "data" / "harnesses.yaml"]
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        candidates.append(Path(bundle) / "data" / "harnesses.yaml")
    return candidates


def load_registry(path: str | Path | None = None) -> HarnessRegistry:
    """Load and validate the registry. Raises RegistryError on any
    schema or evidence violation so CI fails instead of shipping
    an unverifiable attribution claim."""
    if path is None:
        for candidate in _registry_candidates():
            if candidate.is_file():
                path = candidate
                break
        else:
            raise RegistryError(
                "harnesses.yaml not found in: "
                + ", ".join(str(c) for c in _registry_candidates()))
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return parse_registry(raw)


def parse_registry(raw: object) -> HarnessRegistry:
    if not isinstance(raw, dict):
        raise RegistryError("registry root must be a mapping")
    version = raw.get("version")
    if version != 1:
        raise RegistryError(f"unsupported registry version: {version!r}")
    entries = raw.get("harnesses")
    if not isinstance(entries, list) or not entries:
        raise RegistryError("registry must define a non-empty harnesses list")

    harnesses: list[Harness] = []
    seen_ids: set[str] = set()
    seen_legacy: set[str] = set()
    for entry in entries:
        harness = _parse_harness(entry)
        if harness.id in seen_ids:
            raise RegistryError(f"duplicate harness id: {harness.id}")
        seen_ids.add(harness.id)
        if harness.legacy_source:
            if harness.legacy_source in seen_legacy:
                raise RegistryError(
                    f"duplicate legacy_source: {harness.legacy_source}")
            seen_legacy.add(harness.legacy_source)
        harnesses.append(harness)
    return HarnessRegistry(version=version, harnesses=tuple(harnesses))


def _parse_harness(entry: object) -> Harness:
    if not isinstance(entry, dict):
        raise RegistryError(f"harness entry must be a mapping: {entry!r}")
    missing = [f for f in REQUIRED_FIELDS if f not in entry]
    if missing:
        raise RegistryError(
            f"harness {entry.get('id', '?')!r} missing fields: {missing}")
    harness_id = entry["id"]
    if not isinstance(harness_id, str) or not harness_id:
        raise RegistryError(f"invalid harness id: {harness_id!r}")
    if entry["evidence"] not in EVIDENCE_LEVELS:
        raise RegistryError(
            f"{harness_id}: evidence must be one of {EVIDENCE_LEVELS}")
    if entry["evidence"] == "verified" and not str(
            entry["evidence_ref"]).strip():
        raise RegistryError(
            f"{harness_id}: verified evidence requires evidence_ref")
    if entry["invocation_style"] not in INVOCATION_STYLES:
        raise RegistryError(
            f"{harness_id}: invocation_style must be one of "
            f"{INVOCATION_STYLES}")
    if entry["origin_scope"] not in ORIGIN_SCOPES:
        raise RegistryError(
            f"{harness_id}: origin_scope must be one of {ORIGIN_SCOPES}")
    for flag in ("writable", "sync_target"):
        if not isinstance(entry[flag], bool):
            raise RegistryError(f"{harness_id}: {flag} must be a boolean")
    roots_raw = entry["roots"]
    if not isinstance(roots_raw, list) or not roots_raw:
        raise RegistryError(f"{harness_id}: roots must be a non-empty list")
    roots = []
    for root in roots_raw:
        if not isinstance(root, dict) or "scope" not in root \
                or "pattern" not in root:
            raise RegistryError(
                f"{harness_id}: each root needs scope and pattern")
        if root["scope"] not in SCOPES:
            raise RegistryError(
                f"{harness_id}: scope must be one of {SCOPES}")
        pattern = str(root["pattern"])
        if root["scope"] == "project" and "{project}" not in pattern:
            raise RegistryError(
                f"{harness_id}: project root pattern must contain "
                f"{{project}}: {pattern}")
        roots.append(HarnessRoot(scope=root["scope"], pattern=pattern))
    return Harness(
        id=harness_id,
        label_key=str(entry["label_key"]),
        kind=str(entry["kind"]),
        origin_scope=entry["origin_scope"],
        roots=tuple(roots),
        evidence=entry["evidence"],
        evidence_ref=str(entry["evidence_ref"]),
        writable=entry["writable"],
        sync_target=entry["sync_target"],
        invocation_style=entry["invocation_style"],
        legacy_source=str(entry.get("legacy_source", "")),
    )


def _pattern_regex(pattern: str, home: str,
                   project_roots: tuple[str, ...]) -> list[re.Pattern]:
    """Compile a root pattern to regexes. ``*`` matches one path
    segment; ``{project}`` expands over registered project roots
    (no project roots -> project patterns match nothing)."""
    if pattern.startswith("~/"):
        bases = [os.path.join(home, pattern[2:])]
    elif "{project}" in pattern:
        bases = [pattern.replace("{project}", root.rstrip("/\\"))
                 for root in project_roots]
    else:
        bases = [pattern]
    regexes = []
    for base in bases:
        normalized = base.replace("\\", "/")
        parts = [re.escape(seg) if seg != "*" else "[^/]+"
                 for seg in normalized.split("/")]
        regexes.append(re.compile("^" + "/".join(parts) + "$",
                                  re.IGNORECASE))
    return regexes


def _normalize(path: str) -> str:
    normalized = os.path.normpath(path).replace("\\", "/")
    # Windows realpath may return an extended-length \\?\ prefix.
    if normalized.startswith("//?/"):
        normalized = normalized[4:]
    return normalized


def resolve_attribution(
    registry: HarnessRegistry,
    skill_path: str,
    home: str | None = None,
    project_roots: tuple[str, ...] = (),
) -> Attribution:
    """Resolve which harness(es) can call the skill at ``skill_path``.

    Matches both the path as given and its realpath, so a skill
    symlinked into another harness directory is callable by both
    (P1-3). The primary harness is the first registry match for the
    path as given; callable_by preserves registry order.
    """
    home = home or os.path.expanduser("~")
    candidates = {_normalize(skill_path),
                  _normalize(os.path.realpath(skill_path))}
    # Windows may spell home with an 8.3 short name in one place
    # and the long name in another; match patterns under both.
    homes = {home, os.path.realpath(home)}
    matches: list[tuple[Harness, str]] = []  # (harness, scope)
    for harness in registry.harnesses:
        for root in harness.roots:
            regexes = [rx for h in homes
                       for rx in _pattern_regex(root.pattern, h,
                                                project_roots)]
            if any(rx.match(c) for rx in regexes for c in candidates):
                matches.append((harness, root.scope))
                break
    if not matches:
        return UNKNOWN_ATTRIBUTION
    primary, scope = matches[0]
    return Attribution(
        harness_id=primary.id,
        callable_by=tuple(h.id for h, _ in matches),
        scope=scope,
        evidence=primary.evidence,
        origin_scope=primary.origin_scope,
        writable=primary.writable,
        invocation_style=primary.invocation_style,
    )


def invocation_text(harness: Harness, skill_name: str) -> str | None:
    """Copyable invocation text generated from invocation_style.
    Returns None when the harness has no direct invocation entry;
    the UI then shows availability only, never a fabricated command."""
    if harness.invocation_style == "slash":
        return f"/{skill_name}"
    if harness.invocation_style == "mention":
        return f"${skill_name}"
    if harness.invocation_style == "natural_language":
        return skill_name
    return None
