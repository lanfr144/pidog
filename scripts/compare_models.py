#!/usr/bin/env python3
"""Compare several trained models on the same photos and write one report. onnxruntime only: no torch.

    python3 scripts/compare_models.py --model old=models/old --model all=models/all \\
        --public-csv models/validation.csv --crab-val $DATA_DIR/crab_crops/val --own data/raw

Each model is a folder with recycling.onnx and classes.json (scripts/train.py --out). The photo sets, all unseen by the training:
  --public-csv  the provisional validation of the public photos (the same list for every model; clean photos, NOT the test)
  --crab-val    crops of the CRAB validation photos (folders = classes; only plastic and metal exist there)
  --own         own photos of the dog camera, folders = classes (data/raw/<class> or test_photos/<class>); the real target
The decision rule is the one of the application (limit per class of .env, else CONF_THRESHOLD). Per set and model: photos, accuracy (a
"not sure" answer on a photo of a bin class counts as an error), share of "not sure", accuracy of the SURE answers only, macro F1, then the
recall per class. Report: docs/reports/model_comparison.md. Exit 0 = done, 2 = something to fix first.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import evaluate  # noqa: E402
from pidog_recycling import dataset, metrics  # noqa: E402


def sure_accuracy(true, pred, unsure=metrics.UNSURE):
    """Share of correct answers among the answers that are not `inconnu`; None when every answer is `inconnu`."""
    pairs = [(t, p) for t, p in zip(true, pred) if p != unsure]
    return sum(t == p for t, p in pairs) / len(pairs) if pairs else None


def macro_f1(res):
    vals = [r["f1"] for r in res["per_class"].values() if r["photos"] and r["f1"] is not None]
    return sum(vals) / len(vals) if vals else None


def load_set(kind, arg, classes, data_dir):
    if kind == "public":
        items = evaluate.items_from_csv(arg, data_dir)
    else:
        items, _ = evaluate.items_from_folder(arg, classes)
    return [(p, c) for p, c in items if Path(p).is_file()]


def compare(models, sets, classes, default, thresholds, load_session=None):
    """{set name: {model name: result dict}}."""
    load_session = load_session or evaluate.load_session
    out = {}
    for sname, items in sets.items():
        out[sname] = {}
        for mname, onnx in models.items():
            res, true, pred = evaluate.run(load_session(onnx), items, classes, default, thresholds)
            res["sure_accuracy"], res["macro_f1"] = sure_accuracy(true, pred), macro_f1(res)
            out[sname][mname] = res
    return out


def render(results, sets, classes, models, notes):
    lines = [f"# Model comparison - {time.strftime('%Y-%m-%d')}", ""]
    lines += notes + [""] if notes else []
    for sname, items in sets.items():
        lines += [f"## {sname}", "", f"{len(items)} photos: " + ", ".join(f"{c} {n}" for c, n in dataset.count(items).items()), "",
                  "| model | accuracy | not sure | accuracy of the sure answers | macro F1 |", "|---|---|---|---|---|"]
        for m in models:
            r = results[sname][m]
            lines.append(f"| {m} | {evaluate.fmt(r['accuracy'])} | {evaluate.fmt(r['not_sure_share'])} | {evaluate.fmt(r['sure_accuracy'])} | {evaluate.fmt(r['macro_f1'])} |")
        present = [c for c in classes if any(results[sname][m]["per_class"][c]["photos"] for m in models)]
        lines += ["", "Recall per class:", "", "| model | " + " | ".join(f"{c} ({results[sname][models_first(models)]['per_class'][c]['photos']})" for c in present) + " |",
                  "|---|" + "---|" * len(present)]
        for m in models:
            lines.append(f"| {m} | " + " | ".join(evaluate.fmt(results[sname][m]["per_class"][c]["recall"]) for c in present) + " |")
        lines.append("")
    return "\n".join(lines)


def models_first(models):
    return next(iter(models))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", action="append", required=True, help="name=folder (recycling.onnx + classes.json), at least two")
    ap.add_argument("--public-csv")
    ap.add_argument("--crab-val")
    ap.add_argument("--own")
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "reports" / "model_comparison.md"))
    a = ap.parse_args(argv)
    models, class_lists = {}, {}
    for spec in a.model:
        name, _, folder = spec.partition("=")
        onnx, cj = Path(folder) / "recycling.onnx", Path(folder) / "classes.json"
        if not name or not onnx.is_file() or not cj.is_file():
            print(f"STOP: {spec}: need name=folder with recycling.onnx and classes.json (scripts/train.py --out).", file=sys.stderr)
            return 2
        models[name] = onnx
        class_lists[name] = json.loads(cj.read_text(encoding="utf-8"))["classes"]
    if len({tuple(v) for v in class_lists.values()}) != 1:
        print("STOP: the models do not have the same classes, they cannot be compared.", file=sys.stderr)
        return 2
    classes = next(iter(class_lists.values()))
    sets, notes = {}, []
    for kind, label, arg in (("public", "Provisional validation, public photos (clean photos, NOT the test)", a.public_csv),
                             ("crab", "CRAB validation crops (plastic and metal only, other kind of photos)", a.crab_val),
                             ("own", "Own photos of the dog camera (the real target)", a.own)):
        if arg:
            items = load_set(kind, arg, classes, a.data_dir)
            if items:
                sets[label] = items
            else:
                notes.append(f"No photo found for: {label} ({Path(arg).name}).")
    if not sets:
        print("STOP: no photo set (give --public-csv, --crab-val or --own).", file=sys.stderr)
        return 2
    default, thresholds = evaluate.thresholds_from_env()
    results = compare(models, sets, classes, default, thresholds)
    notes.append(f"Limit of the decision rule: {default:.2f}" + (f", per class {thresholds}" if thresholds else "") + ".")
    text = render(results, sets, classes, models, notes)
    print(text)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
