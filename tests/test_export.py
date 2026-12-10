import datetime
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("export_taiga", ROOT / "scripts" / "export_taiga.py")
et = importlib.util.module_from_spec(spec)
spec.loader.exec_module(et)

DATA = {
    "milestones": [{"id": 4, "name": "Sprint 1", "estimated_start": "2026-12-03", "estimated_finish": "2026-12-09"}],
    "epics": [],
    "wiki": [],
    "userstories": [
        {"id": 127, "ref": 9, "subject": "Set up the PC", "milestone": 4, "total_points": 2.0,
         "description": "Given a PC\nWhen set up\nThen it works", "status_extra_info": {"name": "New"}},
        {"id": 200, "ref": 99, "subject": "Not planned", "milestone": None, "total_points": None, "description": "",
         "status_extra_info": {"name": "New"}},
    ],
    "tasks": [
        {"id": 1, "ref": 11, "user_story": 127, "subject": "[PC] Second", "status_extra_info": {"name": "New", "is_closed": False}},
        {"id": 2, "ref": 10, "user_story": 127, "subject": "[PC] First", "status_extra_info": {"name": "Closed", "is_closed": True}},
    ],
}


class ExportTests(unittest.TestCase):
    def test_tasks_md(self):
        md = et.render_tasks_md(DATA)
        self.assertIn("## Sprint 1 (2026-12-03 to 2026-12-09)", md)
        self.assertIn("**TG-9** Set up the PC (2 pts)", md)
        self.assertLess(md.index("TG-10 [PC] First"), md.index("TG-11 [PC] Second"))  # ordered by ref
        self.assertIn("- [x] TG-10", md)
        self.assertIn("- [ ] TG-11", md)
        self.assertNotIn("Not planned", md)  # only stories placed in a sprint

    def test_checks_in_tasks_md(self):
        md = et.render_tasks_md(DATA, {"10": "ls shows the file"})
        self.assertIn("TG-10 [PC] First\n  Check: ls shows the file", md)
        self.assertIn("Check: (check to write at the start of its sprint)", md)  # TG-11 has none
        self.assertEqual(et.missing_checks(DATA, {"10": "x"}), [11])
        self.assertEqual(et.missing_checks(DATA, {"10": "x", "11": "y"}), [])

    def test_backlog_md(self):
        md = et.render_backlog(DATA)
        self.assertIn("## Sprint 1 (2026-12-03 to 2026-12-09) - 1 stories, 2 points", md)
        self.assertIn("## No sprint - 1 stories, 0 points", md)
        self.assertIn("Given a PC", md)

    def test_json_round_trip_is_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            et.save_json(DATA, folder)
            first = (folder / "tasks.json").read_text(encoding="utf-8")
            et.save_json(et.load_json(folder), folder)
            self.assertEqual(first, (folder / "tasks.json").read_text(encoding="utf-8"))  # same bytes: clean diffs
            self.assertEqual(json.loads(first)[0]["ref"], 10)
            self.assertNotIn(b"\r", (folder / "tasks.json").read_bytes())

    def test_secrets_not_in_source(self):
        src = (ROOT / "scripts" / "export_taiga.py").read_text(encoding="utf-8")
        self.assertNotIn("print(token", src)


class DailyBackupTests(unittest.TestCase):
    def test_name_has_the_day_of_the_week_0_to_6(self):
        # 2026-12-06 is a Sunday: 0 ... 2026-12-12 is a Saturday: 6 (the same number as `date +%w`)
        names = [et.backup_folder(Path("b"), datetime.date(2026, 12, 6 + i)).name for i in range(7)]
        self.assertEqual(names, [f"taiga_{i}" for i in range(7)])
        self.assertEqual(et.backup_folder(Path("b"), datetime.date(2026, 12, 13)).name, "taiga_0")   # a week later: same folder

    def test_backup_writes_only_json_and_touches_no_repository_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tasks_md = ROOT / "specs" / "tasks.md"
            before = tasks_md.read_bytes()
            old_fetch, old_argv, old_url = et.fetch_all, sys.argv, os.environ.get("TAIGA_URL")
            et.fetch_all = lambda base, project: json.loads(json.dumps(DATA))
            sys.argv = ["export_taiga.py", "--backup-dir", tmp]
            os.environ["TAIGA_URL"] = "https://taiga.invalid"
            try:
                et.main()
            finally:
                et.fetch_all, sys.argv = old_fetch, old_argv
                if old_url is None:
                    os.environ.pop("TAIGA_URL")
                else:
                    os.environ["TAIGA_URL"] = old_url
            folders = [p for p in Path(tmp).iterdir()]
            self.assertEqual(len(folders), 1)
            self.assertRegex(folders[0].name, r"^taiga_[0-6]$")
            self.assertEqual(sorted(f.name for f in folders[0].iterdir()),
                             sorted(f"{n}.json" for n in et.RESOURCES))
            self.assertEqual(tasks_md.read_bytes(), before)

    def test_daily_script_is_valid_bash_and_uses_the_backup_option(self):
        script = ROOT / "scripts" / "taiga_daily.sh"
        self.assertEqual(subprocess.run(["bash", "-n", str(script)]).returncode, 0)
        text = script.read_text(encoding="utf-8")
        self.assertIn("--backup-dir", text)
        self.assertIn("infra_guard.py --filter", text)
        self.assertNotIn("TAIGA_TOKEN=", text)    # no token in the script


if __name__ == "__main__":
    unittest.main()
