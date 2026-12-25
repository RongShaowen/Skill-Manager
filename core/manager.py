"""Skill file operations: delete (recoverable), open directory, sync."""

import json
import os
import platform
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from utils.paths import HOME
from utils.logger import get_logger
from utils.security import audit_path_safe, is_safe_filename, sanitize_path

_log = get_logger("manager")

# ── Delete: read-only enforcement + recoverable trash (FR-09) ──
# Read-only is enforced here in core, not only by hiding UI buttons.
# P1 migrates the criterion to harness registry `writable`
# (ROADMAP P1-1/P1-2); until then source name + builtin path
# prefixes are the authority.
READONLY_SOURCES = frozenset({"builtin", "compose"})
_READONLY_ROOTS = (
    os.path.join(HOME, ".local", "share", "mimocode", "builtin_skills"),
    os.path.join(HOME, ".local", "share", "mimocode", "compose"),
)

TRASH_DIR = os.path.join(HOME, ".skill_manager", "trash")
TRASH_MANIFEST = os.path.join(TRASH_DIR, "trash_manifest.json")
TRASH_RETENTION_DAYS = 30


def _is_readonly_path(skill_path: str, source: str | None) -> bool:
    if source in READONLY_SOURCES:
        return True
    normalized = os.path.normpath(os.path.abspath(skill_path))
    for root in _READONLY_ROOTS:
        root = os.path.normpath(root)
        if normalized == root or normalized.startswith(root + os.sep):
            return True
    return False


def _load_manifest() -> list[dict]:
    try:
        with open(TRASH_MANIFEST, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def _save_manifest(entries: list[dict]) -> None:
    os.makedirs(TRASH_DIR, exist_ok=True)
    tmp = TRASH_MANIFEST + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    os.replace(tmp, TRASH_MANIFEST)


def _prune_trash(now: datetime) -> None:
    """Drop trash entries older than the retention window.

    Only paths recorded in our own manifest and located inside
    TRASH_DIR are removed; anything else is left untouched.
    """
    entries = _load_manifest()
    if not entries:
        return
    cutoff = now - timedelta(days=TRASH_RETENTION_DAYS)
    kept: list[dict] = []
    trash_root = os.path.realpath(TRASH_DIR)
    for entry in entries:
        try:
            deleted_at = datetime.fromisoformat(entry["deleted_at"])
        except (KeyError, ValueError):
            kept.append(entry)
            continue
        trash_path = entry.get("trash_path", "")
        inside = os.path.realpath(trash_path).startswith(trash_root + os.sep)
        if deleted_at < cutoff and inside and os.path.isdir(trash_path):
            shutil.rmtree(trash_path, ignore_errors=True)
            _log.info("Pruned expired trash entry %s", trash_path)
        elif deleted_at < cutoff and inside and not os.path.exists(trash_path):
            continue  # already gone; drop the stale record
        else:
            kept.append(entry)
    if len(kept) != len(entries):
        _save_manifest(kept)


def delete_skill(skill_path: str, source: str | None = None) -> bool:
    """Move a skill directory to the recoverable trash area.

    Returns True on success. Built-in/compose skills are refused
    here in core even if a caller bypasses the UI. The skill is
    moved (never permanently deleted) to
    ``~/.skill_manager/trash/<timestamp>__<name>`` and recorded in
    ``trash_manifest.json`` so it can be restored manually;
    entries older than 30 days are pruned on the next delete.
    """
    skill_path = os.path.normpath(skill_path)
    if not os.path.isdir(skill_path):
        return False
    if _is_readonly_path(skill_path, source):
        _log.warning("Refused to delete read-only skill %s (source=%s)",
                     skill_path, source)
        return False
    skill_name = os.path.basename(skill_path)
    if not is_safe_filename(skill_name):
        _log.error("Refused to delete skill with unsafe name %r", skill_name)
        return False
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S")
    try:
        os.makedirs(TRASH_DIR, exist_ok=True)
        dest = sanitize_path(TRASH_DIR, f"{stamp}__{skill_name}")
        suffix = 1
        while os.path.exists(dest):
            suffix += 1
            dest = sanitize_path(TRASH_DIR, f"{stamp}__{skill_name}-{suffix}")
        shutil.move(skill_path, dest)
    except Exception as e:
        _log.error("Failed to move %s to trash: %s", skill_path, e)
        return False
    entries = _load_manifest()
    entries.append({
        "name": skill_name,
        "original_path": skill_path,
        "trash_path": dest,
        "deleted_at": now.isoformat(),
    })
    try:
        _save_manifest(entries)
        _prune_trash(now)
    except Exception as e:
        # The move already succeeded; a manifest failure must not
        # report the delete as failed, but it is logged loudly
        # because restore bookkeeping is incomplete.
        _log.error("Skill moved to %s but manifest update failed: %s",
                   dest, e)
    return True


# ── Open directory ─────────────────────────────────────────
def open_skill_dir(skill_path: str) -> bool:
    """Open the skill directory in the system file explorer."""
    if not os.path.isdir(skill_path):
        return False
    try:
        system = platform.system()
        if system == "Windows":
            os.startfile(skill_path)
        elif system == "Darwin":
            subprocess.Popen(["open", skill_path])
        else:
            subprocess.Popen(["xdg-open", skill_path])
        return True
    except Exception as e:
        _log.error("Failed to open dir %s: %s", skill_path, e)
        return False


# ── Sync targets ───────────────────────────────────────────
SYNC_TARGETS = {
    "claude": os.path.join(HOME, ".claude", "skills"),
    "agent": os.path.join(HOME, ".agents", "skills"),
    "user": os.path.join(HOME, ".mimocode", "skills"),
}


def sync_skill(skill_path: str, target: str) -> str:
    """Copy a skill to another platform directory (atomic).

    Uses a temporary directory so that a failure mid-copy never
    destroys the existing target data.

    Returns
    -------
    str
        The destination path.

    Raises
    ------
    ValueError
        If *target* is not a recognised key.
    OSError
        On file-system errors.
    """
    if target not in SYNC_TARGETS:
        raise ValueError(f"Unknown target: {target}")

    skill_path = os.path.normpath(skill_path)
    if not os.path.isdir(skill_path):
        raise FileNotFoundError(f"Skill directory not found: {skill_path}")
    # P2 audit call point (reserved, minimal check only; see
    # utils.security.audit_path_safe). Sync is a local copy between
    # harness directories, never a remote fetch (ADR 0001).
    if not audit_path_safe(skill_path):
        raise ValueError(f"Unsafe skill path: {skill_path}")

    skill_name = os.path.basename(skill_path)
    if not is_safe_filename(skill_name):
        raise ValueError(f"Unsafe skill name: {skill_name!r}")
    # Reject any destination that would escape the target root,
    # including via a symlinked target directory.
    dest_dir = sanitize_path(SYNC_TARGETS[target], skill_name)
    tmp_dir = dest_dir + ".tmp"

    try:
        # Clean up any leftover temp from a previous failed attempt
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir)

        # Copy source → temp
        shutil.copytree(skill_path, tmp_dir)

        # Atomic replace: temp → dest
        if os.path.exists(dest_dir):
            # On Windows, os.replace cannot replace a directory
            _replace_dir(tmp_dir, dest_dir)
        else:
            os.replace(tmp_dir, dest_dir)

        return dest_dir
    except Exception:
        # Best-effort cleanup on failure
        if os.path.exists(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)
        raise


def _replace_dir(src: str, dst: str) -> None:
    """Replace directory *dst* with *src* in a cross-platform way."""
    if platform.system() == "Windows":
        # os.replace works for files; for directories, swap names
        backup = dst + ".bak"
        if os.path.exists(backup):
            shutil.rmtree(backup)
        os.replace(dst, backup)
        os.replace(src, dst)
        shutil.rmtree(backup, ignore_errors=True)
    else:
        os.replace(src, dst)


def get_sync_targets(skill_path: str) -> list[str]:
    """Return list of target keys where this skill can be synced."""
    normalized = os.path.normpath(skill_path)
    current_source = None
    for key, base in SYNC_TARGETS.items():
        base = os.path.normpath(base)
        if normalized == base or normalized.startswith(base + os.sep):
            current_source = key
            break
    return [k for k in SYNC_TARGETS if k != current_source]
