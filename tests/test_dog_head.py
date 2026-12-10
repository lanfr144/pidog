import contextlib
import importlib.util
import io
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("dog_head", ROOT / "scripts" / "dog_head.py")
dh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dh)


class DogHead(unittest.TestCase):
    def test_pose_is_cut_to_the_limits(self):
        self.assertEqual(dh.pose(10, -15), (10, -15, []))
        y, p, notes = dh.pose(90, -50)
        self.assertEqual((y, p), (35, -20))
        self.assertEqual(len(notes), 2)

    def test_dry_run_moves_nothing_and_needs_no_dog_library(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = dh.main(["--pitch", "-15"])
        self.assertEqual(code, 0)
        self.assertIn("[DRY] head to yaw 0, pitch -15", out.getvalue())

    def test_speed_stays_under_the_limit(self):
        self.assertLessEqual(dh.HEAD_SPEED, dh.dp.SPEED_MAX)


if __name__ == "__main__":
    unittest.main()
