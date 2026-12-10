"""scripts/check_prereqs.py: DEMO=1 (demo day) refuses the external LLM; DEMO=0 (tests) allows it."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_prereqs.py"


def run(extra):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("DEMO", "LLM_", "EXTERNAL_LLM", "BINS", "LABELS", "BIN_COLORS", "BIN_YAWS", "CAMERA", "GESTURE"))}
    env.update({"CAMERA": "folder", "GESTURE": "sim", "PORT": "8101", "CONF_THRESHOLD": "0.80"})
    env.update(extra)
    out = subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True, timeout=60, cwd=ROOT)
    return out.stdout


class DemoCheck(unittest.TestCase):
    def line(self, extra, key):
        return next((x for x in run(extra).splitlines() if key in x), "")

    def test_tests_mode_allows_external(self):
        self.assertIn("[OK", self.line({"EXTERNAL_LLM_API_KEY": "k"}, "DEMO=0"))

    def test_demo_needs_school_provider(self):
        self.assertIn("[FAIL", self.line({"DEMO": "1"}, "DEMO=1"))
        self.assertIn("LLM_PROVIDER must be school", self.line({"DEMO": "1", "LLM_PROVIDER": "auto"}, "DEMO=1"))

    def test_demo_refuses_external_key(self):
        line = self.line({"DEMO": "1", "LLM_PROVIDER": "school", "EXTERNAL_LLM_API_KEY": "k"}, "DEMO=1")
        self.assertIn("[FAIL", line)
        self.assertNotIn("k ", line.split("EXTERNAL_LLM_API_KEY")[-1][:3])   # the value is never printed

    def test_demo_ok(self):
        self.assertIn("[OK", self.line({"DEMO": "1", "LLM_PROVIDER": "school"}, "DEMO=1"))

    def test_bad_value(self):
        self.assertIn("[FAIL", self.line({"DEMO": "yes"}, "DEMO"))


if __name__ == "__main__":
    unittest.main()
