"""Retention: delete only files that PC Guardian itself recorded."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta
from pathlib import Path

log = logging.getLogger("pcguardian.retention")


def _delete(db, row: dict) -> bool:
    try:
        p = Path(row["image_path"])
        if p.exists():
            p.unlink()
    except OSError as exc:
        log.warning("Could not delete %s: %s", row["image_path"], exc)
        return False
    db.update_event(row["id"], deleted=1)
    return True


def apply(db, cfg: dict, now: datetime | None = None) -> int:
    """Apply the configured retention policy. Returns number of photos removed."""
    mode = cfg.get("retention_mode", "off")
    if mode == "off":
        return 0
    rows = db.all_images_oldest_first()
    removed = 0
    if mode == "days":
        cutoff = (now or datetime.now()) - timedelta(days=max(1, int(cfg.get("retention_days", 90))))
        for row in rows:
            if datetime.fromisoformat(row["ts"]) < cutoff and _delete(db, row):
                removed += 1
    elif mode == "count":
        keep = max(1, int(cfg.get("retention_max_photos", 1000)))
        for row in rows[: max(0, len(rows) - keep)]:
            if _delete(db, row):
                removed += 1
    return removed
