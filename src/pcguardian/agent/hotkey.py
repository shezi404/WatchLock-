"""Hotkey availability check using RegisterHotKey (no keyboard hooks, no keylogging)."""
from __future__ import annotations

import os

from ..core.shortcut import Shortcut

MOD_NOREPEAT = 0x4000
_TEST_ID = 0x5047


def check_available(sc: Shortcut) -> tuple[bool, str]:
    if os.name != "nt":
        return True, "Shortcut conflicts are only checked on Windows."
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    if user32.RegisterHotKey(None, _TEST_ID, sc.modifiers | MOD_NOREPEAT, sc.vk):
        user32.UnregisterHotKey(None, _TEST_ID)
        return True, "Shortcut is available."
    return False, "Another program already uses this shortcut. Please choose a different one."
