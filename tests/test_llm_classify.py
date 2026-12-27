"""TG-94: the LLM experiment, with a fake server (no network)."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
spec = importlib.util.spec_from_file_location("llm_classify", ROOT / "scripts" / "llm_classify.py")
lc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lc)

CLASSES = ["paper", "cardboard", "glass", "plastic", "metal", "inconnu"]


def tree(d, per=3):
    for c in CLASSES:
        (Path(d) / "photos" / c).mkdir(parents=True)
        for i in range(per):
            Image.new("RGB", (800, 600), (CLASSES.index(c) * 30, 80, 80)).save(Path(d) / "photos" / c / f"{c}_o{i}_001.jpg")
    (Path(d) / "classes.json").write_text(json.dumps({"classes": CLASSES}))
    return str(Path(d) / "photos"), str(Path(d) / "classes.json")


class Parse(unittest.TestCase):
    def test_first_class_named_wins(self):
        self.assertEqual(lc.parse_answer("Glass.", CLASSES), ("glass", True))
        self.assertEqual(lc.parse_answer("I think plastic, maybe metal", CLASSES), ("plastic", True))
        self.assertEqual(lc.parse_answer("**carton**", CLASSES), ("inconnu", False))
        self.assertEqual(lc.parse_answer("", CLASSES), ("inconnu", False))

    def test_a_class_inside_another_word_does_not_count(self):
        self.assertEqual(lc.parse_answer("plasticky", CLASSES), ("inconnu", False))


class Run(unittest.TestCase):
    data = tempfile.mkdtemp()
    ENV = {"SCHOOL_BASE_URL": "http://x", "SCHOOL_API_KEY": "k", "AI_MODEL_FAST": "m", "DEMO": "0"}

    def run_main(self, argv, call):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, self.ENV), mock.patch.object(lc.check_llm, "load_env", return_value=dict(self.ENV)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lc.main(argv + (["--data-dir", self.data] if "--data-dir" not in argv else []), call=call, sleep=lambda s: None)
        return code, out.getvalue(), err.getvalue()

    def test_dry_run_sends_nothing(self):
        sent = []
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            code, out, _ = self.run_main(["--folder", folder, "--classes", cj, "--dry-run", "--limit", "2"], lambda *a, **k: sent.append(a))
        self.assertEqual((code, sent), (0, []))
        self.assertIn("[DRY]", out)
        self.assertIn("12 photos", out)

    def test_perfect_answers_give_accuracy_one_and_a_report(self):
        import base64
        sent = []

        def call(base, path, key, payload, style="openai", **k):
            url = payload["messages"][0]["content"][1]["image_url"]["url"]
            self.assertTrue(url.startswith("data:image/jpeg;base64,"))
            img = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
            self.assertLessEqual(max(img.size), 512)
            sent.append(1)
            red = img.getpixel((5, 5))[0]  # the red level of the fake photo tells its class (index * 30)
            return 200, {"choices": [{"message": {"content": CLASSES[round(red / 30)]}}]}, ""

        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            code, out, _ = self.run_main(["--folder", folder, "--classes", cj, "--limit", "1", "--out", str(Path(d) / "r.md"),
                                          "--onnx", str(Path(d) / "none.onnx")], call)
            self.assertEqual(code, 0)
            self.assertEqual(len(sent), 6)
            report = (Path(d) / "r.md").read_text()
            self.assertIn("Accuracy: **1.000**", report)
            self.assertIn("| school model m | 1.000 |", report)
            self.assertNotIn("Limit: 0.00", report)

    def test_failed_calls_are_counted(self):
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            code, out, err = self.run_main(["--folder", folder, "--classes", cj, "--limit", "1", "--onnx", "/none"],
                                           lambda *a, **k: (0, None, "timed out"))
        self.assertEqual(code, 1)
        self.assertIn("no answer at all", err)


    def test_failed_calls_are_retried_then_kept_and_a_second_run_asks_only_the_missing(self):
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            self.data = str(Path(d) / "data")
            args = ["--folder", folder, "--classes", cj, "--limit", "1", "--onnx", "/none", "--out", str(Path(d) / "r.md")]
            seen = []

            def flaky(base, path, key, payload, style="openai", **k):
                seen.append(1)
                n = len(seen)
                if n <= 2:                       # the first photo: two failures, then an answer
                    return 0, None, ""
                return 200, {"choices": [{"message": {"content": "glass"}}]}, ""
            code, out, _ = self.run_main(args, flaky)
            self.assertEqual(code, 0)
            self.assertEqual(len(seen), 8)       # 6 photos + 2 retries
            self.assertTrue(list((Path(self.data) / "llm").glob("answers_school_m.csv")))
            # a photo is lost for good (5 failures): the next run asks only that one
            seen.clear()
            kept = lc.load_answers(Path(self.data) / "llm" / "answers_school_m.csv")
            lost = sorted(kept)[0]
            del kept[lost]
            lc.save_answers(Path(self.data) / "llm" / "answers_school_m.csv", kept)
            code, out, _ = self.run_main(args, lambda *a, **k: seen.append(1) or (200, {"choices": [{"message": {"content": "paper"}}]}, ""))
            self.assertEqual(len(seen), 1)
            self.assertIn("answered: 6", (Path(d) / "r.md").read_text())

    def test_replay_needs_no_server(self):
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            self.data = str(Path(d) / "data")
            args = ["--folder", folder, "--classes", cj, "--limit", "1", "--onnx", "/none", "--out", str(Path(d) / "r.md")]
            self.run_main(args, lambda *a, **k: (200, {"choices": [{"message": {"content": "metal"}}]}, ""))

            def boom(*a, **k):
                raise AssertionError("the server must not be called")
            code, out, _ = self.run_main(args + ["--replay"], boom)
            self.assertEqual(code, 0)
            self.assertIn("answered: 6", (Path(d) / "r.md").read_text())

    def test_a_thinking_model_gets_more_tokens_than_the_fast_one(self):
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            self.data = str(Path(d) / "data")
            seen = []

            def call(base, path, key, payload, style="openai", **k):
                seen.append(payload["max_tokens"])
                return 200, {"choices": [{"message": {"content": "glass"}}]}, ""
            base = ["--folder", folder, "--classes", cj, "--limit", "1", "--onnx", "/none", "--out", str(Path(d) / "r.md")]
            self.run_main(base, call)                                           # model m = AI_MODEL_FAST
            self.run_main(base + ["--model", "other", "--data-dir", str(Path(d) / "d2")], call)
            self.run_main(base + ["--model", "third", "--tokens", "700", "--data-dir", str(Path(d) / "d3")], call)
        self.assertEqual(set(seen[:6]), {300})
        self.assertEqual(set(seen[6:12]), {2000})
        self.assertEqual(set(seen[12:]), {700})

    def test_demo_day_refuses_the_external_llm(self):
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            env = dict(self.ENV, DEMO="1")
            with mock.patch.object(lc.check_llm, "load_env", return_value=env), contextlib.redirect_stderr(io.StringIO()) as err:
                code = lc.main(["--folder", folder, "--classes", cj, "--provider", "external"])
        self.assertEqual(code, 2)
        self.assertIn("DEMO=1", err.getvalue())

    def test_missing_key_is_2(self):
        with tempfile.TemporaryDirectory() as d:
            folder, cj = tree(d)
            env = {"SCHOOL_BASE_URL": "", "SCHOOL_API_KEY": ""}
            with mock.patch.object(lc.check_llm, "load_env", return_value=env), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(lc.main(["--folder", folder, "--classes", cj, "--limit", "1"]), 2)


if __name__ == "__main__":
    unittest.main()
