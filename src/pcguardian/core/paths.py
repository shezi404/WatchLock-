"""Filesystem locations and helpers for launching PC Guardian itself."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "PCGuardian"
EXE_NAME = "PCGuardian.exe"


def app_data_dir() -> Path:
    """Per-user data directory (config, database, logs). Override with PCGUARDIAN_HOME."""
    override = os.environ.get("PCGUARDIAN_HOME")
    if override:
        path = Path(override)
    elif os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        path = Path(base) / APP_DIR_NAME
    else:  # development / CI on non-Windows only
        path = Path.home() / ".pcguardian"
    path.mkdir(parents=True, exist_ok=True)
    return path


def config_path() -> Path:
    return app_data_dir() / "config.json"


def db_path() -> Path:
    return app_data_dir() / "events.db"


def log_dir() -> Path:
    path = app_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def auth_state_path() -> Path:
    return app_data_dir() / "auth_state.json"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def self_command(*args: str) -> list[str]:
    """Command line that starts another PC Guardian process (installed exe or dev run)."""
    if is_frozen():
        return [sys.executable, *args]
    return [sys.executable, "-m", "pcguardian", *args]


def install_dir() -> Path | None:
    return Path(sys.executable).parent if is_frozen() else None
