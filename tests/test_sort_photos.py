"""TG-54: sort_photos.py copies the photos named <object>_<n>.jpg into data/raw/<class>/ (no real photo, tiny fake files)."""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("sort_photos", ROOT / "scripts" / "sort_photos.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)


def make(d):
    src = Path(d) / "dog_cam"
    src.mkdir()
    for n in ("soda-can_1.jpg", "soda-can_2.jpg", "soda-can_10.jpg", "newspaper_1.jpg", "receipt_1.jpg",
              "dog_cam_20261217_083117.jpg", "camera_test_dog.jpg", "notes.txt"):
        (src / n).write_bytes(n.encode())
    return str(src)


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = sp.main(argv)
    return code, out.getvalue()


class Sort(unittest.TestCase):
    def test_objects_found_and_other_files_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            found = sp.find_objects(make(d))
        self.assertEqual(sorted(found), ["newspaper", "receipt", "soda-can"])
        self.assertEqual([f.name for f in found["soda-can"]], ["soda-can_1.jpg", "soda-can_2.jpg", "soda-can_10.jpg"])  # numeric order

    def test_dry_run_copies_nothing_and_lists_the_objects_without_class(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = run(["--folder", make(d), "--raw", str(Path(d) / "raw"), "soda-can=metal"])
            self.assertFalse((Path(d) / "raw").exists())
        self.assertEqual(code, 0)
        self.assertIn("left alone", out)
        self.assertIn("dry run", out)

    def test_go_copies_with_the_name_split_dataset_expects_and_keeps_the_originals(self):
        with tempfile.TemporaryDirectory() as d:
            src, raw = make(d), Path(d) / "raw"
            self.assertEqual(run(["--folder", src, "--raw", str(raw), "soda-can=metal", "newspaper=paper", "--go"])[0], 0)
            self.assertEqual(sorted(p.name for p in (raw / "metal").iterdir()), ["metal_soda-can_001.jpg", "metal_soda-can_002.jpg", "metal_soda-can_003.jpg"])
            self.assertEqual((raw / "metal" / "metal_soda-can_003.jpg").read_bytes(), b"soda-can_10.jpg")
            self.assertTrue((Path(src) / "soda-can_1.jpg").exists())
            self.assertFalse((raw / "residual").exists())
            run(["--folder", src, "--raw", str(raw), "soda-can=metal", "--go"])      # second time: numbering continues
            self.assertEqual(len(list((raw / "metal").iterdir())), 6)
            self.assertTrue((raw / "metal" / "metal_soda-can_004.jpg").exists())

    def test_unknown_class_or_object_stops_everything(self):
        with tempfile.TemporaryDirectory() as d:
            src, raw = make(d), Path(d) / "raw"
            for pair, word in (("soda-can=bin", "unknown class"), ("tractor=metal", "no photo named"), ("soda-can", "object=class")):
                code, out = run(["--folder", src, "--raw", str(raw), pair, "--go"])
                self.assertEqual(code, 2, pair)
                self.assertIn(word, out)
            self.assertFalse(raw.exists())
            self.assertEqual(run(["--folder", str(Path(d) / "nope")])[0], 2)


if __name__ == "__main__":
    unittest.main()
