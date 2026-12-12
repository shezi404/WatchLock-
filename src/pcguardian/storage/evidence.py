"""Saving evidence images safely: validation, unique names, free-space check, hashing."""
from __future__ import annotations

import errno
import hashlib
import os
import shutil
import uuid
from datetime import datetime
from pathlib import Path

NAME_FORMAT = "PCGuardian_%Y-%m-%d_%H-%M-%S"


class EvidenceError(Exception):
    """Raised with a human-readable message when an image cannot be stored."""


def validate_folder(path: str | Path) -> tuple[bool, str]:
    """Check the folder exists (or can be created) and is writable."""
    if not str(path).strip():
        return False, "Please choose a folder."
    folder = Path(path)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return False, f"This folder cannot be created: {exc.strerror or exc}"
    if not folder.is_dir():
        return False, "That path is not a folder."
    probe = folder / f".pcguardian_write_test_{uuid.uuid4().hex}"
    try:
        with open(probe, "wb") as fh:
            fh.write(b"ok")
        probe.unlink()
    except OSError as exc:
        return False, f"This folder is not writable: {exc.strerror or exc}"
    return True, "Folder is ready."


def unique_path(folder: Path, when: datetime) -> Path:
    base = when.strftime(NAME_FORMAT)
    candidate = folder / f"{base}.jpg"
    n = 0
    while candidate.exists():
        n += 1
        candidate = folder / f"{base}_{n}.jpg"
    return candidate


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def save_jpeg(folder: str | Path, data: bytes, when: datetime | None = None,
              min_free_mb: int = 200) -> tuple[Path, str]:
    """Write JPEG bytes to a new uniquely named file. Never overwrites. Returns (path, sha256)."""
    when = when or datetime.now()
    folder = Path(folder)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        free_mb = shutil.disk_usage(folder).free / (1024 * 1024)
    except OSError as exc:
        raise EvidenceError(f"Evidence folder unavailable: {exc.strerror or exc}") from exc
    if free_mb < min_free_mb:
        raise EvidenceError(f"Disk almost full ({free_mb:.0f} MB free, {min_free_mb} MB required).")
    for _ in range(50):
        path = unique_path(folder, when)
        try:
            with open(path, "xb") as fh:  # 'x' = fail instead of overwrite
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            return path, sha256_bytes(data)
        except FileExistsError:
            continue
        except OSError as exc:
            try:
                path.unlink()
            except OSError:
                pass
            if exc.errno == errno.ENOSPC:
                raise EvidenceError("Disk full: the photo could not be saved.") from exc
            raise EvidenceError(f"Could not save the photo: {exc.strerror or exc}") from exc
    raise EvidenceError("Could not find a free file name.")


def verify(path: str | Path, expected_sha256: str | None) -> str:
    """Return 'ok', 'missing', 'modified' or 'unverified'."""
    p = Path(path)
    if not p.exists():
        return "missing"
    if not expected_sha256:
        return "unverified"
    try:
        return "ok" if sha256_file(p) == expected_sha256 else "modified"
    except OSError:
        return "missing"
