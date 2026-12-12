import os
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

from tests.helpers import TempHomeCase
from pcguardian.storage import evidence, retention
from pcguardian.storage.db import EventDB


class EvidenceTests(TempHomeCase):
    def test_validate_folder_ok_creates_and_cleans_probe(self):
        target = self.tmp / "new" / "evidence"
        ok, _ = evidence.validate_folder(target)
        self.assertTrue(ok)
        self.assertEqual(list(target.iterdir()), [])

    def test_validate_folder_rejects_file_and_blank(self):
        f = self.tmp / "afile"
        f.write_text("x")
        self.assertFalse(evidence.validate_folder(f)[0])
        self.assertFalse(evidence.validate_folder("  ")[0])

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "needs non-root POSIX")
    def test_validate_folder_unwritable(self):
        d = self.tmp / "ro"
        d.mkdir()
        d.chmod(0o500)
        try:
            self.assertFalse(evidence.validate_folder(d)[0])
        finally:
            d.chmod(0o700)

    def test_filename_format_and_no_overwrite(self):
        when = datetime(2026, 12, 12, 16, 30, 45)
        p1, h1 = evidence.save_jpeg(self.tmp, b"one", when, min_free_mb=0)
        p2, h2 = evidence.save_jpeg(self.tmp, b"two", when, min_free_mb=0)
        self.assertEqual(p1.name, "PCGuardian_2026-12-12_16-30-45.jpg")
        self.assertEqual(p2.name, "PCGuardian_2026-12-12_16-30-45_1.jpg")
        self.assertEqual(p1.read_bytes(), b"one")
        self.assertEqual(h1, evidence.sha256_file(p1))
        self.assertNotEqual(h1, h2)

    def test_low_disk_space_is_reported(self):
        with self.assertRaises(evidence.EvidenceError) as cm:
            evidence.save_jpeg(self.tmp, b"x", min_free_mb=10 ** 9)
        self.assertIn("full", str(cm.exception).lower())

    def test_disk_full_during_write(self):
        import errno
        real_open = open

        def fake_open(path, mode="r", *a, **k):
            if "x" in mode:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real_open(path, mode, *a, **k)

        with mock.patch("builtins.open", fake_open):
            with self.assertRaises(evidence.EvidenceError) as cm:
                evidence.save_jpeg(self.tmp, b"x", min_free_mb=0)
        self.assertIn("full", str(cm.exception).lower())

    def test_verify_states(self):
        p, h = evidence.save_jpeg(self.tmp, b"data", min_free_mb=0)
        self.assertEqual(evidence.verify(p, h), "ok")
        self.assertEqual(evidence.verify(p, None), "unverified")
        p.write_bytes(b"tampered")
        self.assertEqual(evidence.verify(p, h), "modified")
        p.unlink()
        self.assertEqual(evidence.verify(p, h), "missing")


class DbAndRetentionTests(TempHomeCase):
    def setUp(self):
        super().setUp()
        self.db = EventDB(self.tmp / "e.db")
        self.folder = self.tmp / "ev"

    def _add_photo(self, when: datetime) -> Path:
        eid = self.db.add_event("logon", "pending", ts=when)
        p, h = evidence.save_jpeg(self.folder, b"img" + str(when).encode(), when, 0)
        self.db.update_event(eid, status="success", image_path=str(p), sha256=h)
        return p

    def test_event_lifecycle(self):
        eid = self.db.add_event("unlock", "pending")
        self.db.update_event(eid, status="failed", reason="no camera", attempts=3)
        row = self.db.get_event(eid)
        self.assertEqual((row["status"], row["reason"], row["attempts"]), ("failed", "no camera", 3))
        with self.assertRaises(ValueError):
            self.db.update_event(eid, ts="x")

    def test_stale_pending_marked_failed(self):
        eid = self.db.add_event("logon", "pending")
        self.assertEqual(self.db.fail_stale_pending(), 1)
        self.assertEqual(self.db.get_event(eid)["status"], "failed")

    def test_retention_days(self):
        now = datetime(2026, 12, 12, 12, 0, 0)
        old = self._add_photo(now - timedelta(days=100))
        new = self._add_photo(now - timedelta(days=1))
        stray = self.folder / "not_ours.jpg"
        stray.write_bytes(b"x")
        removed = retention.apply(self.db, {"retention_mode": "days", "retention_days": 30}, now)
        self.assertEqual(removed, 1)
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())
        self.assertTrue(stray.exists(), "retention must never touch files it did not record")
        self.assertEqual(len(self.db.list_images()), 1)

    def test_retention_count_and_off(self):
        base = datetime(2026, 1, 1)
        files = [self._add_photo(base + timedelta(hours=i)) for i in range(5)]
        self.assertEqual(retention.apply(self.db, {"retention_mode": "off"}), 0)
        self.assertEqual(retention.apply(self.db, {"retention_mode": "count", "retention_max_photos": 2}), 3)
        self.assertEqual([f.exists() for f in files], [False, False, False, True, True])


if __name__ == "__main__":
    unittest.main()
