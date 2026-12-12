"""Find usable cameras by briefly opening and releasing them."""
from __future__ import annotations

import os


def _load_cv2(cv2_module=None):
    if cv2_module is not None:
        return cv2_module
    import cv2  # lazy: heavy import
    return cv2


def list_cameras(cv2_module=None, max_index: int = 4) -> list[int]:
    cv2 = _load_cv2(cv2_module)
    backend = getattr(cv2, "CAP_DSHOW", None) if os.name == "nt" else None
    found: list[int] = []
    for index in range(max_index):
        cap = None
        try:
            cap = cv2.VideoCapture(index, backend) if backend is not None else cv2.VideoCapture(index)
            if cap.isOpened():
                found.append(index)
        except Exception:
            pass
        finally:
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
    return found
