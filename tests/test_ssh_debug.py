"""scripts/ssh_debug.sh must never print the real address, account or key path of .env."""
import os, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SshDebugTests(unittest.TestCase):
    def test_values_never_printed(self):
        env = dict(os.environ, PIDOG_HOST="203.0.113.77", PIDOG_SSH_USER="secretuser", PIDOG_SSH_KEY="/nonexistent/secretkey")
        r = subprocess.run(["bash", str(ROOT / "scripts" / "ssh_debug.sh")], env=env, capture_output=True, text=True, timeout=90)
        out = r.stdout + r.stderr
        for value in ("203.0.113.77", "secretuser", "secretkey"):
            self.assertNotIn(value, out)
        self.assertIn("== 5. what it means", out)


if __name__ == "__main__":
    unittest.main()
