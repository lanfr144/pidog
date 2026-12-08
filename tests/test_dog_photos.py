"""scripts/dog_photos.sh: names, refusals, and nothing is sent to the dog with --dry-run."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=ROOT):
    r = subprocess.run(["bash", str(ROOT / "scripts" / "dog_photos.sh"), *args], capture_output=True, text=True, timeout=60, cwd=cwd,
                       env={k: v for k, v in os.environ.items() if not k.startswith("PIDOG_")})
    return r.returncode, r.stdout + r.stderr


class DogPhotos(unittest.TestCase):
    def test_dry_run_shows_the_names(self):
        code, out = run("glass", "bottle-green", "2", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("data/raw/glass/glass_bottle-green_001.jpg", out)
        self.assertIn("data/raw/glass/glass_bottle-green_002.jpg", out)

    def test_unknown_label_is_refused(self):
        code, out = run("coffee", "cup", "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("unknown label", out)

    def test_bad_object_name_is_refused(self):
        code, out = run("pmc", "Can Cola", "--dry-run")
        self.assertEqual(code, 2)
        self.assertIn("object name", out)

    def test_count_is_checked(self):
        code, out = run("pmc", "can", "99", "--dry-run")
        self.assertEqual(code, 2)

    def test_without_arguments_it_explains(self):
        code, out = run()
        self.assertEqual(code, 2)
        self.assertIn("dog_photos.sh <label> <object>", out)


if __name__ == "__main__":
    unittest.main()
