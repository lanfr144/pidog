#!/usr/bin/env python3
"""TG-64: check models/recycling.onnx with onnxruntime ONLY (this script and what it imports never import torch).

    python3 scripts/check_onnx.py [--model models/recycling.onnx] [--classes models/classes.json] [--photo some.jpg]

Checks: the file loads; the input is (batch, 3, 224, 224) float; the output has one value per class of classes.json; the
probabilities of a real or grey picture sum to 1; torch was not imported. Exit 0 = OK, 1 = a check failed, 2 = file missing.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pidog_recycling import imageprep, metrics  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default=str(ROOT / "models" / "recycling.onnx"))
    ap.add_argument("--classes", default=str(ROOT / "models" / "classes.json"))
    ap.add_argument("--photo")
    a = ap.parse_args(argv)
    for f in (a.model, a.classes):
        if not Path(f).is_file():
            print(f"[MISSING] {f}")
            return 2
    import onnxruntime as ort
    classes = json.loads(Path(a.classes).read_text(encoding="utf-8"))["classes"]
    ok = True

    def check(name, good, detail=""):
        nonlocal ok
        ok = ok and good
        print(f"[{'OK  ' if good else 'FAIL'}] {name} {detail}")

    sess = ort.InferenceSession(a.model, providers=["CPUExecutionProvider"])
    inp = sess.get_inputs()[0]
    check("input shape", len(inp.shape) == 4 and list(inp.shape[1:]) == [3, imageprep.SIZE, imageprep.SIZE], str(inp.shape))
    x = imageprep.preprocess(a.photo)[None] if a.photo else np.zeros((1, 3, imageprep.SIZE, imageprep.SIZE), dtype=np.float32)
    t0 = time.perf_counter()
    out = np.asarray(sess.run(None, {inp.name: x.astype(np.float32)})[0])
    ms = (time.perf_counter() - t0) * 1000
    check("one output value per class", out.shape == (1, len(classes)), f"{out.shape} vs {len(classes)} classes")
    p = metrics.softmax(out)[0]
    check("probabilities sum to 1", abs(float(p.sum()) - 1.0) < 1e-4)
    best = int(np.argmax(p))
    print(f"        answer: {classes[best]} p={p[best]:.2f}, {ms:.0f} ms on this machine")
    check("torch not imported", "torch" not in sys.modules)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
