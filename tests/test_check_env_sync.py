import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_env_sync  # noqa: E402


class EnvSync(unittest.TestCase):
    def write(self, d, name, text):
        p = Path(d) / name
        p.write_text(text, encoding="utf-8")
        return p

    def test_in_sync_ignores_values_and_comments(self):
        with tempfile.TemporaryDirectory() as d:
            ex = self.write(d, "ex", "# c\nA=1\nB=\n")
            env = self.write(d, "env", "B=secret-value\nexport A=2\n")
            self.assertEqual(check_env_sync.compare(env, ex), ([], [], []))

    def test_differences_and_password(self):
        with tempfile.TemporaryDirectory() as d:
            ex = self.write(d, "ex", "A=1\nB=\n")
            env = self.write(d, "env", "A=1\nPIDOG_SSH_PASSWORD=x\n")
            self.assertEqual(check_env_sync.compare(env, ex), (["B"], ["PIDOG_SSH_PASSWORD"], ["PIDOG_SSH_PASSWORD"]))

    def test_passwd_is_forbidden_too(self):
        with tempfile.TemporaryDirectory() as d:
            ex = self.write(d, "ex", "PIDOG_SSH_PASSWD=\n")
            env = self.write(d, "env", "PIDOG_SSH_PASSWD=x\n")
            self.assertEqual(check_env_sync.compare(env, ex), ([], [], ["PIDOG_SSH_PASSWD"]))

    def test_example_of_repo_has_no_password_and_unique_names(self):
        ex = ROOT / ".env.example"
        n = check_env_sync.names(ex)
        self.assertEqual(len(n), len(set(n)), "duplicate name in .env.example")
        self.assertFalse([x for x in n if "PASSWORD" in x.upper() or "PASSWD" in x.upper()])

    def test_every_setting_in_config_is_in_example(self):
        n = set(check_env_sync.names(ROOT / ".env.example"))
        for needed in ("CAMERA", "GESTURE", "PORT", "CONF_THRESHOLD", "UNSURE_POLICY", "ARM_URL", "PIDOG_MAX_SPEED",
                       "PIDOG_HEAD_YAW_LIMIT", "PIDOG_HEAD_PITCH_LIMIT", "SCHOOL_BASE_URL", "SCHOOL_API_KEY", "PIDOG_SSH_KEY"):
            self.assertIn(needed, n)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            ex = self.write(d, "ex", "A=1\n")
            ok = self.write(d, "ok", "A=2\n")
            bad = self.write(d, "bad", "A=2\nB=3\n")
            run = lambda a, b: subprocess.run([sys.executable, str(ROOT / "scripts/check_env_sync.py"), str(a), str(b)], capture_output=True, text=True)
            self.assertEqual(run(ok, ex).returncode, 0)
            r = run(bad, ex)
            self.assertEqual(r.returncode, 1)
            self.assertNotIn("3", r.stdout.replace("B", ""))  # values never printed
            self.assertEqual(run(Path(d) / "nope", ex).returncode, 2)


if __name__ == "__main__":
    unittest.main()
