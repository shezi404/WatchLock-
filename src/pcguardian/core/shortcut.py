"""Parse and validate keyboard shortcuts like 'CTRL + SHIFT + ALT + V'."""
from __future__ import annotations

import re
from dataclasses import dataclass

MOD_ALT, MOD_CONTROL, MOD_SHIFT = 0x1, 0x2, 0x4
_MODS = {"CTRL": MOD_CONTROL, "CONTROL": MOD_CONTROL, "SHIFT": MOD_SHIFT, "ALT": MOD_ALT}
_ORDER = [("CTRL", MOD_CONTROL), ("SHIFT", MOD_SHIFT), ("ALT", MOD_ALT)]
MIN_MODIFIERS = 2


class ShortcutError(ValueError):
    pass


@dataclass(frozen=True)
class Shortcut:
    modifiers: int
    vk: int
    text: str


def parse(text: str) -> Shortcut:
    if not text or not text.strip():
        raise ShortcutError("Please enter a keyboard shortcut.")
    tokens = [t for t in re.split(r"[\s+]+", text.strip().upper()) if t]
    mods = 0
    key = None
    for tok in tokens:
        if tok in ("WIN", "WINDOWS", "META", "SUPER"):
            raise ShortcutError("The Windows key is not supported. Use CTRL, SHIFT and ALT.")
        if tok in _MODS:
            mods |= _MODS[tok]
        elif key is None:
            key = tok
        else:
            raise ShortcutError("Use exactly one normal key, for example: CTRL + SHIFT + ALT + V.")
    if key is None:
        raise ShortcutError("Add one normal key (a letter, a number or F1-F12).")
    bits = bin(mods).count("1")
    if bits < MIN_MODIFIERS:
        raise ShortcutError("Use at least two of CTRL, SHIFT and ALT so it does not clash with other programs.")
    if len(key) == 1 and key.isalnum() and key.isascii():
        vk = ord(key)
    elif re.fullmatch(r"F([1-9]|1[0-2])", key):
        vk = 0x70 + int(key[1:]) - 1
    else:
        raise ShortcutError("The key must be a letter, a number or F1-F12.")
    canonical = " + ".join([name for name, bit in _ORDER if mods & bit] + [key])
    return Shortcut(mods, vk, canonical)
