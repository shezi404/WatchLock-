"""Restrict the evidence folder to the owner account (plus SYSTEM and Administrators).

This keeps ordinary other user accounts out. It does NOT stop an administrator or
someone with unrestricted physical access - that is documented in docs/SECURITY.md.
"""
from __future__ import annotations

import csv
import io
import os

from ..core.proc import run_hidden
from . import evidence


def current_user_sid() -> str | None:
    try:
        out = run_hidden(["whoami", "/user", "/fo", "csv", "/nh"], timeout=15).stdout
        row = next(csv.reader(io.StringIO(out.strip())))
        sid = row[1].strip()
        return sid if sid.startswith("S-1-") else None
    except Exception:
        return None


def restrict_to_owner(folder: str) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Folder permissions are only configured on Windows."
    sid = current_user_sid()
    if not sid:
        return False, "Could not determine your Windows account; folder permissions were left unchanged."
    try:
        grant = run_hidden(["icacls", folder, "/grant:r",
                            f"*{sid}:(OI)(CI)F", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"])
        if grant.returncode != 0:
            return False, "Windows refused to change folder permissions (left unchanged)."
        cut = run_hidden(["icacls", folder, "/inheritance:r"])
        ok, _ = evidence.validate_folder(folder)
        if cut.returncode != 0 or not ok:
            run_hidden(["icacls", folder, "/inheritance:e"])  # undo so the owner is never locked out
            return False, "Permission change was undone because it could not be verified."
        return True, "Folder is restricted to your account, SYSTEM and Administrators."
    except Exception as exc:  # pragma: no cover - Windows only
        return False, f"Could not change folder permissions: {exc}"
