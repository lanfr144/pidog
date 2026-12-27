"""Picture in, probability per class out (spec section 12). ONNX Runtime on the CPU, no torch: it runs on the Pi.

    clf = Classifier("models")            # needs models/recycling.onnx and models/classes.json
    probs = clf.probs(pil_image)          # {"paper": 0.01, ..., "inconnu": 0.02}, the values add up to 1

The picture is prepared by `imageprep.preprocess`, the same function as in training and evaluation.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .imageprep import preprocess
from .metrics import softmax


class ModelError(RuntimeError):
    """The model files are missing or do not fit each other."""


class Classifier:
    def __init__(self, model_dir="models", session=None):
        folder = Path(model_dir)
        info_file = folder / "classes.json"
        if not info_file.is_file():
            raise ModelError(f"{info_file} not found (train a model first: scripts/train.py)")
        info = json.loads(info_file.read_text(encoding="utf-8"))
        self.classes = list(info["classes"])
        self.unsure = info.get("unsure", "inconnu")
        if session is None:
            onnx = folder / "recycling.onnx"
            if not onnx.is_file():
                raise ModelError(f"{onnx} not found (train a model first: scripts/train.py)")
            import onnxruntime as ort
            opts = ort.SessionOptions()
            opts.log_severity_level = 3
            session = ort.InferenceSession(str(onnx), sess_options=opts, providers=["CPUExecutionProvider"])
        self.session = session
        self.input_name = info.get("input", "input")
        self.temperature = float(info.get("temperature", 1.0))     # scripts/calibrate.py; 1.0 = raw softmax
        if self.temperature <= 0:
            raise ModelError("temperature in classes.json must be positive")

    def probs(self, image) -> dict:
        x = preprocess(image)[None]
        logits = self.session.run(None, {self.input_name: x})[0][0]
        if len(logits) != len(self.classes):
            raise ModelError(f"the model gives {len(logits)} values, classes.json has {len(self.classes)} classes")
        p = softmax(np.asarray(logits, dtype=np.float64) / self.temperature)
        return {c: float(v) for c, v in zip(self.classes, p)}
