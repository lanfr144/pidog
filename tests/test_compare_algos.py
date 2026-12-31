"""scripts/compare_algos.py: the same photos for every candidate; no dog, no torch needed (cnn-svm is skipped without torch)."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

try:
    import sklearn  # noqa: F401
    HAVE_SK = True
except ImportError:
    HAVE_SK = False
try:
    import cv2  # noqa: F401
    HAVE_CV2 = True
except ImportError:
    HAVE_CV2 = False


def load():
    spec = importlib.util.spec_from_file_location("compare_algos", ROOT / "scripts" / "compare_algos.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CLASSES = ["paper", "cardboard", "glass", "plastic", "metal", "inconnu"]
COLOURS = {"paper": (240, 240, 240), "cardboard": (170, 120, 70), "glass": (60, 160, 90), "plastic": (60, 90, 200), "metal": (150, 150, 160), "inconnu": (200, 60, 60)}


def make_tree(root, per_class=12):
    """A fake DATA_DIR: coloured squares with noise, one colour per class, plus the manifest and a classes.json."""
    ext = Path(root) / "external"
    rng = np.random.default_rng(0)
    rows = ["source,source_class,file,label,licence"]
    for c in CLASSES:
        (ext / "trashnet" / c).mkdir(parents=True)
        for i in range(per_class):
            arr = np.clip(np.array(COLOURS[c]) + rng.normal(0, 18, (80, 100, 3)), 0, 255).astype(np.uint8)
            Image.fromarray(arr).save(ext / "trashnet" / c / f"tn-{c}{i}.jpg")
            rows.append(f"trashnet,{c},trashnet/{c}/tn-{c}{i}.jpg,{'' if c == 'inconnu' else c},MIT")
    (ext / "manifest.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    models = Path(root) / "models"
    models.mkdir()
    (models / "classes.json").write_text(json.dumps({"classes": CLASSES}), encoding="utf-8")
    return models


class Features(unittest.TestCase):
    @unittest.skipUnless(HAVE_CV2, "OpenCV (cv2) not installed in this Python")
    def test_classic_features_have_a_fixed_size_and_no_nan(self):
        m = load()
        a = m.classic_features(Image.fromarray(np.full((60, 90, 3), 120, dtype=np.uint8)))
        b = m.classic_features(Image.fromarray(np.random.default_rng(1).integers(0, 255, (300, 200, 3), dtype=np.uint8)))
        self.assertEqual(a.shape, b.shape)
        self.assertGreater(a.shape[0], 1000)
        self.assertTrue(np.isfinite(a).all() and np.isfinite(b).all())

    def test_columns_follow_the_class_order(self):
        m = load()
        out = m.to_columns(["glass", "paper"], np.array([[0.7, 0.3]]), CLASSES)
        self.assertAlmostEqual(float(out[0, CLASSES.index("glass")]), 0.7, places=5)
        self.assertAlmostEqual(float(out[0, CLASSES.index("paper")]), 0.3, places=5)
        self.assertEqual(float(out[0, CLASSES.index("metal")]), 0.0)

    def test_evaluate_probs_counts_wrong_sure_answers(self):
        m = load()
        probs = np.array([[0.9, 0.02, 0.02, 0.02, 0.02, 0.02],     # sure, right
                          [0.02, 0.02, 0.9, 0.02, 0.02, 0.02],     # sure, wrong (true paper)
                          [0.3, 0.2, 0.2, 0.1, 0.1, 0.1]])         # not sure
        r = m.evaluate_probs(probs, ["paper", "paper", "paper"], CLASSES, 0.8)
        self.assertAlmostEqual(r["plain"], 2 / 3)
        self.assertAlmostEqual(r["wrong_sure"], 1 / 3)
        self.assertAlmostEqual(r["not_sure"], 1 / 3)
        self.assertAlmostEqual(r["sure_acc"], 0.5)


class Run(unittest.TestCase):
    def run_main(self, argv):
        m = load()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = m.main(argv)
        return code, buf.getvalue()

    def test_missing_model_stops(self):
        d = tempfile.mkdtemp()
        code, out = self.run_main(["--data-dir", d, "--model", str(Path(d) / "none" / "recycling.onnx")])
        self.assertEqual(code, 2)
        self.assertIn("STOP", out)

    def test_dry_run_reads_nothing_and_writes_nothing(self):
        d = tempfile.mkdtemp()
        models = make_tree(d)
        out_file = Path(d) / "r.md"
        code, out = self.run_main(["--data-dir", d, "--model", str(models / "recycling.onnx"), "--val-csv", "", "--own-dir", "", "--out", str(out_file), "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("training photos", out)
        self.assertFalse(out_file.exists())

    def test_unknown_candidate_stops(self):
        d = tempfile.mkdtemp()
        models = make_tree(d)
        code, out = self.run_main(["--data-dir", d, "--model", str(models / "recycling.onnx"), "--algos", "magic"])
        self.assertEqual(code, 2)

    @unittest.skipUnless(HAVE_SK and HAVE_CV2, "scikit-learn or OpenCV not installed in this Python")
    def test_classic_svm_runs_and_the_report_has_numbers_only(self):
        d = tempfile.mkdtemp()
        models = make_tree(d)
        out_file = Path(d) / "r.md"
        code, out = self.run_main(["--data-dir", d, "--model", str(models / "recycling.onnx"), "--val-csv", "", "--own-dir", "", "--algos", "classic-svm",
                                   "--out", str(out_file)])
        self.assertEqual(code, 0, out)
        text = out_file.read_text(encoding="utf-8")
        self.assertIn("classic-svm", text)
        self.assertIn("Public sources present on this machine: trashnet", text)
        self.assertNotIn(".jpg", text)                    # no photo name in the report
        self.assertNotIn(d, text)                         # no path either


if __name__ == "__main__":
    unittest.main()
