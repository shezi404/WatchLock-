"""Command-line entry point. Normal users never type these; the installer, the
Task Scheduler entry and the shortcut start PC Guardian with the right option."""
from __future__ import annotations

import argparse
import sys

from . import __version__


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="PCGuardian", description="PC Guardian")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--agent", action="store_true", help="run the background agent")
    g.add_argument("--wizard", action="store_true", help="run first-time setup")
    g.add_argument("--settings", action="store_true", help="open owner settings")
    g.add_argument("--notice", action="store_true", help="show the security notice")
    g.add_argument("--cleanup", action="store_true", help="used by the uninstaller")
    g.add_argument("--apply-banner", action="store_true", help="(elevated) enable Windows pre-login warning")
    g.add_argument("--remove-banner", action="store_true", help="(elevated) remove Windows pre-login warning")
    g.add_argument("--selftest", metavar="FILE", help="write an import/self-check report to FILE")
    g.add_argument("--version", action="store_true")
    p.add_argument("--no-initial-capture", action="store_true")
    p.add_argument("--seconds", type=int, default=8)
    return p


def _cleanup() -> int:
    from .core import proc
    from .core.logging_setup import setup
    from .setup import banner, task_scheduler
    log = setup()
    try:
        proc.stop_other_pcguardian_processes()
    except Exception:
        log.exception("Could not stop running processes")
    ok, msg = task_scheduler.unregister()
    log.info("Cleanup: %s", msg)
    try:
        if banner.is_applied():
            import ctypes
            MB_YESNO, MB_ICONQUESTION, IDYES = 0x4, 0x20, 6
            answer = ctypes.windll.user32.MessageBoxW(
                None, "PC Guardian enabled a Windows pre-login warning.\n\nRemove it now? "
                "(Windows will ask for administrator approval.)", "PC Guardian", MB_YESNO | MB_ICONQUESTION)
            if answer == IDYES:
                banner.request_remove()
    except Exception:
        log.exception("Banner cleanup failed")
    return 0


def _selftest(out_path: str) -> int:
    lines, ok = [f"PCGuardian {__version__}"], True
    for mod in ("cv2", "numpy", "psutil", "PIL", "customtkinter", "tkinter", "sqlite3", "winreg",
                "pcguardian.agent.main", "pcguardian.agent.events", "pcguardian.ui.wizard",
                "pcguardian.ui.settings", "pcguardian.ui.notice", "pcguardian.setup.installer_steps"):
        try:
            __import__(mod)
            lines.append(f"OK   {mod}")
        except Exception as exc:
            ok = False
            lines.append(f"FAIL {mod}: {exc}")
    lines.append("RESULT: " + ("PASS" if ok else "FAIL"))
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    try:
        args, _ = _build_parser().parse_known_args(argv)
    except SystemExit:
        return 2
    if args.version:
        print(__version__)
        return 0
    if args.selftest:
        return _selftest(args.selftest)
    if args.apply_banner or args.remove_banner:
        from .setup import banner
        ok, msg = banner.apply() if args.apply_banner else banner.remove()
        return 0 if ok else 1
    from .core.logging_setup import setup
    log = setup()
    try:
        if args.agent:
            from .agent.main import run_agent
            return run_agent(initial_capture=not args.no_initial_capture)
        if args.notice:
            from .ui.notice import show_notice
            show_notice(args.seconds)
            return 0
        if args.cleanup:
            return _cleanup()
        if args.wizard:
            from .ui import wizard
            return wizard.run()
        from .ui import settings  # default: settings (shows the wizard if setup is incomplete)
        return settings.run()
    except Exception:
        log.exception("PC Guardian crashed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
