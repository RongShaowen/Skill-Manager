"""Path-safety helpers for local skill operations.

This module deliberately contains no URL validation or download
limits: remote skill fetching was removed permanently
(docs/adr/0001-no-remote-skill-fetch.md), so the only remaining
attack surface is local path handling during sync/delete/audit.
"""

import os


def sanitize_path(base: str, user_input: str) -> str:
    """Resolve user_input under base, rejecting path traversal.

    Returns the resolved absolute path. Raises ValueError if the
    result would escape *base* (via ``..``, an absolute path, or a
    symlink pointing outside).
    """
    base = os.path.realpath(base)
    resolved = os.path.realpath(os.path.join(base, user_input))
    if resolved != base and not resolved.startswith(base + os.sep):
        raise ValueError(f"路径穿越检测: {user_input!r} escapes {base!r}")
    return resolved


def is_safe_filename(name: str) -> bool:
    """Check if a string is safe to use as a single directory name."""
    if not name or name in (".", ".."):
        return False
    if name != name.strip() or name.endswith("."):
        return False
    forbidden = set('<>:"/\\|?*\x00')
    return not any(c in forbidden for c in name)


def audit_path_safe(skill_path: str) -> bool:
    """Reserved hook for the P2 skill-content audit (ROADMAP P2-1).

    P0 only guarantees the call point exists and performs the minimal
    local sanity check (existing directory, safe final component).
    It must never fetch anything over the network; the real static
    audit lands in P2.
    """
    if not os.path.isdir(skill_path):
        return False
    return is_safe_filename(os.path.basename(os.path.normpath(skill_path)))
