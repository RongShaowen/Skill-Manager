#!/usr/bin/env python3
"""CI guard: remote skill fetching must never come back (ADR 0001).

Scans Python sources and requirements.txt under the repo root and
fails (exit 1) on any of:

- network client imports (requests / httpx / aiohttp /
  urllib.request / http.client) or urlopen() calls;
- download symbols (download_skill / DownloadDialog / iter_content)
  or ZipFile extraction entry points;
- download/marketplace i18n keys (btn_download, btn_marketplace,
  download_*, marketplace_*);
- network client packages pinned in requirements.txt.

A line may be exempted with a trailing comment of the form
``# no-fetch-exception: <reason>``. At most 3 exemptions are allowed
in total, and none may appear under core/ or ui/ — the product code
itself gets no exceptions.

Usage: python scripts/check_no_fetch.py [--root <dir>]
Exit code 0 = clean, 1 = violations found, 2 = bad invocation.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MAX_EXCEPTIONS = 3
EXCEPTION_RE = re.compile(r"#\s*no-fetch-exception:\s*(\S.*)$")

PY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("network client import", re.compile(
        r"^\s*(?:import|from)\s+(?:requests|httpx|aiohttp|urllib\.request|http\.client)\b")),
    ("urlopen call", re.compile(r"\burlopen\s*\(")),
    ("download symbol", re.compile(r"\b(?:download_skill|DownloadDialog|iter_content)\b")),
    ("ZipFile extraction", re.compile(r"\bZipFile\s*\(")),
    ("download/marketplace i18n key", re.compile(
        r"""["'](?:btn_download|btn_marketplace|download_[a-z_]+|marketplace_[a-z_]+)["']""")),
]

REQ_PATTERN = re.compile(
    r"^\s*(?:requests|httpx|aiohttp|urllib3)\b", re.IGNORECASE)

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules",
             "dist", "build", ".pytest_cache", ".mypy_cache"}


def iter_files(root: Path):
    self_path = Path(__file__).resolve()
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(root).parts):
            continue
        if path.resolve() == self_path:
            continue  # this guard necessarily names the banned symbols
        if path.suffix == ".py" or path.name == "requirements.txt":
            yield path


def check(root: Path) -> tuple[list[str], int]:
    violations: list[str] = []
    exceptions = 0
    for path in iter_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            violations.append(f"{rel}: unreadable ({exc})")
            continue
        for lineno, line in enumerate(lines, 1):
            exc_match = EXCEPTION_RE.search(line)
            if exc_match:
                exceptions += 1
                if rel.startswith(("core/", "ui/")):
                    violations.append(
                        f"{rel}:{lineno}: no-fetch-exception is not allowed "
                        f"in core/ or ui/")
                continue
            if path.name == "requirements.txt":
                if REQ_PATTERN.search(line):
                    violations.append(
                        f"{rel}:{lineno}: network client dependency: "
                        f"{line.strip()}")
                continue
            for label, pattern in PY_PATTERNS:
                if pattern.search(line):
                    violations.append(f"{rel}:{lineno}: {label}: {line.strip()}")
    if exceptions > MAX_EXCEPTIONS:
        violations.append(
            f"too many no-fetch-exception comments: {exceptions} "
            f"> {MAX_EXCEPTIONS}")
    return violations, exceptions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository root to scan (default: parent of scripts/)")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"check_no_fetch: root is not a directory: {root}",
              file=sys.stderr)
        return 2
    violations, exceptions = check(root)
    if violations:
        print("check_no_fetch: FAILED — remote-fetch surface detected "
              "(see docs/adr/0001-no-remote-skill-fetch.md):")
        for v in violations:
            print(f"  {v}")
        return 1
    print(f"check_no_fetch: OK (0 violations, {exceptions} exception(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
