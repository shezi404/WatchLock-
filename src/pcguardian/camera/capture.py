"""Capture a single JPEG frame, with timeouts and honest failure reasons.

The camera is opened only for the capture and always released afterwards.
This module never tries to bypass Windows camera privacy settings.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from dataclasses import dataclass

log = logging.getLogger("pcguardian.camera")

OK = "ok"
NO_CAMERA = "no_camera"
BLOCKED = "blocked"
BLACK = "black_frame"
TIMEOUT = "timeout"
ERROR = "error"


@dataclass
class CaptureResult:
    status: str
    reason: str = ""
    jpeg: bytes | None = None
    camera_index: int | None = None

    @property
    def ok(self) -> bool:
        return self.status == OK and bool(self.jpeg)


def _grab(cv2, camera_index, warmup_frames, quality, abandoned: threading.Event) -> CaptureResult:
    indices = [camera_index] if camera_index is not None else list(range(4))
    backends = [getattr(cv2, "CAP_DSHOW", None), None] if os.name == "nt" else [None]
    opened_any = False
    saw_black = False
    for index in indices:
        for backend in backends:
            if abandoned.is_set():
                return CaptureResult(TIMEOUT, "Capture abandoned after timeout")
            cap = None
            try:
                cap = cv2.VideoCapture(index, backend) if backend is not None else cv2.VideoCapture(index)
                if not cap.isOpened():
                    continue
                opened_any = True
                frame = None
                for _ in range(max(1, warmup_frames)):
                    ok, candidate = cap.read()
                    if ok and candidate is not None:
                        frame = candidate
                    time.sleep(0.05)
                if frame is None:
                    continue
                if float(frame.mean()) < 1.0:
                    saw_black = True
                    continue
                ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
                if ok:
                    return CaptureResult(OK, "", buf.tobytes(), index)
            except Exception as exc:
                log.warning("Camera %s error: %s", index, exc)
            finally:
                if cap is not None:
                    try:
                        cap.release()
                    except Exception:
                        pass
    if saw_black:
        return CaptureResult(BLACK, "The camera returned only black images (lens cover, privacy shutter or Windows camera privacy setting).")
    if opened_any:
        return CaptureResult(BLOCKED, "The camera opened but delivered no image (blocked by Windows privacy settings or used by another app).")
    return CaptureResult(NO_CAMERA, "No camera could be opened (not connected, disabled, or in use by another app).")


def capture_jpeg(camera_index: int | None = None, timeout: float = 12.0, warmup_frames: int = 6,
                 quality: int = 90, cv2_module=None) -> CaptureResult:
    try:
        if cv2_module is None:
            import cv2 as cv2_module
    except Exception as exc:
        return CaptureResult(ERROR, f"Camera library could not be loaded: {exc}")
    holder: dict = {}
    abandoned = threading.Event()

    def worker():
        try:
            holder["r"] = _grab(cv2_module, camera_index, warmup_frames, quality, abandoned)
        except Exception as exc:  # pragma: no cover - defensive
            holder["r"] = CaptureResult(ERROR, f"Unexpected camera error: {exc}")

    t = threading.Thread(target=worker, name="pcguardian-capture", daemon=True)
    t.start()
    t.join(timeout)
    if t.is_alive():
        abandoned.set()
        return CaptureResult(TIMEOUT, f"The camera did not respond within {timeout:.0f} seconds.")
    return holder.get("r", CaptureResult(ERROR, "No result from camera worker"))
