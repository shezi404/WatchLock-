"""Windows message loop: session lock/unlock, resume from sleep and the owner hotkey.

Runs on one thread. A hidden top-level window (never shown) is required because
Windows does not deliver power broadcasts to message-only windows.
"""
from __future__ import annotations

import logging
import sys

from ..core.shortcut import Shortcut
from .hotkey import MOD_NOREPEAT

log = logging.getLogger("pcguardian.events")

WM_CLOSE, WM_DESTROY, WM_TIMER, WM_HOTKEY = 0x0010, 0x0002, 0x0113, 0x0312
WM_POWERBROADCAST, WM_WTSSESSION_CHANGE = 0x0218, 0x02B1
PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC = 0x0007, 0x0012
WTS_CONSOLE_CONNECT, WTS_SESSION_UNLOCK = 0x1, 0x8
NOTIFY_FOR_THIS_SESSION = 0
HOTKEY_ID = 0x4750
TIMER_ID = 1


def classify_session_change(wparam: int) -> str | None:
    if wparam in (WTS_SESSION_UNLOCK, WTS_CONSOLE_CONNECT):
        return "unlock"
    return None


def classify_power(wparam: int) -> str | None:
    if wparam in (PBT_APMRESUMEAUTOMATIC, PBT_APMRESUMESUSPEND):
        return "resume"
    return None


class EventLoop:
    def __init__(self, on_event, on_hotkey, on_tick=None, tick_ms: int = 3000):
        self.on_event, self.on_hotkey, self.on_tick, self.tick_ms = on_event, on_hotkey, on_tick, tick_ms
        self._hwnd = None
        self._user32 = None
        self._wndproc = None
        self._hotkey_registered = False

    # Must be called on the loop thread (e.g. from on_tick) or before run().
    def register_hotkey(self, sc: Shortcut) -> bool:
        u = self._user32
        if self._hotkey_registered:
            u.UnregisterHotKey(self._hwnd, HOTKEY_ID)
            self._hotkey_registered = False
        ok = bool(u.RegisterHotKey(self._hwnd, HOTKEY_ID, sc.modifiers | MOD_NOREPEAT, sc.vk))
        self._hotkey_registered = ok
        return ok

    def stop(self) -> None:
        if self._user32 and self._hwnd:
            self._user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)

    def run(self, initial_shortcut: Shortcut | None) -> bool:
        """Blocks until stop(). Returns whether the initial hotkey registered."""
        if sys.platform != "win32":
            raise RuntimeError("EventLoop only runs on Windows")
        import ctypes
        from ctypes import wintypes

        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE),
                        ("hIcon", wintypes.HANDLE), ("hCursor", wintypes.HANDLE),
                        ("hbrBackground", wintypes.HANDLE), ("lpszMenuName", wintypes.LPCWSTR),
                        ("lpszClassName", wintypes.LPCWSTR)]

        u = ctypes.WinDLL("user32", use_last_error=True)
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        w = ctypes.WinDLL("wtsapi32", use_last_error=True)
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.DefWindowProcW.restype = LRESULT
        u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
        u.RegisterClassW.restype = wintypes.ATOM
        u.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                      ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                      wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
        u.CreateWindowExW.restype = wintypes.HWND
        u.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        u.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        u.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, wintypes.LPVOID]
        u.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
        u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.DestroyWindow.argtypes = [wintypes.HWND]
        u.PostQuitMessage.argtypes = [ctypes.c_int]
        u.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        u.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
        u.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
        k.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        k.GetModuleHandleW.restype = wintypes.HMODULE
        w.WTSRegisterSessionNotification.argtypes = [wintypes.HWND, wintypes.DWORD]
        w.WTSUnRegisterSessionNotification.argtypes = [wintypes.HWND]

        self._user32 = u

        def handler(hwnd, msg, wparam, lparam):
            try:
                if msg == WM_WTSSESSION_CHANGE:
                    kind = classify_session_change(int(wparam))
                    if kind:
                        self.on_event(kind)
                    return 0
                if msg == WM_POWERBROADCAST:
                    kind = classify_power(int(wparam))
                    if kind:
                        self.on_event(kind)
                    return 1
                if msg == WM_HOTKEY and int(wparam) == HOTKEY_ID:
                    self.on_hotkey()
                    return 0
                if msg == WM_TIMER and self.on_tick:
                    self.on_tick(self)
                    return 0
                if msg == WM_CLOSE:
                    u.DestroyWindow(hwnd)
                    return 0
                if msg == WM_DESTROY:
                    u.PostQuitMessage(0)
                    return 0
            except Exception:
                log.exception("Error in window procedure (msg=0x%X)", msg)
            return u.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._wndproc = WNDPROC(handler)  # keep a reference so it is not garbage collected
        hinst = k.GetModuleHandleW(None)
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc
        wc.hInstance = hinst
        wc.lpszClassName = "PCGuardianEventWindow"
        if not u.RegisterClassW(ctypes.byref(wc)):
            raise ctypes.WinError(ctypes.get_last_error())
        hwnd = u.CreateWindowExW(0, wc.lpszClassName, "PC Guardian event window", 0, 0, 0, 0, 0,
                                 None, None, hinst, None)
        if not hwnd:
            raise ctypes.WinError(ctypes.get_last_error())
        self._hwnd = hwnd
        if not w.WTSRegisterSessionNotification(hwnd, NOTIFY_FOR_THIS_SESSION):
            log.error("WTSRegisterSessionNotification failed (unlock events will not be detected)")
        hotkey_ok = self.register_hotkey(initial_shortcut) if initial_shortcut else False
        u.SetTimer(hwnd, TIMER_ID, self.tick_ms, None)
        msg = wintypes.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))
        try:
            w.WTSUnRegisterSessionNotification(hwnd)
        except Exception:
            pass
        return hotkey_ok
