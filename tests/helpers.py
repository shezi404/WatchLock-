import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


class TempHomeCase(unittest.TestCase):
    """Gives each test an isolated PCGUARDIAN_HOME and scratch directory."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pcg_test_"))
        self._old = os.environ.get("PCGUARDIAN_HOME")
        os.environ["PCGUARDIAN_HOME"] = str(self.tmp / "home")
        self.addCleanup(self._cleanup)

    def _cleanup(self):
        if self._old is None:
            os.environ.pop("PCGUARDIAN_HOME", None)
        else:
            os.environ["PCGUARDIAN_HOME"] = self._old
        shutil.rmtree(self.tmp, ignore_errors=True)
