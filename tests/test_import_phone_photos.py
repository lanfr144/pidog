"""scripts/import_phone_photos.py (spec 12, v2.14): folders <class>/<object>/ become data/raw/<class>/<class>_ph-<object>_<nnn>.jpg."""
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import import_phone_photos as imp  # noqa: E402


def make(path: Path, size=(1600, 1200), orientation=None, exif_text=True, fmt="JPEG"):
    path.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGB", size, (120, 130, 140))
    exif = Image.Exif()
    if orientation:
        exif[0x0112] = orientation
    if exif_text:
        exif[0x0132] = "2026:12:29 10:00:00"          # date
        exif[0x010F] = "PhoneMaker"                    # make
    im.save(path, fmt, exif=exif if fmt == "JPEG" else None)


class Import(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.src, self.raw = self.d / "phone", self.d / "raw"
        self.args = ["--raw", str(self.raw), "--labels", str(ROOT / "labels.json")]

    def run_main(self, *extra):
        return imp.main([str(self.src), *self.args, *extra])

    def test_dry_run_writes_nothing(self):
        make(self.src / "glass" / "Jar Pickles" / "IMG_1.jpg")
        self.assertEqual(self.run_main(), 0)
        self.assertFalse(self.raw.exists())

    def test_names_size_orientation_and_no_metadata(self):
        make(self.src / "glass" / "Jar Pickles" / "IMG_1.jpg", orientation=6)         # stored sideways: must be turned upright
        make(self.src / "glass" / "Jar Pickles" / "IMG_2.JPG")
        make(self.src / "metal" / "can-cola" / "a.png", size=(500, 400), exif_text=False, fmt="PNG")
        self.assertEqual(self.run_main("--go"), 0)
        names = sorted(p.name for p in self.raw.rglob("*.jpg"))
        self.assertEqual(names, ["glass_ph-jar-pickles_001.jpg", "glass_ph-jar-pickles_002.jpg", "metal_ph-can-cola_001.jpg"])
        first = Image.open(self.raw / "glass" / "glass_ph-jar-pickles_001.jpg")
        self.assertEqual(first.size, (600, 800))                                        # 1600x1200 turned (portrait) and reduced
        for p in self.raw.rglob("*.jpg"):
            im = Image.open(p)
            self.assertLessEqual(max(im.size), imp.MAX_SIDE)
            self.assertEqual(len(im.getexif()), 0, p.name)                              # no date, no maker, no location
        small = Image.open(self.raw / "metal" / "metal_ph-can-cola_001.jpg")
        self.assertEqual(small.size, (500, 400))                                        # never enlarged

    def test_numbering_continues_and_nothing_is_overwritten(self):
        make(self.src / "paper" / "newspaper" / "1.jpg")
        self.assertEqual(self.run_main("--go"), 0)
        before = (self.raw / "paper" / "paper_ph-newspaper_001.jpg").read_bytes()
        self.assertEqual(self.run_main("--go"), 0)                                      # same folder again
        self.assertEqual(sorted(p.name for p in (self.raw / "paper").iterdir()), ["paper_ph-newspaper_001.jpg", "paper_ph-newspaper_002.jpg"])
        self.assertEqual((self.raw / "paper" / "paper_ph-newspaper_001.jpg").read_bytes(), before)

    def test_a_problem_stops_everything(self):
        make(self.src / "glass" / "jar" / "1.jpg")
        make(self.src / "wood" / "plank" / "1.jpg")                                     # not a class
        self.assertEqual(self.run_main("--go"), 2)
        self.assertFalse(self.raw.exists())                                             # nothing copied, not even the good one
        for bad in ("glass/loose.jpg",):
            make(self.src / bad)
        (self.src / "wood" / "plank" / "1.jpg").unlink()
        (self.src / "wood" / "plank").rmdir()
        (self.src / "wood").rmdir()
        self.assertEqual(self.run_main(), 2)                                            # a picture outside an object folder

    def test_other_files_are_ignored_and_a_missing_folder_stops(self):
        make(self.src / "glass" / "jar" / "1.jpg")
        (self.src / "glass" / "jar" / "notes.txt").write_text("x")
        (self.src / "readme.txt").write_text("x")
        self.assertEqual(self.run_main("--go"), 0)
        self.assertEqual(len(list(self.raw.rglob("*.jpg"))), 1)
        self.assertEqual(imp.main([str(self.d / "none")]), 2)

    def test_object_names_are_cleaned(self):
        self.assertEqual(imp.clean_object("  Jar  Pickles_2! "), "jar-pickles-2")
        self.assertEqual(imp.clean_object("---"), "")


if __name__ == "__main__":
    unittest.main()
