"""Classifier tools (TG-62..64, TG-67): everything that does not need torch. The training loop itself is run on the PC."""
import ast
import contextlib
import csv
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from pidog_recycling import dataset, imageprep, metrics  # noqa: E402


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CLASSES = ["paper", "cardboard", "glass", "plastic", "metal", "inconnu"]
BINS = "blue=paper+cardboard,white=glass,yellow=plastic+metal"


def make_tree(root, per_class=10):
    """A fake DATA_DIR with a manifest: 5 classes + 'inconnu' (empty label)."""
    ext = Path(root) / "external"
    rows = []
    for source, label in [("realwaste", c) for c in CLASSES[:5]] + [("realwaste", "")]:
        for i in range(per_class):
            rel = f"{source}/{label or 'food'}/rw-{label or 'food'}{i}.jpg"
            p = ext / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (64, 48), (i * 20, 100, 50)).save(p)
            rows.append([source, label or "food", rel, label, "CC BY 4.0"])
    with (ext / "manifest.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["source", "source_class", "file", "label", "licence"])
        w.writerows(rows)


class ImagePrep(unittest.TestCase):
    def test_shape_type_and_values(self):
        arr = imageprep.preprocess(Image.new("RGB", (640, 480), (255, 255, 255)))
        self.assertEqual(arr.shape, (3, 224, 224))
        self.assertEqual(arr.dtype, np.float32)
        expected = (1 - np.array(imageprep.MEAN)) / np.array(imageprep.STD)
        np.testing.assert_allclose(arr[:, 0, 0], expected, rtol=1e-4)

    def test_small_and_tall_pictures_still_give_the_same_shape(self):
        for size in [(100, 50), (50, 400), (224, 224)]:
            self.assertEqual(imageprep.preprocess(Image.new("RGB", size)).shape, (3, 224, 224))


class Metrics(unittest.TestCase):
    def test_decide_uses_the_limit_of_the_class(self):
        probs = np.array([0.1, 0.1, 0.1, 0.62, 0.05, 0.03])
        self.assertEqual(metrics.decide(probs, CLASSES, {"plastic": 0.85}, 0.80)[0], "inconnu")
        self.assertEqual(metrics.decide(probs, CLASSES, {"plastic": 0.60}, 0.80)[0], "plastic")
        self.assertEqual(metrics.decide(probs, CLASSES, None, 0.80)[0], "inconnu")

    def test_best_class_inconnu_is_not_sure(self):
        self.assertEqual(metrics.decide(np.array([0, 0, 0, 0, 0, 1.0]), CLASSES)[0], "inconnu")

    def test_confusion_and_metrics(self):
        cls = ["a", "b", "inconnu"]
        true = ["a", "a", "a", "b", "b", "inconnu"]
        pred = ["a", "a", "b", "b", "inconnu", "a"]
        s = metrics.summary(true, pred, cls)
        self.assertEqual(s["confusion"].tolist(), [[2, 1, 0], [0, 1, 1], [1, 0, 0]])
        self.assertAlmostEqual(s["accuracy"], 3 / 6)
        a = s["per_class"]["a"]
        self.assertEqual((a["tp"], a["fp"], a["fn"], a["tn"]), (2, 1, 1, 2))
        self.assertAlmostEqual(a["precision"], 2 / 3)
        self.assertAlmostEqual(a["recall"], 2 / 3)
        self.assertAlmostEqual(a["specificity"], 2 / 3)
        self.assertAlmostEqual(s["not_sure_share"], 1 / 6)
        self.assertAlmostEqual(s["not_sure_share_of_bin_photos"], 1 / 5)

    def test_undefined_metrics_are_none(self):
        s = metrics.summary(["a"], ["a"], ["a", "b", "inconnu"])
        self.assertIsNone(s["per_class"]["b"]["recall"])

    def test_softmax_sums_to_one(self):
        self.assertAlmostEqual(float(metrics.softmax(np.array([[1.0, 2.0, 3.0]])).sum()), 1.0)


class Dataset(unittest.TestCase):
    def test_public_photos_and_inconnu(self):
        with tempfile.TemporaryDirectory() as d:
            make_tree(d)
            items, missing = dataset.collect_public(d, CLASSES)
            self.assertEqual(missing, 0)
            self.assertEqual(dataset.count(items), {c: 10 for c in CLASSES})
            os.remove(Path(d) / "external" / items[0][0].split("external/")[-1])
            self.assertEqual(dataset.collect_public(d, CLASSES)[1], 1)

    def test_split_is_deterministic_disjoint_and_per_class(self):
        with tempfile.TemporaryDirectory() as d:
            make_tree(d, 20)
            items, _ = dataset.collect_public(d, CLASSES)
            t1, v1 = dataset.split_validation(items, 0.2, 42)
            t2, v2 = dataset.split_validation(items, 0.2, 42)
            self.assertEqual((t1, v1), (t2, v2))
            self.assertFalse({n for n, _ in t1} & {n for n, _ in v1})
            self.assertEqual(dataset.count(v1), {c: 4 for c in CLASSES})
            self.assertNotEqual(v1, dataset.split_validation(items, 0.2, 7)[1])

    def test_cap_per_class(self):
        items = [(f"f{i}", "a") for i in range(10)] + [(f"g{i}", "b") for i in range(3)]
        self.assertEqual(dataset.count(dataset.cap_per_class(items, 4, 1)), {"a": 4, "b": 3})

    def test_own_photos(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "glass").mkdir()
            Image.new("RGB", (8, 8)).save(Path(d) / "glass" / "glass_bottle_001.jpg")
            self.assertEqual(dataset.count(dataset.collect_own(d, CLASSES)), {"glass": 1})


class TrainDryRun(unittest.TestCase):
    def test_dry_run_counts_and_needs_no_torch(self):
        tr = load_script("train")
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"BINS": BINS, "LABELS": "", "DATA_DIR": d}):
            make_tree(d, 20)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = tr.main(["--dry-run", "--data-dir", d, "--own-dir", str(Path(d) / "none")])
            self.assertEqual(code, 0)
            text = out.getvalue()
            self.assertIn("classes: paper, cardboard, glass, plastic, metal, inconnu", text)
            self.assertIn("inconnu", text)

    def test_missing_manifest_stops_with_2(self):
        tr = load_script("train")
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"BINS": BINS, "LABELS": ""}):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(tr.main(["--dry-run", "--data-dir", d]), 2)


class FakeSession:
    """Answers with the class named in the picture's red level: red 0 -> class 0, red 1 -> class 1 ..."""
    class _In:
        name = "input"

    def get_inputs(self):
        return [self._In()]

    def run(self, _, feed):
        x = feed["input"]
        n = x.shape[0]
        out = np.full((n, len(CLASSES)), -5.0, dtype=np.float32)
        for i in range(n):
            out[i, int(round(float(x[i, 0].mean() * 0.229 + 0.485) * 255)) % len(CLASSES)] = 8.0
        return [out]


class Evaluate(unittest.TestCase):
    def test_folder_run_report_and_skip(self):
        ev = load_script("evaluate")
        with tempfile.TemporaryDirectory() as d:
            for k, c in enumerate(CLASSES):
                (Path(d) / c).mkdir()
                for i in range(3):
                    Image.new("RGB", (60, 40), (k, 0, 0)).save(Path(d) / c / f"{c}_x_{i}.png")
            (Path(d) / "dog_cam").mkdir()
            items, skipped = ev.items_from_folder(d, CLASSES)
            self.assertEqual(skipped, ["dog_cam"])
            res, true, pred = ev.run(FakeSession(), items, CLASSES, 0.80, {})
            self.assertEqual(true, pred)
            self.assertEqual(res["accuracy"], 1.0)
            text = ev.render(res, CLASSES, "t", 0.8, {})
            self.assertIn("| paper | 3 | 1.000 | 1.000 | 1.000 | 1.000 |", text)
            self.assertIn("Confusion matrix", text)

    def test_low_confidence_gives_not_sure(self):
        ev = load_script("evaluate")
        probs = np.array([[0.6, 0.1, 0.1, 0.1, 0.05, 0.05]])
        self.assertEqual(metrics.decide(probs[0], CLASSES, {}, 0.80)[0], "inconnu")
        self.assertEqual(ev.fmt(None), "-")

    def test_exactly_one_source_is_required(self):
        ev = load_script("evaluate")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ev.main([]), 2)


class CheckOnnx(unittest.TestCase):
    def test_check_with_a_fake_session(self):
        co = load_script("check_onnx")

        class Sess:
            class I:
                name, shape = "input", ["batch", 3, 224, 224]

            def __init__(self, *a, **k):
                pass

            def get_inputs(self):
                return [self.I()]

            def run(self, _, feed):
                return [np.zeros((1, len(CLASSES)), dtype=np.float32)]

        with tempfile.TemporaryDirectory() as d:
            model, cj = Path(d) / "m.onnx", Path(d) / "c.json"
            model.write_bytes(b"x")
            cj.write_text(json.dumps({"classes": CLASSES}))
            import onnxruntime
            with mock.patch.object(onnxruntime, "InferenceSession", Sess), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(co.main(["--model", str(model), "--classes", str(cj)]), 0)
            self.assertIn("[OK  ] one output value per class", out.getvalue())

    def test_missing_file_gives_2(self):
        co = load_script("check_onnx")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(co.main(["--model", "/nonexistent.onnx"]), 2)


class NoTorchOutsideTraining(unittest.TestCase):
    def test_only_train_py_imports_torch(self):
        for rel in ["scripts/evaluate.py", "scripts/check_onnx.py", "src/pidog_recycling/imageprep.py",
                    "src/pidog_recycling/metrics.py", "src/pidog_recycling/dataset.py"]:
            tree = ast.parse((ROOT / rel).read_text())
            for node in ast.walk(tree):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
                self.assertFalse([n for n in names if n.split(".")[0] in ("torch", "torchvision")], rel)


if __name__ == "__main__":
    unittest.main()
