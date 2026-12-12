"""The background agent: one small user-session process, visible in Task Manager."""
from __future__ import annotations

import logging
import subprocess

from ..core import config, paths
from ..core.proc import SingleInstance, spawn_detached
from ..core.shortcut import ShortcutError, parse
from ..storage.db import EventDB
from . import capture_queue

log = logging.getLogger("pcguardian.agent")


def _show_notice(cfg: dict) -> None:
    spawn_detached(paths.self_command("--notice", "--seconds", str(cfg.get("notice_seconds", 8))))


def run_agent(initial_capture: bool = True) -> int:
    cfg = config.load()
    if not cfg.get("setup_complete"):
        log.info("Setup not complete; agent exiting")
        return 0
    guard = SingleInstance("Local\\PCGuardianAgent")
    if not guard.acquire():
        log.info("Another agent is already running; exiting")
        return 0

    db = EventDB(paths.db_path())
    stale = db.fail_stale_pending()
    if stale:
        log.warning("Marked %d interrupted events as failed", stale)
    coordinator = capture_queue.CaptureCoordinator(config.load, db, notice_fn=_show_notice)
    coordinator.start()

    from .events import EventLoop  # imported late: Windows only

    settings_proc: dict = {"p": None}

    def open_settings():
        p = settings_proc["p"]
        if p is not None and p.poll() is None:
            return
        settings_proc["p"] = subprocess.Popen(paths.self_command("--settings"))

    state = {"shortcut_text": None, "mtime": config.mtime()}

    def apply_shortcut(loop, text, first=False):
        try:
            sc = parse(text)
        except ShortcutError as exc:
            log.error("Configured shortcut invalid: %s", exc)
            return False
        ok = loop.register_hotkey(sc)
        if ok:
            state["shortcut_text"] = sc.text
            log.info("Hotkey registered: %s", sc.text)
        else:
            log.error("Hotkey %s could not be registered (already in use?)", sc.text)
            db.add_event("agent", "warning", f"Shortcut {sc.text} could not be registered (in use by another program?)")
        return ok

    def on_tick(loop):
        m = config.mtime()
        if m != state["mtime"]:
            state["mtime"] = m
            new = config.load().get("shortcut")
            if new and new != state["shortcut_text"]:
                if not apply_shortcut(loop, new) and state["shortcut_text"]:
                    apply_shortcut(loop, state["shortcut_text"])

    loop = EventLoop(on_event=coordinator.submit, on_hotkey=open_settings, on_tick=on_tick)
    # Register the first hotkey from inside the loop thread right after the window exists.
    first_tick = {"done": False}

    def first_tick_then_normal(lp):
        if not first_tick["done"]:
            first_tick["done"] = True
            apply_shortcut(lp, cfg.get("shortcut", config.DEFAULT_SHORTCUT), first=True)
        on_tick(lp)

    loop.on_tick = first_tick_then_normal
    loop.tick_ms = 1000
    log.info("PC Guardian agent started")
    if initial_capture:
        coordinator.submit("logon")
    try:
        loop.run(None)
    finally:
        coordinator.stop()
    return 0
