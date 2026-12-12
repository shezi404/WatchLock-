import importlib
import os
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from pcguardian import __version__
from pcguardian.agent import events
from pcguardian.setup import installer_steps, task_scheduler

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = [
    "README.md", "LICENSE", ".gitignore", "CONTRIBUTING.md", "requirements.txt", "pyproject.toml",
    "installer/pcguardian.iss", "installer/build.ps1", "packaging/pcguardian.spec", "packaging/entry.py",
    ".github/workflows/build.yml", "assets/icon.ico", "assets/make_icon.py",
    "docs/INSTALL.md", "docs/TESTING.md", "docs/TROUBLESHOOTING.md", "docs/SECURITY.md", "docs/LIMITATIONS.md",
]

CORE_MODULES = [
    "pcguardian.core.config", "pcguardian.core.auth", "pcguardian.core.shortcut", "pcguardian.core.paths",
    "pcguardian.core.proc", "pcguardian.core.logging_setup", "pcguardian.storage.db",
    "pcguardian.storage.evidence", "pcguardian.storage.retention", "pcguardian.storage.acl",
    "pcguardian.camera.capture", "pcguardian.camera.detect", "pcguardian.agent.capture_queue",
    "pcguardian.agent.hotkey", "pcguardian.agent.events", "pcguardian.agent.main",
    "pcguardian.setup.task_scheduler", "pcguardian.setup.banner", "pcguardian.setup.installer_steps",
    "pcguardian.__main__",
]


class ProjectTests(unittest.TestCase):
    def test_required_files_exist(self):
        missing = [f for f in REQUIRED_FILES if not (ROOT / f).exists()]
        self.assertEqual(missing, [])

    def test_core_modules_import(self):
        for m in CORE_MODULES:
            importlib.import_module(m)

    def test_ui_modules_compile(self):
        for f in (ROOT / "src/pcguardian/ui").glob("*.py"):
            compile(f.read_text(encoding="utf-8"), str(f), "exec")

    def test_version_consistent(self):
        self.assertIn(f'version = "{__version__}"', (ROOT / "pyproject.toml").read_text())
        self.assertIn(f'#define MyAppVersion "{__version__}"', (ROOT / "installer/pcguardian.iss").read_text())

    def test_task_xml_is_valid_and_escaped(self):
        xml = task_scheduler.build_task_xml(r"C:\Program Files\PC & Guardian\PCGuardian.exe", "--agent", r"PC\me")
        root = ET.fromstring(xml.replace('encoding="UTF-16"', 'encoding="UTF-8"'))
        ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
        self.assertIn("&", root.find(".//t:Command", ns).text)
        self.assertIsNotNone(root.find(".//t:LogonTrigger", ns))

    def test_event_classification(self):
        self.assertEqual(events.classify_session_change(events.WTS_SESSION_UNLOCK), "unlock")
        self.assertEqual(events.classify_session_change(0x7), None)  # lock is not captured
        self.assertEqual(events.classify_power(events.PBT_APMRESUMEAUTOMATIC), "resume")
        self.assertEqual(events.classify_power(events.PBT_APMRESUMESUSPEND), "resume")
        self.assertIsNone(events.classify_power(0x4))  # suspend

    @unittest.skipIf(os.name == "nt", "checks the non-Windows guard")
    def test_installer_steps_refuse_non_windows(self):
        self.assertFalse(installer_steps.check_system().ok)
        ok, _ = task_scheduler.register("x", ["--agent"])
        self.assertFalse(ok)

    def test_installer_steps_runner_stops_on_fatal(self):
        seen = []
        results = installer_steps.run_all(str(ROOT / "nonexistent_\0bad"), lambda i, n, l, r: seen.append(l))
        self.assertTrue(results)  # at least the first step ran and reported
        if os.name != "nt":
            self.assertEqual(len(results), 1)  # fatal first step stops the sequence


if __name__ == "__main__":
    unittest.main()
