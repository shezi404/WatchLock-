"""Optional Windows legal-notice banner (shown by Windows before sign-in).

This is a machine-wide Windows policy value and needs administrator approval (UAC).
The previous values are saved under HKLM\\SOFTWARE\\PCGuardian so removal restores them.
"""
from __future__ import annotations

import os

from ..core import paths
from ..core.proc import run_hidden

CAPTION = "SECURITY NOTICE"
TEXT = ("This device is protected by PC Guardian.\r\n\r\n"
        "Camera-based security evidence may be recorded during device access "
        "and stored locally for security purposes.")
POLICY_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"
OUR_KEY = r"SOFTWARE\PCGuardian"
ABSENT = "__absent__"


def _winreg():
    import winreg
    return winreg


def is_applied() -> bool:
    if os.name != "nt":
        return False
    try:
        w = _winreg()
        with w.OpenKey(w.HKEY_LOCAL_MACHINE, OUR_KEY, 0, w.KEY_READ | w.KEY_WOW64_64KEY) as k:
            return int(w.QueryValueEx(k, "banner_applied")[0]) == 1
    except OSError:
        return False


def apply() -> tuple[bool, str]:
    """Runs elevated. Writes the banner and remembers prior values."""
    w = _winreg()
    flags = w.KEY_SET_VALUE | w.KEY_QUERY_VALUE | w.KEY_WOW64_64KEY
    try:
        with w.CreateKeyEx(w.HKEY_LOCAL_MACHINE, POLICY_KEY, 0, flags) as pol:
            def read(name):
                try:
                    return w.QueryValueEx(pol, name)[0]
                except OSError:
                    return ABSENT
            prior_caption, prior_text = read("legalnoticecaption"), read("legalnoticetext")
            if not is_applied():
                with w.CreateKeyEx(w.HKEY_LOCAL_MACHINE, OUR_KEY, 0, flags) as ours:
                    w.SetValueEx(ours, "prior_caption", 0, w.REG_SZ, prior_caption)
                    w.SetValueEx(ours, "prior_text", 0, w.REG_SZ, prior_text)
                    w.SetValueEx(ours, "banner_applied", 0, w.REG_DWORD, 1)
            w.SetValueEx(pol, "legalnoticecaption", 0, w.REG_SZ, CAPTION)
            w.SetValueEx(pol, "legalnoticetext", 0, w.REG_SZ, TEXT)
        return True, "Pre-login warning enabled."
    except OSError as exc:
        return False, f"Could not write the Windows setting: {exc}"


def remove() -> tuple[bool, str]:
    """Runs elevated. Restores the values that existed before PC Guardian."""
    w = _winreg()
    flags = w.KEY_SET_VALUE | w.KEY_QUERY_VALUE | w.KEY_WOW64_64KEY
    try:
        with w.OpenKey(w.HKEY_LOCAL_MACHINE, OUR_KEY, 0, flags) as ours:
            prior_caption = w.QueryValueEx(ours, "prior_caption")[0]
            prior_text = w.QueryValueEx(ours, "prior_text")[0]
    except OSError:
        return True, "No PC Guardian banner was recorded; nothing to remove."
    try:
        with w.OpenKey(w.HKEY_LOCAL_MACHINE, POLICY_KEY, 0, flags) as pol:
            try:
                current = w.QueryValueEx(pol, "legalnoticetext")[0]
            except OSError:
                current = None
            if current == TEXT:
                for name, prior in (("legalnoticecaption", prior_caption), ("legalnoticetext", prior_text)):
                    if prior == ABSENT:
                        try:
                            w.DeleteValue(pol, name)
                        except OSError:
                            pass
                    else:
                        w.SetValueEx(pol, name, 0, w.REG_SZ, prior)
                msg = "Pre-login warning removed and previous setting restored."
            else:
                msg = "The Windows banner was changed by someone else, so it was left untouched."
        try:
            w.DeleteKeyEx(w.HKEY_LOCAL_MACHINE, OUR_KEY, w.KEY_WOW64_64KEY, 0)
        except OSError:
            pass
        return True, msg
    except OSError as exc:
        return False, f"Could not update the Windows setting: {exc}"


def _elevated(flag: str) -> tuple[bool, str]:
    """Ask Windows (UAC prompt) to run this program elevated with --apply-banner/--remove-banner."""
    if os.name != "nt":
        return False, "Only available on Windows."
    cmd = paths.self_command(flag)
    exe, args = cmd[0], cmd[1:]
    arglist = ",".join("'" + a.replace("'", "''") + "'" for a in args)
    arg_part = f" -ArgumentList @({arglist})" if args else ""
    ps = ("$ErrorActionPreference='Stop'; try { "
          f"$p = Start-Process -FilePath '{exe.replace(chr(39), chr(39)*2)}'{arg_part} -Verb RunAs -Wait -PassThru; "
          "exit $p.ExitCode } catch { exit 1223 }")
    try:
        res = run_hidden(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=180)
    except Exception as exc:
        return False, f"Could not request administrator approval: {exc}"
    if res.returncode == 0:
        return True, "Done."
    if res.returncode == 1223:
        return False, "Administrator approval was cancelled or unavailable. Nothing was changed."
    return False, f"The Windows setting could not be changed (code {res.returncode})."


def request_apply() -> tuple[bool, str]:
    return _elevated("--apply-banner")


def request_remove() -> tuple[bool, str]:
    return _elevated("--remove-banner")
