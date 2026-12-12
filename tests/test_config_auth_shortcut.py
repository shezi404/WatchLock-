import json
import unittest

from tests.helpers import TempHomeCase
from pcguardian.core import auth, config, paths
from pcguardian.core.shortcut import ShortcutError, parse


class ConfigTests(TempHomeCase):
    def test_defaults_when_missing(self):
        cfg = config.load()
        self.assertFalse(cfg["setup_complete"])
        self.assertEqual(cfg["shortcut"], "CTRL + SHIFT + ALT + V")

    def test_persistence_roundtrip(self):
        cfg = config.load()
        cfg.update(setup_complete=True, evidence_dir="X:/evidence", paused=True)
        config.save(cfg)
        again = config.load()
        self.assertTrue(again["setup_complete"])
        self.assertEqual(again["evidence_dir"], "X:/evidence")
        self.assertTrue(again["paused"])

    def test_new_defaults_merge_into_old_file(self):
        paths.config_path().write_text(json.dumps({"setup_complete": True}), encoding="utf-8")
        cfg = config.load()
        self.assertTrue(cfg["setup_complete"])
        self.assertIn("cooldown_seconds", cfg)

    def test_corrupt_file_is_backed_up_and_defaults_used(self):
        paths.config_path().write_text("{not json", encoding="utf-8")
        cfg = config.load()
        self.assertFalse(cfg["setup_complete"])
        self.assertTrue(paths.config_path().with_suffix(".corrupt").exists())

    def test_save_leaves_no_temp_files(self):
        config.save(config.load())
        leftovers = [p for p in paths.app_data_dir().iterdir() if p.suffix == ".tmp"]
        self.assertEqual(leftovers, [])


class AuthTests(TempHomeCase):
    def test_hash_and_verify(self):
        rec = auth.make_record("hunter22")
        self.assertNotIn("hunter22", json.dumps(rec))
        self.assertTrue(auth.verify("hunter22", rec))
        self.assertFalse(auth.verify("hunter23", rec))
        self.assertFalse(auth.verify("x", None))

    def test_salts_differ(self):
        self.assertNotEqual(auth.make_record("1234")["salt"], auth.make_record("1234")["salt"])

    def test_password_rules(self):
        self.assertFalse(auth.validate_new_password("abc")[0])
        self.assertTrue(auth.validate_new_password("1234")[0])

    def test_lockout_after_five_failures_and_reset(self):
        p = paths.auth_state_path()
        for i in range(4):
            self.assertEqual(auth.record_failure(p, now=1000.0), 0)
        self.assertGreater(auth.record_failure(p, now=1000.0), 0)
        self.assertGreater(auth.lock_remaining(p, now=1010.0), 0)
        self.assertEqual(auth.lock_remaining(p, now=1000.0 + auth.LOCK_SECONDS + 1), 0)
        auth.record_success(p)
        self.assertEqual(auth.lock_remaining(p, now=1000.0), 0)


class ShortcutTests(unittest.TestCase):
    def test_default(self):
        sc = parse("CTRL + SHIFT + ALT + V")
        self.assertEqual(sc.modifiers, 0x2 | 0x4 | 0x1)
        self.assertEqual(sc.vk, ord("V"))
        self.assertEqual(sc.text, "CTRL + SHIFT + ALT + V")

    def test_normalises_case_order_and_separators(self):
        self.assertEqual(parse("alt+ctrl g").text, "CTRL + ALT + G")

    def test_function_keys_and_digits(self):
        self.assertEqual(parse("ctrl+alt+F5").vk, 0x74)
        self.assertEqual(parse("ctrl+alt+7").vk, ord("7"))

    def test_rejections(self):
        for bad in ("", "V", "CTRL + V", "CTRL + ALT", "CTRL + ALT + V + B", "WIN + CTRL + V",
                    "CTRL + ALT + ENTER", "CTRL + ALT + F13"):
            with self.assertRaises(ShortcutError, msg=bad):
                parse(bad)


if __name__ == "__main__":
    unittest.main()
