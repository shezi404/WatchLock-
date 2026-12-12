"""The checks and actions behind the wizard's INSTALL NOW button (no terminal needed)."""
from __future__ import annotations

import os
import struct
import sys
from dataclasses import dataclass
from typing import Callable

from ..core import config, paths
from ..storage import acl, evidence
from . import task_scheduler


@dataclass
class StepResult:
    name: str
    ok: bool
    message: str
    fatal: bool = True


def check_system() -> StepResult:
    if os.name != "nt":
        return StepResult("Windows check", False, "PC Guardian only runs on Windows 10 or 11.")
    if struct.calcsize("P") != 8:
        return StepResult("Windows check", False, "A 64-bit version of Windows is required.")
    build = sys.getwindowsversion().build
    if build < 10240:
        return StepResult("Windows check", False, "Windows 10 or newer is required.")
    return StepResult("Windows check", True, f"Windows 10/11 64-bit detected (build {build}).")


def check_camera() -> StepResult:
    try:
        from ..camera.detect import list_cameras
        cams = list_cameras()
    except Exception as exc:
        return StepResult("Camera check", False, f"Camera library problem: {exc}", fatal=False)
    if cams:
        return StepResult("Camera check", True, f"{len(cams)} camera(s) detected.", fatal=False)
    return StepResult("Camera check", False,
                      "No camera detected. You can continue, but photos will only be taken once a camera "
                      "is connected and allowed in Windows Settings > Privacy > Camera.", fatal=False)


def prepare_folder(folder: str) -> StepResult:
    ok, msg = evidence.validate_folder(folder)
    if not ok:
        return StepResult("Evidence folder", False, msg)
    acl_ok, acl_msg = acl.restrict_to_owner(folder)
    return StepResult("Evidence folder", True, msg + " " + acl_msg, fatal=False) if acl_ok else \
        StepResult("Evidence folder", True, f"{msg} Note: {acl_msg}", fatal=False)


def register_task() -> StepResult:
    cmd = paths.self_command("--agent")
    ok, msg = task_scheduler.register(cmd[0], cmd[1:])
    return StepResult("Background task", ok, msg)


def self_check() -> StepResult:
    try:
        from ..storage.db import EventDB
        EventDB(paths.db_path())
        cfg = config.load()
        config.save(cfg)
        import cv2  # noqa: F401
        import psutil  # noqa: F401
    except Exception as exc:
        return StepResult("Self-check", False, f"Self-check failed: {exc}")
    return StepResult("Self-check", True, "Settings, records and camera library are working.")


def run_all(folder: str, progress: Callable[[int, int, str, StepResult | None], None]) -> list[StepResult]:
    steps = [("Checking Windows version", check_system), ("Detecting camera", check_camera),
             ("Preparing evidence folder", lambda: prepare_folder(folder)),
             ("Registering background task", register_task), ("Running self-check", self_check)]
    results: list[StepResult] = []
    for i, (label, fn) in enumerate(steps):
        progress(i, len(steps), label, None)
        try:
            res = fn()
        except Exception as exc:
            res = StepResult(label, False, f"Unexpected error: {exc}")
        results.append(res)
        progress(i + 1, len(steps), label, res)
        if not res.ok and res.fatal:
            break
    return results
