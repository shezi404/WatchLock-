"""JSON configuration with atomic saves and safe defaults."""
from __future__ import annotations

import copy
import json
import logging
import os
import tempfile
from pathlib import Path

from . import paths

log = logging.getLogger("pcguardian.config")

DEFAULT_SHORTCUT = "CTRL + SHIFT + ALT + V"

DEFAULTS: dict = {
    "version": 1,
    "setup_complete": False,
    "evidence_dir": "",
    "shortcut": DEFAULT_SHORTCUT,
    "owner_auth": None,            # {"algo","n","r","p","salt","hash"}
    "paused": False,
    "capture_on_logon": True,
    "capture_on_unlock": True,
    "capture_on_resume": True,
    "show_notice": True,
    "notice_seconds": 8,
    "cooldown_seconds": 30,
    "jpeg_quality": 90,
    "camera_index": None,          # None = automatic
    "min_free_mb": 200,
    "retention_mode": "off",       # "off" | "days" | "count"
    "retention_days": 90,
    "retention_max_photos": 1000,
    "banner_applied": False,
}


def _merge(defaults: dict, data: dict) -> dict:
    out = copy.deepcopy(defaults)
    for key, value in data.items():
        out[key] = value
    return out


def load(path: Path | None = None) -> dict:
    path = Path(path) if path else paths.config_path()
    if not path.exists():
        return copy.deepcopy(DEFAULTS)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("config root must be an object")
        return _merge(DEFAULTS, data)
    except (OSError, ValueError) as exc:
        log.error("Config unreadable (%s); keeping a backup and using defaults", exc)
        try:
            os.replace(path, path.with_suffix(".corrupt"))
        except OSError:
            pass
        return copy.deepcopy(DEFAULTS)


def save(cfg: dict, path: Path | None = None) -> None:
    """Atomic write: temp file in the same folder, then replace."""
    path = Path(path) if path else paths.config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="config.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2, sort_keys=True)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def mtime(path: Path | None = None) -> float:
    path = Path(path) if path else paths.config_path()
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0
