"""Small process helpers (hidden subprocesses, single-instance mutex, agent detection)."""
from __future__ import annotations

import os
import subprocess
import sys

CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008


def run_hidden(cmd: list[str], timeout: float = 30.0, input_text: str | None = None):
    """Run a command without flashing a console window. Returns CompletedProcess."""
    flags = CREATE_NO_WINDOW if os.name == "nt" else 0
    return subprocess.run(
        cmd, capture_output=True, text=True, timeout=timeout,
        creationflags=flags, input=input_text,
    )


def spawn_detached(cmd: list[str]) -> subprocess.Popen:
    flags = (CREATE_NO_WINDOW | DETACHED_PROCESS) if os.name == "nt" else 0
    return subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True,
    )


class SingleInstance:
    """Named Windows mutex. On non-Windows it always succeeds (dev/test only)."""

    def __init__(self, name: str):
        self.name = name
        self._handle = None
        self.acquired = False

    def acquire(self) -> bool:
        if os.name != "nt":
            self.acquired = True
            return True
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        handle = kernel32.CreateMutexW(None, False, self.name)
        already = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
        if not handle or already:
            if handle:
                kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
                kernel32.CloseHandle(handle)
            self.acquired = False
            return False
        self._handle = handle
        self.acquired = True
        return True


def find_agent_processes():
    """Return psutil processes that are PC Guardian agents (excluding this process)."""
    import psutil
    found = []
    me = os.getpid()
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if proc.info["pid"] == me:
                continue
            cmdline = proc.info.get("cmdline") or []
            name = (proc.info.get("name") or "").lower()
            if "--agent" in cmdline and ("pcguardian" in name or any("pcguardian" in c.lower() for c in cmdline)):
                found.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return found


def agent_running() -> bool:
    try:
        return len(find_agent_processes()) > 0
    except Exception:
        return False


def stop_other_pcguardian_processes() -> int:
    """Used by the uninstaller: end other PCGuardian.exe processes (never this one)."""
    import psutil
    me = os.getpid()
    stopped = 0
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            if proc.info["pid"] != me and (proc.info.get("name") or "").lower() == "pcguardian.exe":
                proc.terminate()
                stopped += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return stopped
