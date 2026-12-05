import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_secrets  # noqa: E402


class Secrets(unittest.TestCase):
    def test_finds_assignments_without_printing_values(self):
        found = check_secrets.scan_text("PIDOG_SSH_PASSWORD=hunter2hunter2\nTAIGA_TOKEN: abcdef123456\n")
        self.assertEqual([w for _, w in found], ["PIDOG_SSH_PASSWORD", "TAIGA_TOKEN"])
        self.assertNotIn("hunter2", str(found))

    def test_names_only_and_variables_are_fine(self):
        text = "SCHOOL_API_KEY=\nTAIGA_TOKEN=\nexport SCHOOL_API_KEY=$KEY\nneeds TAIGA_TOKEN in .env\nAPI_KEY=<your key>\n"
        self.assertEqual(check_secrets.scan_text(text), [])

    def test_key_like_values(self):
        self.assertTrue(check_secrets.scan_text("x = 'sk-abcdefghijklmnopqrstuv'"))

    def test_repo_is_clean(self):
        files = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts]
        self.assertEqual(check_secrets.scan_files(files), [])


if __name__ == "__main__":
    unittest.main()
