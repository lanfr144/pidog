"""the CRAB photos (licence: never in Git), the crops, the two-model training lists and the comparison. No real photo needed."""
import contextlib
import csv
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from pidog_recycling import crab  # noqa: E402
import test_classifier_tools as tct  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


YAML = "names:\n  0: cap_iron\n  1: can_iron\n  2: bottle_pet_transparent_food\n  3: can_aluminium\n  4: bottle_pet_green_food\n" \
       "  5: tray_plastic_transparent\n  6: cup_plastic_drink_nonpackaging\n  7: beverage_carton_composite\nnc: 8\npath: /x\n"


class Labels(unittest.TestCase):
    def test_names_from_config_yaml(self):
        self.assertEqual(crab.parse_names(YAML)[:3], ["cap_iron", "can_iron", "bottle_pet_transparent_food"])
        self.assertEqual(len(crab.parse_names(YAML)), 8)
        self.assertEqual(crab.parse_names("nothing"), crab.NAMES)
        self.assertEqual(len(crab.NAMES), 21)

    def test_polygon_and_box_lines_give_a_bounding_box(self):
        self.assertEqual(crab.parse_label_line("7 0.1 0.1 0.3 0.1 0.3 0.4 0.1 0.4"), (7, (0.1, 0.1, 0.3, 0.4)))
        cls, box = crab.parse_label_line("3 0.5 0.5 0.2 0.2")
        self.assertEqual(cls, 3)
        np.testing.assert_allclose(box, (0.4, 0.4, 0.6, 0.6))
        for bad in ("", "3 0.5 0.5", "x 0.1 0.1 0.2 0.2 0.3 0.3", "3 0.1 0.1 0.1 0.1 0.1 0.1"):
            self.assertIsNone(crab.parse_label_line(bad), bad)

    def test_square_box_is_square_inside_the_picture_and_holds_the_object(self):
        for box, size in (((10, 10, 60, 30), (200, 100)), ((0, 0, 40, 90), (100, 100)), ((150, 50, 200, 100), (200, 100)), ((5, 5, 8, 8), (50, 50))):
            l, t, r, b = crab.square_box(box, *size)
            self.assertEqual(r - l, b - t)
            self.assertTrue(0 <= l and 0 <= t and r <= size[0] and b <= size[1])
            if max(box[2] - box[0], box[3] - box[1]) * 1.1 <= min(size):
                self.assertTrue(l <= box[0] + 1 and t <= box[1] + 1 and r >= box[2] - 1 and b >= box[3] - 1, (box, (l, t, r, b)))

    def test_kind_real_or_synthetic(self):
        self.assertEqual(crab.kind_of("images/train_1.png", (640, 640)), "synthetic")
        self.assertEqual(crab.kind_of("images/img (4).png", (865, 738)), "real")
        self.assertEqual(crab.kind_of("images/a.jpg", (640, 640)), "real")

    def test_mapping_uses_only_classes_of_the_project_and_leaves_cartons_out(self):
        self.assertEqual(set(crab.DEFAULT_MAP.values()), {"plastic", "metal"})
        self.assertNotIn("beverage_carton_composite", crab.DEFAULT_MAP)
        self.assertTrue(set(crab.DEFAULT_MAP) <= set(crab.NAMES))

    def test_real_crops_come_first(self):
        cands = [(f"r{i}", "metal", "real") for i in range(3)] + [(f"s{i}", "metal", "synthetic") for i in range(10)]
        got = crab.pick_real_first(cands, 5, 42)
        self.assertEqual(len(got), 5)
        self.assertTrue({"r0", "r1", "r2"} <= got)
        self.assertEqual(crab.pick_real_first(cands, 5, 42), got)
        self.assertEqual(len(crab.pick_real_first(cands, 0, 42)), 13)
        self.assertTrue(all(k.startswith("r") for k in crab.pick_real_first(cands, 2, 1)))          # below the number of real crops: real only

    def test_pick_is_deterministic_and_capped_per_class(self):
        cands = [(f"k{i}", "metal" if i % 2 else "plastic") for i in range(40)]
        a, b = crab.pick(cands, 5, 42), crab.pick(cands, 5, 42)
        self.assertEqual(a, b)
        self.assertEqual(len([k for k in a if int(k[1:]) % 2]), 5)
        self.assertEqual(len(a), 10)
        self.assertEqual(len(crab.pick(cands, 0, 42)), 40)
        self.assertNotEqual(a, crab.pick(cands, 5, 7))


def make_inputs(d):
    """data/crab with config, labels.zip, one train zip (real jpg + synthetic png) and one val zip."""
    src = Path(d) / "crab"
    src.mkdir()
    (src / "config.yaml").write_text(YAML)

    def png(color, size=(640, 640)):
        b = io.BytesIO()
        Image.new("RGB", size, color).save(b, "PNG")
        return b.getvalue()

    def jpg(color, size=(800, 600)):
        b = io.BytesIO()
        Image.new("RGB", size, color).save(b, "JPEG")
        return b.getvalue()

    poly = "{c} 0.10 0.10 0.40 0.10 0.40 0.45 0.10 0.45"
    tiny = "{c} 0.50 0.50 0.51 0.50 0.51 0.51 0.50 0.51"
    with zipfile.ZipFile(src / "labels.zip", "w") as z:
        z.writestr("real_1.txt", poly.format(c=3) + "\n" + poly.format(c=2).replace("0.10", "0.55", 2) + "\n" + tiny.format(c=1))
        z.writestr("train_9.txt", poly.format(c=5) + "\n" + poly.format(c=7))   # a plastic tray and a carton
    with zipfile.ZipFile(src / "train_part1.zip", "w") as z:
        z.writestr("images/real_1.jpg", jpg((200, 10, 10)))
        z.writestr("images/train_9.png", png((10, 200, 10)))
        z.writestr("images/nolabel.png", png((1, 1, 1)))
    with zipfile.ZipFile(src / "val.zip", "w") as z:
        z.writestr("images/", b"")
        z.writestr("labels/train_50.txt", poly.format(c=0))
        z.writestr("images/train_50.png", png((10, 10, 200)))
    return src


class Prepare(unittest.TestCase):
    def test_dry_run_counts_and_writes_nothing(self):
        pc = load("prepare_crab")
        with tempfile.TemporaryDirectory() as d:
            src, out = make_inputs(d), Path(d) / "out"
            with contextlib.redirect_stdout(io.StringIO()) as o:
                self.assertEqual(pc.main(["--src", str(src), "--out", str(out), "--dry-run", "--min-side", "8"]), 0)
            self.assertFalse(out.exists())
            self.assertIn("train: crops chosen", o.getvalue())
            self.assertIn("beverage_carton_composite", o.getvalue())      # listed as not used

    def test_crops_are_square_filed_by_class_with_a_manifest(self):
        pc = load("prepare_crab")
        with tempfile.TemporaryDirectory() as d:
            src, out = make_inputs(d), Path(d) / "out"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(pc.main(["--src", str(src), "--out", str(out), "--min-side", "8"]), 0)
            files = sorted(str(p.relative_to(out)) for p in out.rglob("*.jpg"))
            self.assertEqual(files, ["train/metal/crab-real-real_1-00.jpg", "train/plastic/crab-real-real_1-01.jpg",
                                     "train/plastic/crab-synthetic-train_9-00.jpg", "val/metal/crab-synthetic-train_50-00.jpg"])
            for p in out.rglob("*.jpg"):
                with Image.open(p) as im:
                    w, h = im.size
                self.assertEqual(w, h)
                self.assertLessEqual(w, 256)
            with (out / "manifest.csv").open() as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual({(r["split"], r["class"], r["kind"], r["source_class"]) for r in rows},
                             {("train", "metal", "real", "can_aluminium"), ("train", "plastic", "real", "bottle_pet_transparent_food"),
                              ("train", "plastic", "synthetic", "tray_plastic_transparent"), ("val", "metal", "synthetic", "cap_iron")})
            self.assertTrue((out / "NOTICE.txt").is_file())
            r, g, b = Image.open(out / "train/metal/crab-real-real_1-00.jpg").convert("RGB").getpixel((5, 5))
            self.assertGreater(r, 150)                                    # the red photo, not another one

    def test_no_synthetic_and_cap_per_class(self):
        pc = load("prepare_crab")
        with tempfile.TemporaryDirectory() as d:
            src, out = make_inputs(d), Path(d) / "out"
            with contextlib.redirect_stdout(io.StringIO()):
                pc.main(["--src", str(src), "--out", str(out), "--min-side", "8", "--no-synthetic"])
            self.assertEqual(sorted(p.name for p in out.rglob("*.jpg")), ["crab-real-real_1-00.jpg", "crab-real-real_1-01.jpg"])
            out2 = Path(d) / "out2"
            with contextlib.redirect_stdout(io.StringIO()):
                pc.main(["--src", str(src), "--out", str(out2), "--min-side", "8", "--max-per-class", "1"])
            self.assertEqual(len(list((out2 / "train").rglob("*.jpg"))), 2)   # one per class

    def test_tiny_objects_are_dropped(self):
        pc = load("prepare_crab")
        with tempfile.TemporaryDirectory() as d:
            src, out = make_inputs(d), Path(d) / "out"
            with contextlib.redirect_stdout(io.StringIO()) as o:
                pc.main(["--src", str(src), "--out", str(out), "--dry-run", "--min-side", "100"])
            self.assertIn("'tiny'", o.getvalue())

    def test_missing_inputs_and_output_inside_the_repository_stop(self):
        pc = load("prepare_crab")
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()) as e:
            self.assertEqual(pc.main(["--src", d]), 2)
            self.assertIn("ignored by Git", e.getvalue())
            src = make_inputs(Path(d) / "x") if False else None
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()) as e:
            src = make_inputs(d)
            self.assertEqual(pc.main(["--src", str(src), "--out", str(ROOT / "docs" / "crops")]), 2)
            self.assertIn("inside the Git folder", e.getvalue())


class TwoModels(unittest.TestCase):
    def test_extra_dir_goes_to_train_only(self):
        tr = load("train")
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"BINS": tct.BINS, "LABELS": "", "DATA_DIR": d}):
            tct.make_tree(d, 20)
            extra = Path(d) / "crops"
            for c in ("plastic", "metal"):
                (extra / c).mkdir(parents=True)
                for i in range(7):
                    Image.new("RGB", (30, 30), (i, 0, 0)).save(extra / c / f"crab-{i}.jpg")
            base = ["--dry-run", "--data-dir", d, "--own-dir", str(Path(d) / "none")]
            with contextlib.redirect_stdout(io.StringIO()) as o0:
                self.assertEqual(tr.main(base), 0)
            with contextlib.redirect_stdout(io.StringIO()) as o1:
                self.assertEqual(tr.main(base + ["--extra-dir", str(extra)]), 0)
            self.assertNotIn("extra photos", o0.getvalue())
            self.assertIn("extra photos in train (crops): 14", o1.getvalue())
            row = lambda text, c: [l for l in text.splitlines() if l.startswith(c + " ")][0].split()
            self.assertEqual(int(row(o1.getvalue(), "plastic")[1]), int(row(o0.getvalue(), "plastic")[1]) + 7)
            self.assertEqual(row(o1.getvalue(), "plastic")[2], row(o0.getvalue(), "plastic")[2])      # validation unchanged

    def test_empty_extra_dir_stops(self):
        tr = load("train")
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"BINS": tct.BINS, "LABELS": "", "DATA_DIR": d}):
            tct.make_tree(d, 20)
            with contextlib.redirect_stderr(io.StringIO()) as e:
                self.assertEqual(tr.main(["--dry-run", "--data-dir", d, "--extra-dir", str(Path(d) / "empty")]), 2)
            self.assertIn("no photo in", e.getvalue())


class Compare(unittest.TestCase):
    def test_report_with_two_models_on_two_sets(self):
        cm = load("compare_models")
        with tempfile.TemporaryDirectory() as d:
            own = Path(d) / "own"
            for k, c in enumerate(tct.CLASSES):
                (own / c).mkdir(parents=True)
                for i in range(2):
                    Image.new("RGB", (60, 40), (k, 0, 0)).save(own / c / f"{c}_{i}.png")
            for name in ("old", "all"):
                (Path(d) / name).mkdir()
                (Path(d) / name / "recycling.onnx").write_bytes(b"x")
                (Path(d) / name / "classes.json").write_text(json.dumps({"classes": tct.CLASSES}))

            class Wrong(tct.FakeSession):
                """The 'old' model answers `inconnu` (class 5) for everything."""
                def run(self, _, feed):
                    out = np.full((feed["input"].shape[0], 6), -5.0, dtype=np.float32)
                    out[:, 5] = 8.0
                    return [out]
            sessions = {str(Path(d) / "old" / "recycling.onnx"): Wrong(), str(Path(d) / "all" / "recycling.onnx"): tct.FakeSession()}
            out_file = Path(d) / "r.md"
            with mock.patch.object(cm.evaluate, "load_session", lambda m: sessions[str(m)]), \
                    mock.patch.object(cm, "compare", wraps=cm.compare) as spy, contextlib.redirect_stdout(io.StringIO()):
                code = cm.main(["--model", f"old={d}/old", "--model", f"all={d}/all", "--own", str(own), "--out", str(out_file)])
            self.assertEqual(code, 0)
            text = out_file.read_text()
            self.assertIn("| all | 1.000 | 0.167 |", text)       # right every time; the `inconnu` photos are rightly "not sure"
            self.assertIn("| old | 0.167 |", text)
            self.assertIn("Recall per class", text)
            self.assertTrue(spy.called)

    def test_different_classes_or_nothing_to_compare_stop(self):
        cm = load("compare_models")
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()):
            for name, classes in (("a", ["x", "inconnu"]), ("b", ["y", "inconnu"])):
                (Path(d) / name).mkdir()
                (Path(d) / name / "recycling.onnx").write_bytes(b"x")
                (Path(d) / name / "classes.json").write_text(json.dumps({"classes": classes}))
            self.assertEqual(cm.main(["--model", f"a={d}/a", "--model", f"b={d}/b", "--own", d]), 2)
            self.assertEqual(cm.main(["--model", f"a={d}/a", "--model", "zz=/nope"]), 2)

    def test_sure_accuracy(self):
        cm = load("compare_models")
        self.assertEqual(cm.sure_accuracy(["a", "b", "a"], ["a", "inconnu", "b"]), 0.5)
        self.assertIsNone(cm.sure_accuracy(["a"], ["inconnu"]))


class NotInGit(unittest.TestCase):
    def test_crab_folders_are_ignored_and_no_licensed_file_is_tracked(self):
        text = (ROOT / ".gitignore").read_text()
        self.assertIn("data/crab/", text)
        self.assertIn("crab_crops/", text)
        self.assertIn("models/all/", text)                       # weights trained with the CRAB photos: use agreement, clause 1
        try:
            tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("not a git checkout")
        bad = [f for f in tracked if f.startswith(("data/crab/", "crab_crops/", "models/all/")) or Path(f).name.startswith("crab-")
               or (f.endswith((".zip", ".cache")) and not f.startswith("docs/"))]
        self.assertEqual(bad, [])
        for path in ("data/crab/train_part1.zip", "data/crab/images/a.jpg", "crab_crops/a.jpg", "models/all/recycling.onnx"):
            self.assertEqual(subprocess.run(["git", "check-ignore", "-q", path], cwd=ROOT).returncode, 0, path)


if __name__ == "__main__":
    unittest.main()
