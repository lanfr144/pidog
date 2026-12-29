"""scripts/taiga_update.py with a fake Taiga: dry run changes nothing, --go closes/comments/creates, a second run repeats nothing."""
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import taiga_update  # noqa: E402


class FakeTaiga:
    def __init__(self):
        self.tasks = {1: {"id": 101, "version": 3, "subject": "open one", "status_extra_info": {"is_closed": False}},
                      2: {"id": 102, "version": 1, "subject": "already closed", "status_extra_info": {"is_closed": True}},
                      3: {"id": 103, "version": 2, "subject": "to comment", "status_extra_info": {"is_closed": False}}}
        self.calls = []

    def __call__(self, base, path, token, method="GET", body=None):
        self.calls.append((method, path, body))
        if path.startswith("/task-statuses"):
            return [{"id": 5, "is_closed": False, "order": 1}, {"id": 9, "is_closed": True, "order": 4}, {"id": 8, "is_closed": True, "order": 2}]
        if path.startswith("/tasks/by_ref"):
            ref = int(path.split("ref=")[1].split("&")[0])
            if ref not in self.tasks:
                raise urllib.error.HTTPError(path, 404, "no", {}, None)
            return self.tasks[ref]
        if path.startswith("/userstories/by_ref"):
            return {"id": 777}
        return {}

    def writes(self):
        return [c for c in self.calls if c[0] in ("PATCH", "POST")]


PLAN = {"id": "t1", "close": {"1": "done", "2": "done"}, "comment": {"3": "note"},
        "create": [{"story": 61, "subject": "new task", "description": "d", "close": True}]}


class Update(unittest.TestCase):
    def run_plan(self, fake, go, state):
        lines = []
        r = taiga_update.run(taiga_update.Plan(PLAN), "http://x", "20", "tok", go, state, call=fake, out=lines.append)
        return r, "\n".join(lines)

    def test_dry_run_changes_nothing_and_writes_no_state(self):
        fake, state = FakeTaiga(), Path(tempfile.mkdtemp()) / "s.json"
        (done, skipped, failed), text = self.run_plan(fake, False, state)
        self.assertEqual(fake.writes(), [])
        self.assertFalse(state.exists())
        self.assertIn("WOULD close", text)
        self.assertEqual((done, skipped, failed), (3, 1, 0))      # task 2 is already closed -> skipped

    def test_go_closes_comments_creates_once(self):
        fake, state = FakeTaiga(), Path(tempfile.mkdtemp()) / "s.json"
        self.run_plan(fake, True, state)
        w = {(m, p): b for m, p, b in fake.writes()}
        self.assertEqual(w[("PATCH", "/tasks/101")], {"version": 3, "comment": "done", "status": 8})   # first closed status by order
        self.assertEqual(w[("PATCH", "/tasks/103")], {"version": 2, "comment": "note"})                  # comment only, status untouched
        self.assertNotIn(("PATCH", "/tasks/102"), w)
        created = w[("POST", "/tasks")]
        self.assertEqual((created["user_story"], created["project"], created["status"]), (777, 20, 8))
        n = len(fake.writes())
        self.run_plan(fake, True, state)                          # second run: nothing repeated
        self.assertEqual(len(fake.writes()), n)

    def test_failure_is_reported_and_others_continue(self):
        fake = FakeTaiga()
        del fake.tasks[1]
        (done, skipped, failed), text = self.run_plan(fake, True, Path(tempfile.mkdtemp()) / "s.json")
        self.assertEqual(failed, 1)
        self.assertIn("FAILED", text)
        self.assertEqual(done, 2)

    def test_insecure_context_skips_the_certificate_check_only_when_asked(self):
        import export_taiga
        import ssl
        self.assertIsNone(export_taiga.SSL_CONTEXT)                  # default: normal verification
        ctx = export_taiga.insecure_context()
        self.assertEqual((ctx.check_hostname, ctx.verify_mode), (False, ssl.CERT_NONE))

    def test_certificate_error_names_the_remedy(self):
        def bad(*a, **k):
            raise urllib.error.URLError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate has expired")
        lines = []
        taiga_update.run(taiga_update.Plan({"id": "c", "close": {"1": "x"}}), "http://x", "20", "t", False, Path(tempfile.mkdtemp()) / "s", call=bad, out=lines.append)
        self.assertIn("add --insecure", "\n".join(lines))

    def test_bad_plans_are_refused(self):
        with self.assertRaises(ValueError):
            taiga_update.Plan({"close": {}})
        with self.assertRaises(ValueError):
            taiga_update.Plan({"id": "x", "close": {"1": "a"}, "comment": {"1": "b"}})
        with self.assertRaises(ValueError):
            taiga_update.Plan({"id": "x", "create": [{"subject": "s"}]})

    def test_the_real_plan_file_is_valid_and_has_no_address_or_key(self):
        text = (ROOT / "docs" / "taiga_updates" / "2026-12-27.json").read_text(encoding="utf-8")
        plan = taiga_update.Plan(json.loads(text))
        self.assertGreater(len(plan.close), 20)
        self.assertNotIn("http", text.lower())
        self.assertNotIn("bearer", text.lower())
        self.assertNotIn("taiga_token", text.lower())
        tasks = {t["ref"] for t in json.loads((ROOT / "docs" / "taiga" / "tasks.json").read_text(encoding="utf-8"))}
        for r in list(plan.close) + list(plan.comment):
            self.assertIn(int(r), tasks, f"TG-{r} is not in the last Taiga export")
        for r in (59, 60, 54, 56):                                # not really done: never closed by the plan
            self.assertNotIn(str(r), plan.close)


class Unblock(unittest.TestCase):
    def test_unblock_clears_the_flag_with_a_comment_and_skips_a_task_not_blocked(self):
        fake = FakeTaiga()
        fake.tasks[1]["is_blocked"] = True
        fake.tasks[3]["is_blocked"] = False
        plan = taiga_update.Plan({"id": "u1", "unblock": {"1": "servo replaced", "3": "x"}})
        lines = []
        state = Path(tempfile.mkdtemp()) / "s.json"
        done, skipped, failed = taiga_update.run(plan, "http://x", "20", "tok", True, state, call=fake, out=lines.append)
        w = {(m, p): b for m, p, b in fake.writes()}
        self.assertEqual(w[("PATCH", "/tasks/101")], {"version": 3, "comment": "servo replaced", "is_blocked": False, "blocked_note": ""})
        self.assertNotIn("status", w[("PATCH", "/tasks/101")])           # the status is not changed
        self.assertNotIn(("PATCH", "/tasks/103"), w)
        self.assertEqual((done, skipped, failed), (1, 1, 0))

    def test_a_task_cannot_be_unblocked_and_commented_by_the_same_plan(self):
        with self.assertRaises(ValueError):
            taiga_update.Plan({"id": "x", "unblock": {"1": "a"}, "comment": {"1": "b"}})

    def test_plan_of_2026_12_29_only_comments_and_closes_nothing(self):
        text = (ROOT / "docs" / "taiga_updates" / "2026-12-29.json").read_text(encoding="utf-8")
        plan = taiga_update.Plan(json.loads(text))
        self.assertEqual(plan.close, {})
        self.assertEqual(plan.unblock, {})                            # TG-60 was unblocked by the owner in Taiga himself
        self.assertEqual(set(plan.comment), {"54", "60", "159"})
        self.assertNotIn("http", text.lower())


class Reasons(unittest.TestCase):
    def test_http_error_shows_the_server_message_and_nothing_else(self):
        import io
        import urllib.error
        err = urllib.error.HTTPError("http://x", 400, "Bad", {}, io.BytesIO(b'{"_error_message": "Invalid token header", "x": 1}'))
        self.assertEqual(taiga_update.reason_of(err), "400 (Invalid token header)")
        err = urllib.error.HTTPError("http://x", 401, "No", {}, io.BytesIO(b"not json"))
        self.assertEqual(taiga_update.reason_of(err), 401)
        self.assertEqual(taiga_update.reason_of(urllib.error.URLError("CERTIFICATE_VERIFY_FAILED")), "certificate refused: add --insecure")

    def test_token_quotes_are_removed(self):
        import export_taiga
        with mock.patch.dict(os.environ, {"TAIGA_TOKEN": ' "abc" '}):
            self.assertEqual(export_taiga.get_token("http://x"), "abc")


if __name__ == "__main__":
    unittest.main()
