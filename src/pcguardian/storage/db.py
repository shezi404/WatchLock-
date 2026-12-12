"""SQLite event records. A fresh connection per call keeps it thread-safe."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    kind TEXT NOT NULL,
    status TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    attempts INTEGER NOT NULL DEFAULT 0,
    image_path TEXT,
    sha256 TEXT,
    deleted INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
"""
_UPDATABLE = {"status", "reason", "attempts", "image_path", "sha256", "deleted"}


class EventDB:
    def __init__(self, path: Path):
        self.path = str(path)
        with closing(self._connect()) as con:
            con.executescript(_SCHEMA)
            con.commit()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def add_event(self, kind: str, status: str, reason: str = "", ts: datetime | None = None) -> int:
        ts = ts or datetime.now()
        with closing(self._connect()) as con:
            cur = con.execute(
                "INSERT INTO events (ts, kind, status, reason) VALUES (?,?,?,?)",
                (ts.isoformat(timespec="seconds"), kind, status, reason),
            )
            con.commit()
            return int(cur.lastrowid)

    def update_event(self, event_id: int, **fields) -> None:
        bad = set(fields) - _UPDATABLE
        if bad:
            raise ValueError(f"Cannot update fields: {sorted(bad)}")
        if not fields:
            return
        sets = ", ".join(f"{k}=?" for k in fields)
        with closing(self._connect()) as con:
            con.execute(f"UPDATE events SET {sets} WHERE id=?", (*fields.values(), event_id))
            con.commit()

    def get_event(self, event_id: int) -> dict | None:
        with closing(self._connect()) as con:
            row = con.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
            return dict(row) if row else None

    def list_events(self, limit: int = 200) -> list[dict]:
        with closing(self._connect()) as con:
            rows = con.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def list_images(self, limit: int = 500) -> list[dict]:
        with closing(self._connect()) as con:
            rows = con.execute(
                "SELECT * FROM events WHERE image_path IS NOT NULL AND deleted=0 "
                "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            return [dict(r) for r in rows]

    def all_images_oldest_first(self) -> list[dict]:
        with closing(self._connect()) as con:
            rows = con.execute(
                "SELECT * FROM events WHERE image_path IS NOT NULL AND deleted=0 ORDER BY id ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def fail_stale_pending(self) -> int:
        """Events still 'pending' at agent start were interrupted; record that honestly."""
        with closing(self._connect()) as con:
            cur = con.execute(
                "UPDATE events SET status='failed', reason='Agent stopped before the photo was captured' "
                "WHERE status='pending'")
            con.commit()
            return cur.rowcount
