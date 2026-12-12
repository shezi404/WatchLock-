"""Start the agent at the owner's logon: Task Scheduler (preferred) or HKCU Run key (fallback)."""
from __future__ import annotations

import os
import tempfile
from xml.sax.saxutils import escape

from ..core.proc import run_hidden

TASK_NAME = "PCGuardian Agent"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "PCGuardian"


def current_user() -> str:
    domain = os.environ.get("USERDOMAIN", "")
    user = os.environ.get("USERNAME", "")
    return f"{domain}\\{user}" if domain else user


def build_task_xml(command: str, arguments: str, user: str) -> str:
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>PC Guardian agent: security notice and camera evidence at logon.</Description></RegistrationInfo>
  <Triggers><LogonTrigger><Enabled>true</Enabled><UserId>{escape(user)}</UserId></LogonTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>{escape(user)}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author"><Exec><Command>{escape(command)}</Command><Arguments>{escape(arguments)}</Arguments></Exec></Actions>
</Task>
"""


def _set_run_key(command_line: str) -> tuple[bool, str]:
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, RUN_VALUE, 0, winreg.REG_SZ, command_line)
        return True, "Registered in the current user's Run list."
    except Exception as exc:
        return False, f"Could not register startup entry: {exc}"


def register(command: str, args: list[str]) -> tuple[bool, str]:
    """Register the agent to start at logon. Returns (ok, message)."""
    if os.name != "nt":
        return False, "Background task registration is only available on Windows."
    arguments = " ".join(f'"{a}"' if " " in a else a for a in args)
    xml = build_task_xml(command, arguments, current_user())
    fd, tmp = tempfile.mkstemp(suffix=".xml")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(xml.encode("utf-16"))
        res = run_hidden(["schtasks", "/Create", "/TN", TASK_NAME, "/XML", tmp, "/F"], timeout=30)
        if res.returncode == 0:
            return True, "Scheduled task created (starts when you sign in)."
        detail = (res.stderr or res.stdout or "").strip()
    except Exception as exc:
        detail = str(exc)
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    ok, msg = _set_run_key(f'"{command}" {arguments}'.strip())
    if ok:
        return True, f"Task Scheduler was not available ({detail}); {msg}"
    return False, f"Could not register the background task: {detail}. {msg}"


def unregister() -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Not on Windows."
    msgs = []
    try:
        res = run_hidden(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], timeout=30)
        msgs.append("Scheduled task removed." if res.returncode == 0 else "No scheduled task found.")
    except Exception as exc:
        msgs.append(f"Task removal failed: {exc}")
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, RUN_VALUE)
        msgs.append("Run entry removed.")
    except Exception:
        pass
    return True, " ".join(msgs)


def is_registered() -> bool:
    if os.name != "nt":
        return False
    try:
        return run_hidden(["schtasks", "/Query", "/TN", TASK_NAME], timeout=20).returncode == 0
    except Exception:
        return False
