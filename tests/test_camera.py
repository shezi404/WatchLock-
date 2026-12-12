import unittest

import numpy as np
import cv2

from pcguardian.camera import capture
from pcguardian.camera.detect import list_cameras


class FakeCap:
    def __init__(self, behaviour, released):
        self.b, self.released = behaviour, released

    def isOpened(self):
        return self.b != "closed"

    def read(self):
        if self.b == "nofocus":
            return False, None
        if self.b == "black":
            return True, np.zeros((48, 64, 3), np.uint8)
        if self.b == "hang":
            import time
            time.sleep(3)
        return True, np.full((48, 64, 3), 120, np.uint8)

    def release(self):
        self.released.append(1)


def fake_cv2(behaviour):
    released = []

    class Mod:
        CAP_DSHOW = 700
        IMWRITE_JPEG_QUALITY = cv2.IMWRITE_JPEG_QUALITY
        imencode = staticmethod(cv2.imencode)

        @staticmethod
        def VideoCapture(index, backend=None):
            return FakeCap(behaviour, released)

    return Mod, released


class CaptureTests(unittest.TestCase):
    def test_success_produces_real_jpeg_and_releases_camera(self):
        mod, released = fake_cv2("ok")
        res = capture.capture_jpeg(cv2_module=mod, warmup_frames=2)
        self.assertTrue(res.ok)
        self.assertTrue(res.jpeg.startswith(b"\xff\xd8"))  # JPEG magic number
        self.assertTrue(released, "camera must be released")

    def test_no_camera(self):
        mod, _ = fake_cv2("closed")
        res = capture.capture_jpeg(cv2_module=mod, warmup_frames=1)
        self.assertEqual(res.status, capture.NO_CAMERA)
        self.assertFalse(res.ok)

    def test_blocked_camera_gives_no_frames(self):
        mod, released = fake_cv2("nofocus")
        res = capture.capture_jpeg(cv2_module=mod, warmup_frames=1)
        self.assertEqual(res.status, capture.BLOCKED)
        self.assertTrue(released)

    def test_black_frames_are_not_reported_as_success(self):
        mod, _ = fake_cv2("black")
        res = capture.capture_jpeg(cv2_module=mod, warmup_frames=1)
        self.assertEqual(res.status, capture.BLACK)

    def test_timeout(self):
        mod, _ = fake_cv2("hang")
        res = capture.capture_jpeg(cv2_module=mod, warmup_frames=1, timeout=0.5)
        self.assertEqual(res.status, capture.TIMEOUT)

    def test_detect_lists_cameras(self):
        mod, _ = fake_cv2("ok")
        self.assertEqual(list_cameras(mod, max_index=2), [0, 1])
        mod, _ = fake_cv2("closed")
        self.assertEqual(list_cameras(mod), [])

    def test_real_opencv_without_hardware_fails_gracefully(self):
        """Uses the real OpenCV. On a machine without a camera this must fail cleanly, not crash."""
        res = capture.capture_jpeg(timeout=20)
        self.assertIn(res.status, {capture.OK, capture.NO_CAMERA, capture.BLOCKED, capture.BLACK, capture.TIMEOUT})


if __name__ == "__main__":
    unittest.main()
