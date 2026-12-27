#!/usr/bin/env python3
"""Calibrate the probabilities of a model and propose the decision limits (spec section 7 rules 4 and 5, TG-136, TG-138).

    python3 scripts/calibrate.py --model-dir models --public-csv models/validation.csv --own test_photos          # report only
    python3 scripts/calibrate.py --model-dir models --public-csv models/validation.csv --own test_photos --write  # + temperature in classes.json

Photos used: the validation list (public photos) and/or the own photos of the dog camera (folder with one sub-folder per class). By default
the own photos are used alone when there are at least 20 of them, else the public ones (`--on own|public|both`): the own photos are the
real target, the public ones are cleaner than the dog camera and make a model look too good.
Result: the temperature T (p = softmax(logits / T), written to classes.json by --write, read by the application and by evaluate.py), the
error before and after (NLL, ECE), and a line `CONF_THRESHOLDS=...` for .env: the smallest limit per class for which at least
`--target` of the answers of that class go to the right bin (paper and cardboard share a bin). The limits are NOT written anywhere.
Report: docs/reports/calibration.md. Exit 0 = done, 2 = something to fix first.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import evaluate  # noqa: E402
from pidog_recycling import calibration, config, metrics  # noqa: E402


def bins_of_classes():
    """class -> bin colour, from .env (BINS), empty when the settings cannot be read here."""
    try:
        s = config.load_settings(os.environ, ROOT, pi=False, has_webcam=False)
    except config.ConfigError:
        return {}
    out = {}
    for b in s.bins:
        for c in b.classes:
            out[c] = b.colour
    for c, target in s.fold_into.items():
        if c not in out and target in out:
            out[c] = out[target]
    return out


def analyse(logits, true, classes, unsure, bin_of, target):
    idx = np.array([classes.index(c) for c in true])
    t = calibration.fit_temperature(logits, idx)
    before, after = metrics.softmax(logits), metrics.softmax(logits / t)
    limits = calibration.choose_limits(after, idx, classes, unsure, target=target, bin_of=bin_of)
    return {"temperature": t, "photos": len(idx),
            "nll": (calibration.nll(logits, idx, 1.0), calibration.nll(logits, idx, t)),
            "ece": (calibration.expected_calibration_error(before, idx), calibration.expected_calibration_error(after, idx)),
            "limits": limits}


def render(res, classes, source, target):
    lines = [f"# Calibration - {time.strftime('%Y-%m-%d')}", "",
             f"Photos used: {res['photos']} ({source}). Temperature T = **{res['temperature']:.2f}** "
             f"({'softens an over-confident model' if res['temperature'] > 1 else 'sharpens an under-confident model' if res['temperature'] < 1 else 'no change'}).", "",
             "| | before (T=1) | after |", "|---|---|---|",
             f"| negative log-likelihood | {res['nll'][0]:.3f} | {res['nll'][1]:.3f} |",
             f"| expected calibration error (ECE) | {res['ece'][0]:.3f} | {res['ece'][1]:.3f} |", "",
             f"Limit per class (smallest limit with at least {target:.0%} of the answers of the class in the right bin; paper and cardboard share a bin):", "",
             "| class | limit | answers at that limit | share right |", "|---|---|---|---|"]
    for c, (limit, n, prec) in res["limits"].items():
        lines.append(f"| {c} | {limit:.2f} | {n} | {'-' if prec is None else f'{prec:.2f}'} |")
    lines += ["", "A limit of 0.95 with no answers means: not enough photos to trust a lower one. These numbers are suggestions for `CONF_THRESHOLDS` "
              "(spec 5.10), tuned on the same photos as the temperature: check them on photos that were in neither.", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model-dir", default=str(ROOT / "models"))
    ap.add_argument("--public-csv")
    ap.add_argument("--own", help="folder with one sub-folder per class (own photos of the dog camera)")
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--on", choices=("own", "public", "both"), help="which photos fit the temperature (default: own if >= 20, else public)")
    ap.add_argument("--target", type=float, default=0.90, help="share of right answers wanted per class (default 0.90)")
    ap.add_argument("--write", action="store_true", help="write the temperature in classes.json")
    ap.add_argument("--out", default=str(ROOT / "docs" / "reports" / "calibration.md"))
    a = ap.parse_args(argv)
    folder = Path(a.model_dir)
    onnx, info_file = folder / "recycling.onnx", folder / "classes.json"
    for f in (onnx, info_file):
        if not f.is_file():
            print(f"STOP: {f} not found", file=sys.stderr)
            return 2
    info = json.loads(info_file.read_text(encoding="utf-8"))
    classes, unsure = info["classes"], info.get("unsure", "inconnu")
    own = pub = []
    if a.own:
        own, _ = evaluate.items_from_folder(a.own, classes)
        own = [(p, c) for p, c in own if Path(p).is_file()]
    if a.public_csv:
        pub = [(p, c) for p, c in evaluate.items_from_csv(a.public_csv, a.data_dir) if Path(p).is_file()]
    use = a.on or ("own" if len(own) >= 20 else "public")
    items = {"own": own, "public": pub, "both": own + pub}[use]
    if len(items) < 20:
        print(f"STOP: only {len(items)} photos for '{use}' (need at least 20). Give --own and/or --public-csv.", file=sys.stderr)
        return 2
    logits = evaluate.logits_of(evaluate.load_session(onnx), [p for p, _ in items])
    res = analyse(logits, [c for _, c in items], classes, unsure, bins_of_classes(), a.target)
    text = render(res, classes, f"{use} photos", a.target)
    print(text)
    line = ",".join(f"{c}={l:.2f}" for c, (l, _, _) in res["limits"].items())
    print(f"Suggestion for .env:  CONF_THRESHOLDS={line}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(text + f"\nSuggestion for `.env`: `CONF_THRESHOLDS={line}`\n", encoding="utf-8")
    if a.write:
        info["temperature"] = res["temperature"]
        info_file.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"temperature {res['temperature']:.2f} written in {info_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
