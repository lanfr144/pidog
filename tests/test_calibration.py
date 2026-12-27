"""Temperature scaling, limits per class, calibrate.py, export_dataset.py, and the train.py options for own photos."""
import csv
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

import calibrate  # noqa: E402
import export_dataset  # noqa: E402
from pidog_recycling import calibration  # noqa: E402
from pidog_recycling.classifier import Classifier, ModelError  # noqa: E402
from pidog_recycling.logstore import LogStore  # noqa: E402

CLASSES = ["paper", "cardboard", "glass", "inconnu"]


def overconfident(n=200, wrong=0.3, seed=0):
    """Logits that say 'sure' (margin 6) but are wrong in `wrong` of the cases."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, 4, n)
    logits = np.zeros((n, 4))
    pred = np.where(rng.random(n) < wrong, (idx + 1) % 4, idx)
    logits[np.arange(n), pred] = 6.0
    return logits, idx


class Temperature(unittest.TestCase):
    def test_overconfident_model_gets_a_temperature_above_one(self):
        logits, idx = overconfident()
        t = calibration.fit_temperature(logits, idx)
        self.assertGreater(t, 2.0)
        self.assertLess(calibration.nll(logits, idx, t), calibration.nll(logits, idx, 1.0))

    def test_underconfident_model_gets_a_temperature_below_one(self):
        logits, idx = overconfident(wrong=0.0)
        logits = logits / 6.0                                   # right every time but timid
        self.assertLess(calibration.fit_temperature(logits, idx), 1.0)

    def test_ece_falls_after_scaling_and_ranking_is_unchanged(self):
        logits, idx = overconfident()
        t = calibration.fit_temperature(logits, idx)
        from pidog_recycling.metrics import softmax
        before, after = softmax(logits), softmax(logits / t)
        self.assertLess(calibration.expected_calibration_error(after, idx), calibration.expected_calibration_error(before, idx))
        self.assertTrue((before.argmax(1) == after.argmax(1)).all())

    def test_too_few_photos_keep_one(self):
        self.assertEqual(calibration.fit_temperature(np.zeros((1, 4)), np.array([0])), 1.0)


class Limits(unittest.TestCase):
    def test_limit_is_the_smallest_with_enough_precision(self):
        # glass answers: 0.9 x 10 right, 0.6 x 10 wrong -> with target 0.9 the limit must be above 0.6
        probs = np.array([[0, 0, .9, .1]] * 10 + [[.3, 0, .6, .1]] * 10)
        idx = np.array([2] * 10 + [0] * 10)
        out = calibration.choose_limits(probs, idx, CLASSES, target=0.9, min_support=5)
        limit, n, prec = out["glass"]
        self.assertGreater(limit, 0.6)
        self.assertEqual((n, prec), (10, 1.0))

    def test_not_enough_answers_gives_the_ceiling(self):
        probs = np.array([[0, 0, .9, .1]] * 3)
        out = calibration.choose_limits(probs, np.array([2, 2, 2]), CLASSES, min_support=5, ceiling=0.95)
        self.assertEqual(out["glass"], (0.95, 0, None))
        self.assertNotIn("inconnu", out)

    def test_paper_cardboard_mixup_counts_as_right_when_they_share_a_bin(self):
        probs = np.array([[.9, 0, 0, .1]] * 10)
        idx = np.array([1] * 10)                                # true cardboard, answered paper
        shared = calibration.choose_limits(probs, idx, CLASSES, target=0.9, min_support=5, bin_of={"paper": "blue", "cardboard": "blue"})
        alone = calibration.choose_limits(probs, idx, CLASSES, target=0.9, min_support=5)
        self.assertEqual(shared["paper"][0], 0.4)
        self.assertEqual(alone["paper"][0], 0.95)


class Scripts(unittest.TestCase):
    def test_classifier_applies_the_temperature(self):
        d = Path(tempfile.mkdtemp())
        (d / "classes.json").write_text(json.dumps({"classes": CLASSES, "unsure": "inconnu", "input": "input", "temperature": 2.0}))

        class Session:
            def run(self, _, feed):
                return [np.array([[4, 0, 0, 0]], dtype=np.float32)]
        img = Image.new("RGB", (32, 32), (10, 10, 10))
        p2 = Classifier(d, session=Session()).probs(img)["paper"]
        (d / "classes.json").write_text(json.dumps({"classes": CLASSES, "unsure": "inconnu", "input": "input"}))
        p1 = Classifier(d, session=Session()).probs(img)["paper"]
        self.assertLess(p2, p1)                                  # a higher temperature lowers the confidence
        (d / "classes.json").write_text(json.dumps({"classes": CLASSES, "input": "input", "temperature": 0}))
        with self.assertRaises(ModelError):
            Classifier(d, session=Session())

    def test_analyse_and_render(self):
        logits, idx = overconfident()
        true = [CLASSES[i] for i in idx]
        res = calibrate.analyse(logits, true, CLASSES, "inconnu", {"paper": "blue", "cardboard": "blue", "glass": "white"}, 0.9)
        self.assertGreater(res["temperature"], 1.0)
        self.assertLess(res["ece"][1], res["ece"][0])
        text = calibrate.render(res, CLASSES, "own photos", 0.9)
        self.assertIn("Temperature T =", text)
        self.assertIn("| glass |", text)

    def test_calibrate_stops_without_enough_photos(self):
        d = Path(tempfile.mkdtemp())
        (d / "classes.json").write_text(json.dumps({"classes": CLASSES}))
        (d / "recycling.onnx").write_bytes(b"x")
        self.assertEqual(calibrate.main(["--model-dir", str(d), "--out", str(d / "r.md")]), 2)


class Export(unittest.TestCase):
    def store(self, root):
        return LogStore(root / "logs", root / "corr", ["paper", "glass"])

    def test_only_corrected_entries_are_exported_including_archived_ones(self):
        root = Path(tempfile.mkdtemp())
        st = self.store(root)
        a = st.add(Image.new("RGB", (8, 8), (1, 2, 3)), "paper", {"paper": .9}, .8, "paper")
        st.add(Image.new("RGB", (8, 8), (4, 5, 6)), "glass", {"glass": .9}, .8, "glass")            # not corrected: stays out
        st.correct(a["id"], "glass")
        st.archive()                                                                              # the page button moved it
        from datetime import datetime, timedelta
        b = st.add(Image.new("RGB", (8, 8), (7, 8, 9)), None, {}, .8, "inconnu", now=datetime.now().astimezone() + timedelta(seconds=5))
        st.correct(b["id"], "rien")
        out = root / "export"
        n, missing = export_dataset.export(root / "logs", out)
        self.assertEqual((n, missing), (2, 0))
        self.assertTrue((out / "glass" / f"{a['id']}.jpg").is_file())
        self.assertTrue((out / "rien" / f"{b['id']}.jpg").is_file())
        rows = list(csv.DictReader((out / "manifest.csv").open(encoding="utf-8")))
        self.assertEqual({r["id"]: r["label"] for r in rows}, {a["id"]: "glass", b["id"]: "rien"})

    def test_running_twice_gives_the_same_result(self):
        root = Path(tempfile.mkdtemp())
        st = self.store(root)
        e = st.add(Image.new("RGB", (8, 8)), "paper", {}, .8, "paper")
        st.correct(e["id"], "paper")
        out = root / "export"
        export_dataset.export(root / "logs", out)
        first = (out / "manifest.csv").read_bytes()
        export_dataset.export(root / "logs", out)
        self.assertEqual((out / "manifest.csv").read_bytes(), first)
        self.assertEqual(sorted(p.name for p in out.rglob("*.jpg")), [f"{e['id']}.jpg"])

    def test_no_correction_gives_an_empty_manifest_and_a_missing_folder_stops(self):
        root = Path(tempfile.mkdtemp())
        self.store(root)
        self.assertEqual(export_dataset.main(["--log-dir", str(root / "logs"), "--out", str(root / "o")]), 0)
        self.assertEqual((root / "o" / "manifest.csv").read_text().strip(), "id,label,predicted,decision,file")
        self.assertEqual(export_dataset.main(["--log-dir", str(root / "nope")]), 2)


class TrainOptions(unittest.TestCase):
    def test_corrected_photos_join_the_own_photos(self):
        import argparse
        import train
        root = Path(tempfile.mkdtemp())
        for d, n in (("own/glass", 1), ("corr/glass", 2), ("corr/rien", 1), ("corr/paper", 1)):
            (root / d).mkdir(parents=True)
            for i in range(n):
                Image.new("RGB", (8, 8)).save(root / d / f"{i}.jpg")
        (root / "data").mkdir()
        (root / "data" / "external").mkdir()
        (root / "data" / "external" / "manifest.csv").write_text("source,source_class,file,label,licence\n")
        a = argparse.Namespace(data_dir=str(root / "data"), val_ratio=0.2, seed=42, own_dir=str(root / "own"), corrections_dir=str(root / "corr"),
                               extra_dir=None, own_repeat=2, max_per_class=0)
        train_list, _, _, _, n_own, _ = train.build_lists(a, ["paper", "glass", "inconnu"])
        self.assertEqual(a.n_corrected, 3)                       # `rien` is not a class: left out
        self.assertEqual(n_own, 4)
        self.assertEqual(sorted(c for _, c in train_list).count("glass"), 6)   # (1 own + 2 corrected) x 2
        a.corrections_dir = ""
        train.build_lists(a, ["paper", "glass", "inconnu"])
        self.assertEqual(a.n_corrected, 0)

    def test_own_repeat_and_degrade(self):
        import random
        import train
        random.seed(1)
        img = Image.effect_noise((64, 48), 60).convert("RGB")
        out = train.Degrade(p=1.0)(img)
        self.assertEqual(out.size, img.size)
        self.assertNotEqual(out.tobytes(), img.tobytes())
        self.assertEqual(train.Degrade(p=0.0)(img).tobytes(), img.tobytes())


if __name__ == "__main__":
    unittest.main()
