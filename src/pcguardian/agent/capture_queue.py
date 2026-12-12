"""Event queue: de-duplication, notice, capture with retries, storage and records."""
from __future__ import annotations

import logging
import queue
import threading
import time
from datetime import datetime

from ..camera.capture import CaptureResult, capture_jpeg
from ..storage import evidence, retention

log = logging.getLogger("pcguardian.queue")

KINDS = ("logon", "unlock", "resume")
RETRY_DELAYS = (0, 4, 12, 30)  # seconds before each attempt


def default_capture(cfg: dict) -> CaptureResult:
    return capture_jpeg(camera_index=cfg.get("camera_index"), quality=cfg.get("jpeg_quality", 90))


class CaptureCoordinator:
    def __init__(self, cfg_loader, db, capture_fn=default_capture, notice_fn=None,
                 now_fn=datetime.now, monotonic_fn=time.monotonic, sleep_fn=time.sleep,
                 retry_delays=RETRY_DELAYS):
        self.cfg_loader = cfg_loader
        self.db = db
        self.capture_fn = capture_fn
        self.notice_fn = notice_fn
        self.now_fn = now_fn
        self.monotonic_fn = monotonic_fn
        self.sleep_fn = sleep_fn
        self.retry_delays = retry_delays
        self._last: dict[str, float] = {}
        self._queue: "queue.Queue[tuple[int, str] | None]" = queue.Queue()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # ---- called from the Windows event thread: must be fast ----
    def submit(self, kind: str) -> int | None:
        cfg = self.cfg_loader()
        if not cfg.get("setup_complete"):
            return None
        if cfg.get("paused"):
            log.info("Monitoring paused; ignoring %s event", kind)
            return None
        if not cfg.get(f"capture_on_{kind}", True):
            log.info("Capture on %s disabled; ignoring", kind)
            return None
        now = self.monotonic_fn()
        last = self._last.get(kind)
        if last is not None and now - last < float(cfg.get("cooldown_seconds", 30)):
            log.info("Duplicate %s notification ignored (within cooldown)", kind)
            return None
        self._last[kind] = now
        event_id = self.db.add_event(kind, "pending")
        self._queue.put((event_id, kind))
        return event_id

    # ---- worker ----
    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="pcguardian-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._queue.put(None)

    def _run(self) -> None:
        while not self._stop.is_set():
            item = self._queue.get()
            if item is None:
                break
            try:
                self.process(*item)
            except Exception:
                log.exception("Unhandled error while processing event %s", item)
                try:
                    self.db.update_event(item[0], status="failed", reason="Internal error (see log)")
                except Exception:
                    pass

    def process(self, event_id: int, kind: str) -> None:
        cfg = self.cfg_loader()
        if cfg.get("show_notice", True) and self.notice_fn:
            try:
                self.notice_fn(cfg)
            except Exception:
                log.exception("Could not show the security notice")
        last: CaptureResult | None = None
        attempts = 0
        for delay in self.retry_delays:
            if delay:
                self.sleep_fn(delay)
            if self._stop.is_set():
                break
            attempts += 1
            self.db.update_event(event_id, attempts=attempts)
            last = self.capture_fn(cfg)
            if last.ok:
                break
        if last is not None and last.ok:
            try:
                path, digest = evidence.save_jpeg(cfg["evidence_dir"], last.jpeg, self.now_fn(),
                                                  int(cfg.get("min_free_mb", 200)))
            except evidence.EvidenceError as exc:
                self.db.update_event(event_id, status="failed", reason=str(exc))
                log.error("Event %s: %s", event_id, exc)
                return
            self.db.update_event(event_id, status="success", reason="", image_path=str(path), sha256=digest)
            log.info("Event %s (%s): photo saved %s", event_id, kind, path.name)
            try:
                retention.apply(self.db, cfg)
            except Exception:
                log.exception("Retention failed")
        else:
            reason = last.reason if last else "Capture was not attempted"
            self.db.update_event(event_id, status="failed", reason=reason)
            log.warning("Event %s (%s) failed after %d attempts: %s", event_id, kind, attempts, reason)
