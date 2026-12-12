import unittest
from datetime import datetime

from tests.helpers import TempHomeCase
from pcguardian.agent.capture_queue import CaptureCoordinator
from pcguardian.camera.capture import CaptureResult, OK, NO_CAMERA
from pcguardian.storage.db import EventDB


class QueueTests(TempHomeCase):
    def setUp(self):
        super().setUp()
        self.db = EventDB(self.tmp / "e.db")
        self.cfg = {"setup_complete": True, "paused": False, "evidence_dir": str(self.tmp / "ev"),
                    "cooldown_seconds": 30, "min_free_mb": 0, "show_notice": True,
                    "capture_on_logon": True, "capture_on_unlock": True, "capture_on_resume": True}
        self.clock = [0.0]
        self.notices = []
        self.sleeps = []
        self.results = []

    def make(self, results):
        it = iter(results)
        self.calls = 0

        def cap(cfg):
            self.calls += 1
            return next(it)
        return CaptureCoordinator(lambda: self.cfg, self.db, capture_fn=cap,
                                  notice_fn=lambda c: self.notices.append(1),
                                  now_fn=lambda: datetime(2026, 12, 12, 16, 30, 45),
                                  monotonic_fn=lambda: self.clock[0], sleep_fn=self.sleeps.append,
                                  retry_delays=(0, 4, 12))

    def good(self):
        return CaptureResult(OK, "", b"\xff\xd8jpegdata", 0)

    def bad(self):
        return CaptureResult(NO_CAMERA, "No camera could be opened")

    def test_success_saves_file_hash_and_record(self):
        c = self.make([self.good()])
        eid = c.submit("logon")
        c.process(eid, "logon")
        row = self.db.get_event(eid)
        self.assertEqual(row["status"], "success")
        self.assertTrue(row["image_path"].endswith("PCGuardian_2026-12-12_16-30-45.jpg"))
        self.assertEqual(len(row["sha256"]), 64)
        self.assertEqual(len(self.notices), 1)

    def test_retry_then_success(self):
        c = self.make([self.bad(), self.bad(), self.good()])
        eid = c.submit("unlock")
        c.process(eid, "unlock")
        self.assertEqual(self.db.get_event(eid)["status"], "success")
        self.assertEqual(self.db.get_event(eid)["attempts"], 3)
        self.assertEqual(self.sleeps, [4, 12])

    def test_failure_is_logged_not_claimed_as_success(self):
        c = self.make([self.bad()] * 3)
        eid = c.submit("resume")
        c.process(eid, "resume")
        row = self.db.get_event(eid)
        self.assertEqual(row["status"], "failed")
        self.assertIn("No camera", row["reason"])
        self.assertIsNone(row["image_path"])

    def test_duplicate_notifications_within_cooldown_ignored(self):
        c = self.make([])
        self.assertIsNotNone(c.submit("resume"))
        self.clock[0] = 5
        self.assertIsNone(c.submit("resume"))  # e.g. second resume notification
        self.assertIsNotNone(c.submit("unlock"))  # different event kind is independent
        self.clock[0] = 31
        self.assertIsNotNone(c.submit("resume"))  # cooldown elapsed

    def test_paused_and_toggles_and_incomplete_setup(self):
        c = self.make([])
        self.cfg["paused"] = True
        self.assertIsNone(c.submit("logon"))
        self.cfg["paused"] = False
        self.cfg["capture_on_unlock"] = False
        self.assertIsNone(c.submit("unlock"))
        self.cfg["setup_complete"] = False
        self.assertIsNone(c.submit("logon"))

    def test_disk_full_recorded_as_failure(self):
        self.cfg["min_free_mb"] = 10 ** 9
        c = self.make([self.good()])
        eid = c.submit("logon")
        c.process(eid, "logon")
        row = self.db.get_event(eid)
        self.assertEqual(row["status"], "failed")
        self.assertIn("full", row["reason"].lower())

    def test_worker_thread_end_to_end(self):
        import time
        c = self.make([self.good()])
        c.start()
        eid = c.submit("logon")
        for _ in range(100):
            if self.db.get_event(eid)["status"] != "pending":
                break
            time.sleep(0.05)
        c.stop()
        self.assertEqual(self.db.get_event(eid)["status"], "success")


if __name__ == "__main__":
    unittest.main()
