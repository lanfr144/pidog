"""todo_pidog.sh day1-move (spec 11, AC-24): one go, one session, head and tail only. The dog scripts are replaced by stubs that note their arguments."""
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUB = "import sys\nopen('calls.log','a').write(' '.join([sys.argv[0]]+sys.argv[1:])+'\\n')\nprint('stub', sys.argv[0])\n"


def session(inputs):
    d = Path(tempfile.mkdtemp())
    shutil.copy(ROOT / "todo_pidog.sh", d / "todo_pidog.sh")
    for n in ("dog_say.py", "dog_sweep.py", "dog_gesture.py"):
        (d / n).write_text(STUB, encoding="utf-8")
    (d / "voice").mkdir()
    bin_ = d / "bin"
    bin_.mkdir()
    sudo = bin_ / "sudo"
    sudo.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    sudo.chmod(sudo.stat().st_mode | stat.S_IEXEC)
    env = dict(os.environ, PATH=f"{bin_}:{os.environ['PATH']}")
    r = subprocess.run(["bash", "todo_pidog.sh", "day1-move"], cwd=d, input=inputs, text=True, capture_output=True, env=env, timeout=60)
    calls = (d / "calls.log").read_text().splitlines() if (d / "calls.log").exists() else []
    return r, calls


class Day1Move(unittest.TestCase):
    def test_without_go_nothing_is_called(self):
        r, calls = session("no\n")
        self.assertIn("cancelled", r.stdout)
        self.assertEqual(calls, [])

    def test_default_values_and_every_movement_has_go(self):
        r, calls = session("go\n\n\n\n\n\n")          # go, sweep ready, 3 bins confirmed, tilt confirmed
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("BIN_YAWS=blue=-20,white=0,yellow=20", r.stdout)
        self.assertIn("TILT_ROLL=16", r.stdout)
        self.assertTrue(any(c.startswith("dog_say.py") for c in calls))
        self.assertTrue(any(c.startswith("dog_sweep.py --go") for c in calls))
        for c in calls:
            self.assertIn("--go", c, c)                 # a stub call without --go would be a dry run: never wanted here
            self.assertNotIn("Pidog", c)

    def test_owner_can_change_a_yaw_and_a_bad_number_is_refused(self):
        r, calls = session("go\ns\n-12\n\n99\n5\n\n\n\n")   # sweep skipped, blue -12 then ok, white 99 refused then 5 then ok, yellow ok, tilt ok
        self.assertIn("BIN_YAWS=blue=-12,white=5,yellow=20", r.stdout)
        self.assertIn("not a number between -35 and 35", r.stdout + r.stderr)
        self.assertFalse(any(c.startswith("dog_sweep.py") for c in calls))

    def test_skip_a_bin(self):
        r, calls = session("go\ns\n\ns\n\n\n")           # sweep skipped, blue ok, white skipped, yellow ok, tilt ok
        self.assertIn("white=skip", r.stdout)
        self.assertIn("white: skipped", r.stdout)


class Wiring(unittest.TestCase):
    def test_wsl_script_has_move_session_with_end_of_turn(self):
        text = (ROOT / "todo_wsl.sh").read_text(encoding="utf-8")
        self.assertIn("move-session) step_move_session", text)
        self.assertIn("remote day1-move", text)
        i = text.index("step_move_session() {")
        self.assertIn("end_of_turn", text[i:i + 400])
        self.assertIn("need_available", text[i:i + 300])
        self.assertEqual(subprocess.run(["bash", "-n", str(ROOT / "todo_wsl.sh")]).returncode, 0)
        self.assertEqual(subprocess.run(["bash", "-n", str(ROOT / "todo_pidog.sh")]).returncode, 0)

    def test_the_session_asks_for_the_owner_next_to_the_dog(self):
        self.assertIn("standing next to the dog", (ROOT / "todo_pidog.sh").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()


class ModelFolder(unittest.TestCase):
    """spec 12: the model trained with CRAB photos goes to models/dog/ (ignored by Git); todo_wsl.sh copies it from there."""

    def test_models_dog_is_ignored_by_git_and_used_by_the_copy(self):
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
        self.assertIn("models/dog/", ignore)
        self.assertIn("models/all/", ignore)
        sh = (ROOT / "todo_wsl.sh").read_text(encoding="utf-8")
        self.assertIn("models/dog/recycling.onnx", sh)
        self.assertEqual(sh.count("MD=$(model_dir)"), 2)       # copy and app-copy
        self.assertNotIn("for f in models/recycling.onnx models/classes.json", sh)
