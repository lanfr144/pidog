import importlib.util
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import infra_guard  # noqa: E402
import check_secrets  # noqa: E402


HOST = ".".join(("192", "168", "7", "7"))   # built at run time: the history cleaning rewrites private IP literals
OTHER = ".".join(("10", "0", "0", "9"))
ENV = {"PIDOG_HOST": HOST, "PIDOG_SSH_USER": "robot_user", "SCHOOL_BASE_URL": "http://ai.example.test:4000/v1",
       "TAIGA_URL": "https://tg.example.test", "SCHOOL_API_KEY": "", "PIDOG_BASE_URL": ""}


class InfraGuard(unittest.TestCase):
    def setUp(self):
        # the real values of the owner's .env may be exported in the shell (set -a; . ./.env): they must not leak into the tests
        patcher = mock.patch.dict(os.environ, {}, clear=False)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in infra_guard.SENSITIVE:
            os.environ.pop(name, None)

    def test_values_and_url_hosts_are_watched_empty_ones_are_not(self):
        v = infra_guard.sensitive_values(ENV)
        self.assertEqual(set(v), {"PIDOG_HOST", "PIDOG_SSH_USER", "SCHOOL_BASE_URL", "TAIGA_URL"})
        self.assertIn("ai.example.test", v["SCHOOL_BASE_URL"])

    def test_find_names_never_values(self):
        v = infra_guard.sensitive_values(ENV)
        hits = infra_guard.find(f"ssh robot_user@{HOST} and http://ai.example.test:4000", v)
        self.assertIn("PIDOG_HOST", hits)
        self.assertIn("PIDOG_SSH_USER", hits)
        self.assertIn("SCHOOL_BASE_URL", hits)
        self.assertIn("private IP address", hits)
        self.assertEqual(infra_guard.find("nothing here, ip 8.8.8.8, 127.0.0.1", v), [])

    def test_scrub(self):
        v = infra_guard.sensitive_values(ENV)
        out = infra_guard.scrub(f"ssh robot_user@{HOST} -> http://ai.example.test:4000/v1 and {OTHER}", v)
        self.assertEqual(out, "ssh ${PIDOG_SSH_USER}@${PIDOG_HOST} -> ${SCHOOL_BASE_URL} and <private-ip>")

    def test_read_env_ignores_comments_and_quotes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ".env"
            p.write_text('# c\nPIDOG_HOST="1.2.3.4"\nexport X=1\n', encoding="utf-8")
            self.assertEqual(infra_guard.read_env(p), {"PIDOG_HOST": "1.2.3.4", "X": "1"})

    def test_check_secrets_flags_infra_in_tracked_text_and_history(self):
        v = infra_guard.sensitive_values(ENV)
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.md").write_text(f"ok\nhost {HOST}\n", encoding="utf-8")
            old = check_secrets.ROOT
            check_secrets.ROOT = Path(d)
            try:
                report = check_secrets.scan_files(["a.md"], v)
            finally:
                check_secrets.ROOT = old
        self.assertTrue(any("a.md:2: PIDOG_HOST (belongs in .env)" in r for r in report))
        self.assertNotIn(HOST, str(report))
        log = "@@abc\n+++ b/x.md\n+user robot_user\n"
        self.assertEqual(check_secrets.scan_log(log, v), ["history abc x.md: PIDOG_SSH_USER (belongs in .env)"])

    def test_replace_file_for_filter_repo(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env"
            env.write_text(f"PIDOG_HOST={HOST}\n", encoding="utf-8")
            out = Path(d) / "r.txt"
            self.assertEqual(infra_guard.main(["--env", str(env), "--replace-file", str(out)]), 0)
            text = out.read_text(encoding="utf-8")
            self.assertIn(HOST + "==>${PIDOG_HOST}", text)
            self.assertIn("regex:", text)

    def test_scrub_files_in_place(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env"
            env.write_text(f"PIDOG_HOST={HOST}\nPIDOG_SSH_USER=robot_user\n", encoding="utf-8")
            f = Path(d) / "README.md"
            f.write_text(f"ssh robot_user@{HOST}\nother {OTHER}\n", encoding="utf-8")
            self.assertEqual(infra_guard.main(["--env", str(env), "--scrub", str(f)]), 0)
            self.assertEqual(f.read_text(encoding="utf-8"), "ssh ${PIDOG_SSH_USER}@${PIDOG_HOST}\nother <private-ip>\n")

    def test_filter_hides_values_line_by_line(self):
        with tempfile.TemporaryDirectory() as d:
            env = Path(d) / ".env"
            env.write_text(f"PIDOG_HOST={HOST}\nSCHOOL_API_KEY=sk-secret-value-123\n", encoding="utf-8")
            old_in, old_out = sys.stdin, sys.stdout
            sys.stdin, sys.stdout = io.StringIO(f"ssh to {HOST} key sk-secret-value-123\nplain 8.8.8.8\n"), io.StringIO()
            try:
                code = infra_guard.main(["--env", str(env), "--filter"])
                out = sys.stdout.getvalue()
            finally:
                sys.stdin, sys.stdout = old_in, old_out
        self.assertEqual(code, 0)
        self.assertEqual(out, "ssh to ${PIDOG_HOST} key ${SCHOOL_API_KEY}\nplain 8.8.8.8\n")
        self.assertNotIn("sk-secret", out)


if __name__ == "__main__":
    unittest.main()
