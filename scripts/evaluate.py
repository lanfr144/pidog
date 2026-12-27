#!/usr/bin/env python3
"""Evaluate the ONNX classifier on photos it never saw and write the report (TG-67, TG-68). onnxruntime only: no torch.

    python3 scripts/evaluate.py --folder test_photos                    # TEST: own photos of the dog, folders = classes
    python3 scripts/evaluate.py --csv models/validation.csv             # provisional validation (public photos, needs DATA_DIR)

Decision rule of the application (spec 5.2): the best class is sure if p >= its limit (CONF_THRESHOLD / CONF_THRESHOLDS of .env),
otherwise the answer is "not sure" (`inconnu`). Report: precision, recall, specificity, F1 per class, accuracy, the confusion
matrix and the share of "not sure" answers. The numeric targets are set in plan.md after the first model, not here.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pidog_recycling import dataset, imageprep, metrics  # noqa: E402


def load_session(model):
    import onnxruntime as ort
    return ort.InferenceSession(str(model), providers=["CPUExecutionProvider"])


def logits_of(session, paths, batch=32):
    """Raw network output (N, classes) for the photos."""
    name = session.get_inputs()[0].name
    out = []
    for i in range(0, len(paths), batch):
        x = np.stack([imageprep.preprocess(p) for p in paths[i:i + batch]]).astype(np.float32)
        out.append(np.asarray(session.run(None, {name: x})[0]))
    return np.concatenate(out) if out else np.zeros((0, 0), dtype=np.float32)


def predict(session, paths, batch=32, temperature=1.0):
    """Probabilities (N, classes) for the photos; `temperature` comes from classes.json (scripts/calibrate.py)."""
    name = session.get_inputs()[0].name
    out = []
    for i in range(0, len(paths), batch):
        x = np.stack([imageprep.preprocess(p) for p in paths[i:i + batch]]).astype(np.float32)
        out.append(metrics.softmax(np.asarray(session.run(None, {name: x})[0]) / temperature))
    return np.concatenate(out) if out else np.zeros((0, 0), dtype=np.float32)


def items_from_folder(folder, classes):
    items, skipped = [], []
    for d in sorted(Path(folder).iterdir()):
        if not d.is_dir():
            continue
        if d.name not in classes:
            skipped.append(d.name)
            continue
        items += [(p, d.name) for p in sorted(d.rglob("*")) if p.suffix.lower() in dataset.IMG]
    return items, skipped


def items_from_csv(csv_path, data_dir):
    root = Path(data_dir).expanduser()
    with open(csv_path, newline="", encoding="utf-8") as fh:
        return [(root / r["file"], r["label"]) for r in csv.DictReader(fh)]


def thresholds_from_env():
    """(default limit, per-class limits) from .env; falls back to CONF_THRESHOLD alone when the settings cannot be read here."""
    from pidog_recycling import config
    try:
        s = config.load_settings(os.environ, ROOT, pi=False, has_webcam=False)
        return s.conf_threshold, dict(s.thresholds)
    except config.ConfigError:
        return float(os.environ.get("CONF_THRESHOLD") or 0.80), {}


def run(session, items, classes, default, thresholds, temperature=1.0):
    probs = predict(session, [p for p, _ in items], temperature=temperature)
    true = [c for _, c in items]
    pred = [metrics.decide(row, classes, thresholds, default)[0] for row in probs]
    return metrics.summary(true, pred, classes), true, pred


def fmt(x):
    return "-" if x is None else f"{x:.3f}"


def render(res, classes, title, default, thresholds):
    lines = [f"# {title}", "", f"Photos: {res['total']}. Limit: {default:.2f}" + (f", per class {thresholds}" if thresholds else "") + ".", "",
             f"Accuracy: **{fmt(res['accuracy'])}**. Share of \"not sure\" answers: {fmt(res['not_sure_share'])} "
             f"(among the photos of bin classes: {fmt(res['not_sure_share_of_bin_photos'])}).", "",
             "| class | photos | precision | recall | specificity | F1 |", "|---|---|---|---|---|---|"]
    for c in classes:
        r = res["per_class"][c]
        lines.append(f"| {c} | {r['photos']} | {fmt(r['precision'])} | {fmt(r['recall'])} | {fmt(r['specificity'])} | {fmt(r['f1'])} |")
    lines += ["", "Confusion matrix (rows = true class, columns = answer):", "", "| true \\ answer | " + " | ".join(classes) + " |",
              "|---|" + "---|" * len(classes)]
    for i, c in enumerate(classes):
        lines.append(f"| {c} | " + " | ".join(str(int(v)) for v in res["confusion"][i]) + " |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default=str(ROOT / "models" / "recycling.onnx"))
    ap.add_argument("--classes", default=str(ROOT / "models" / "classes.json"))
    ap.add_argument("--folder", help="folder with one sub-folder per class (test_photos)")
    ap.add_argument("--csv", help="models/validation.csv (file, label), the files are under --data-dir")
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--out", help="report file (markdown); default docs/reports/evaluation_<test|validation>.md")
    ap.add_argument("--title")
    a = ap.parse_args(argv)
    if bool(a.folder) == bool(a.csv):
        print("STOP: give exactly one of --folder or --csv", file=sys.stderr)
        return 2
    for f in (a.model, a.classes):
        if not Path(f).is_file():
            print(f"STOP: {f} not found. Train first: python3 scripts/train.py", file=sys.stderr)
            return 2
    info = json.loads(Path(a.classes).read_text(encoding="utf-8"))
    classes, temperature = info["classes"], float(info.get("temperature", 1.0))
    if a.folder:
        items, skipped = items_from_folder(a.folder, classes)
        kind = "test"
        if skipped:
            print("not a class, skipped:", ", ".join(skipped))
    else:
        items, kind = items_from_csv(a.csv, a.data_dir), "validation"
    items = [(p, c) for p, c in items if Path(p).is_file()]
    if not items:
        print("STOP: no photos found.", file=sys.stderr)
        return 2
    default, thresholds = thresholds_from_env()
    res, _, _ = run(load_session(a.model), items, classes, default, thresholds, temperature)
    title = a.title or ("Evaluation on the test photos (own photos of the dog camera)" if kind == "test"
                        else "PROVISIONAL validation on public photos (not the test)")
    text = render(res, classes, f"{title} - {time.strftime('%Y-%m-%d')}", default, thresholds)
    print(text)
    out = Path(a.out) if a.out else ROOT / "docs" / "reports" / f"evaluation_{kind}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
