"""Owner password/PIN: salted scrypt hash plus a small persistent lockout."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from pathlib import Path

N, R, P, DKLEN = 2 ** 14, 8, 1, 32
MIN_LENGTH = 4
MAX_LENGTH = 128
MAX_FAILS = 5
LOCK_SECONDS = 60


def validate_new_password(password: str) -> tuple[bool, str]:
    if len(password) < MIN_LENGTH:
        return False, f"Use at least {MIN_LENGTH} characters (a PIN is fine)."
    if len(password) > MAX_LENGTH:
        return False, f"Use at most {MAX_LENGTH} characters."
    return True, ""


def make_record(password: str) -> dict:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=N, r=R, p=P, dklen=DKLEN)
    return {"algo": "scrypt", "n": N, "r": R, "p": P, "salt": salt.hex(), "hash": digest.hex()}


def verify(password: str, record: dict | None) -> bool:
    if not record or record.get("algo") != "scrypt":
        return False
    try:
        digest = hashlib.scrypt(
            password.encode("utf-8"), salt=bytes.fromhex(record["salt"]),
            n=int(record["n"]), r=int(record["r"]), p=int(record["p"]), dklen=DKLEN,
        )
        return hmac.compare_digest(digest.hex(), record["hash"])
    except (KeyError, ValueError, TypeError):
        return False


# ---- lockout (persisted so closing/reopening settings does not reset it) ----

def _read(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"fails": 0, "locked_until": 0}


def _write(path: Path, state: dict) -> None:
    try:
        Path(path).write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        pass


def lock_remaining(path: Path, now: float | None = None) -> int:
    now = time.time() if now is None else now
    until = float(_read(path).get("locked_until", 0))
    return max(0, int(until - now + 0.999))


def record_failure(path: Path, now: float | None = None) -> int:
    """Register a failed attempt; returns seconds locked (0 if not locked)."""
    now = time.time() if now is None else now
    state = _read(path)
    state["fails"] = int(state.get("fails", 0)) + 1
    if state["fails"] >= MAX_FAILS:
        state["fails"] = 0
        state["locked_until"] = now + LOCK_SECONDS
    _write(path, state)
    return lock_remaining(path, now)


def record_success(path: Path) -> None:
    _write(path, {"fails": 0, "locked_until": 0})
