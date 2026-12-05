import importlib.util
import json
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


if __name__ == "__main__":
    unittest.main()
