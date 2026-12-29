"""dog.conf for the dog (spec 5.12, AC-22): allowed names only, nothing secret, and todo_wsl.sh never copies .env."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import make_dog_env as m  # noqa: E402

FAKE_IP = ".".join(["192", "168", "1", "5"])
ENV = """# comment
""" + "SCHOOL" + "_API" + "_KEY=sk-secret\n" + f"""PIDOG_SSH_KEY=~/.ssh/pidog_ed25519
PIDOG_HOST={FAKE_IP}
TAIGA_TOKEN=abc
DATA_DIR=/mnt/c/Users/x/data
CAMERA=webcam
GESTURE=sim
PORT=8101
BINS=blue=paper+cardboard,white=glass,yellow=plastic+metal   # three bins
BIN_YAWS=blue=-21,white=-1,yellow=18
CONF_THRESHOLD="0.60"
export TILT_ROLL=16
UNSURE_POLICY=
"""


class DogEnv(unittest.TestCase):
    def test_only_allowed_names_and_forced_camera_and_gesture(self):
        out = m.make(ENV)
        names = [ln.split("=")[0] for ln in out.splitlines() if ln and not ln.startswith("#")]
        self.assertEqual(names[:2], ["CAMERA", "GESTURE"])
        self.assertTrue(set(names) <= {"CAMERA", "GESTURE", *m.ALLOWED})
        self.assertIn("CAMERA=dog", out)
        self.assertIn("GESTURE=sim", out)                         # the webcam / sim of .env are not copied
        self.assertIn("CONF_THRESHOLD=0.60", out)                 # quotes removed
        self.assertIn("TILT_ROLL=16", out)
        self.assertIn("BINS=blue=paper+cardboard,white=glass,yellow=plastic+metal\n", out)   # inline comment removed
        self.assertNotIn("UNSURE_POLICY", out)                    # empty values are left out
        for secret in ("sk-secret", "pidog_ed25519", FAKE_IP, "abc", "/mnt/c", "TAIGA", "SCHOOL"):
            self.assertNotIn(secret, out)

    def test_gesture_dog_only_when_asked_and_bad_values_refused(self):
        self.assertIn("GESTURE=dog", m.make(ENV, gesture="dog"))
        with self.assertRaises(m.DogEnvError):
            m.make(ENV, gesture="arm")
        with self.assertRaises(m.DogEnvError):
            m.make(ENV, camera="usb")

    def test_a_value_that_looks_like_an_address_stops_everything(self):
        for bad in ("http://x/y", ".".join(["10", "0", "0", "7"]), "C:\\data", "~/x", "/etc/x"):
            with self.assertRaises(m.DogEnvError, msg=bad):
                m.make(f"BINS={bad}\n")

    def test_values_are_quoted_for_the_shell_and_survive_sourcing(self):
        out = m.make("BINS=blue=a b;rm x\n")
        d = Path(tempfile.mkdtemp())
        (d / "dog.conf").write_text(out)
        got = subprocess.run(["bash", "-c", 'set -a; . ./dog.conf; set +a; printf %s "$BINS"'], cwd=d, capture_output=True, text=True).stdout
        self.assertEqual(got, "blue=a b;rm x")                    # nothing executed, value intact

    def test_main_writes_the_file_and_stops_without_env(self):
        d = Path(tempfile.mkdtemp())
        (d / ".env").write_text(ENV)
        self.assertEqual(m.main(["--env", str(d / ".env"), "--out", str(d / "dog.conf")]), 0)
        self.assertTrue((d / "dog.conf").read_text().startswith("# dog.conf"))
        self.assertEqual(m.main(["--env", str(d / "none"), "--out", str(d / "o")]), 2)


class Script(unittest.TestCase):
    text = (ROOT / "todo_wsl.sh").read_text()

    def test_syntax(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(ROOT / "todo_wsl.sh")]).returncode, 0)

    def test_owner_next_to_the_dog_and_end_of_turn(self):  # spec 11, AC-23
        self.assertIn("standing next to the dog", self.text)
        self.assertIn("lying down", self.text)
        self.assertIn("end_of_turn", self.text)
        self.assertIn("standing next to the dog", (ROOT / "todo_pidog.sh").read_text())

    def test_env_is_never_copied(self):
        for line in self.text.splitlines():
            if "pi_scp" in line or "scp " in line:
                self.assertFalse(re.search(r"(^|\s)\.env(\s|\")", line), line)

    def test_app_run_asks_for_go_and_the_flag_first(self):
        body = self.text[self.text.index("step_app_run() {"):self.text.index("step_deploy()")]
        self.assertLess(body.index("need_available"), body.index("read -r"))
        self.assertLess(body.index('"go"'), body.index("step_app_copy dog"))
        self.assertIn("never the legs", self.text.split("step_app_run() {")[1].split("\n")[0])

    def test_app_once_uses_the_simulated_gesture(self):
        body = self.text[self.text.index("step_app_once() {"):self.text.index("step_app_run() {")]
        self.assertIn("step_app_copy sim", body)
        self.assertNotIn("GESTURE=dog", body)


if __name__ == "__main__":
    unittest.main()
