import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class StatusScriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        (self.repo / "scripts").mkdir()
        shutil.copy(ROOT / "scripts" / "pidog_status.sh", self.repo / "scripts")

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run(["bash", str(self.repo / "scripts" / "pidog_status.sh"), *args],
                              capture_output=True, text=True)

    def test_get_set(self):
        self.assertEqual(self.run_script("get").stdout.strip(), "unavailable")
        self.assertEqual(self.run_script("set", "available").returncode, 0)
        self.assertEqual(self.run_script("get").stdout.strip(), "available")
        self.assertEqual((self.repo / "PIDOG_STATUS").read_bytes(), b"available\n")  # LF, no CR
        self.run_script("set", "unavailable")
        self.assertEqual(self.run_script("get").stdout.strip(), "unavailable")

    def test_bad_usage(self):
        self.assertEqual(self.run_script("set", "yes").returncode, 2)
        self.assertEqual(self.run_script().returncode, 2)
        (self.repo / "PIDOG_STATUS").write_text("whatever")
        self.assertEqual(self.run_script("get").stdout.strip(), "unavailable")


if __name__ == "__main__":
    unittest.main()
