import contextlib
import importlib.util
import io
import tempfile
import os
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("split_dataset", ROOT / "scripts" / "split_dataset.py")
sd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sd)


def make_raw(folder: Path, per_object=5, objects=10):
    for label in ("paper", "cardboard", "plastic", "metal", "glass"):
        d = folder / label
        d.mkdir(parents=True)
        for o in range(objects):
            for n in range(per_object):
                (d / f"{label}_obj{o:02d}_{n:03d}.jpg").write_bytes(b"x")


def run(argv):
    clean = {k: v for k, v in os.environ.items() if k not in ("BINS", "LABELS", "BIN_COLORS", "BIN_YAWS")}   # not the owner's .env
    with contextlib.redirect_stdout(io.StringIO()), mock.patch.dict(os.environ, clean, clear=True):
        return sd.main(argv)


def paths(tmp):
    return ["--raw", str(Path(tmp) / "raw"), "--train-out", str(Path(tmp) / "train"),
            "--test-out", str(Path(tmp) / "test"), "--split-json", str(Path(tmp) / "split.json")]


class SplitTests(unittest.TestCase):
    def test_no_leakage_ratio_and_repeatable(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_raw(Path(tmp) / "raw")
            out = Path(tmp)
            self.assertEqual(run(paths(tmp)), 0)
            first = {p.relative_to(out) for p in out.rglob("*.jpg") if "raw" not in p.parts}
            for label in ("paper", "cardboard", "plastic", "metal", "glass"):
                train = {sd.object_key(p, label)[0] for p in (out / "train" / label).glob("*.jpg")}
                test = {sd.object_key(p, label)[0] for p in (out / "test" / label).glob("*.jpg")}
                self.assertFalse(train & test, "same object on both sides")
                n_test = len(list((out / "test" / label).glob("*.jpg")))
                self.assertEqual(len(list((out / "train" / label).glob("*.jpg"))) + n_test, 50)
                self.assertTrue(8 <= n_test <= 15, n_test)
            self.assertEqual(run(paths(tmp)), 0)  # again: same split
            self.assertEqual(first, {p.relative_to(out) for p in out.rglob("*.jpg") if "raw" not in p.parts})
            self.assertTrue((out / "split.json").is_file())

    def test_missing_class_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw"
            make_raw(raw)
            for p in (raw / "plastic").iterdir():
                p.unlink()
            self.assertEqual(run(paths(tmp) + ["--dry-run"]), 1)

    def test_single_object_keeps_training_side(self):
        files = [Path(f"glass_bottle_{i:03d}.jpg") for i in range(4)]
        train, test, n, bad = sd.split_label(files, "glass", 0.2, 1)
        self.assertEqual((len(train), len(test), n, bad), (4, 0, 1, 0))


if __name__ == "__main__":
    unittest.main()
