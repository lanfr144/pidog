#!/usr/bin/env python3
"""Compare several classifiers on the SAME photos (TG-75 follow-up, spec section 12): is the fine-tuned MobileNetV3-Small really the best choice?

    python3 scripts/compare_algos.py --dry-run                         # counts only, nothing is read
    python3 scripts/compare_algos.py                                   # public validation (the held-out list of models/validation.csv)
    python3 scripts/compare_algos.py --test-folder test_photos         # + the photos of the dog camera (the real test)
    python3 scripts/compare_algos.py --algos onnx,classic-svm          # a subset
    python3 scripts/compare_algos.py --own-dir data/train --own-weight 5

Candidates (`--algos`, default all that can run here):
  onnx         the model of the project, models/recycling.onnx (fine-tuned MobileNetV3-Small). It is only evaluated, never retrained here.
  classic-svm  classic features (HSV colour histogram, HOG gradients, grey statistics) + a support-vector machine with an RBF kernel.
               The plan's alternative "classic features + SVM". Needs only OpenCV and scikit-learn.
  cnn-svm      the ImageNet MobileNetV3-Small kept FROZEN as a feature extractor (576 numbers per photo) + the same kind of SVM.
               Needs torch and torchvision (PC only); skipped with a message when they are missing.

Same data for all: the training photos are the public photos that are NOT in the held-out list `--val-csv` (default models/validation.csv, the
validation set of the real model), plus the own photos of `--own-dir` (weighted `--own-weight` times), plus `--extra-dir` (repeatable, e.g. the
CRAB crops: the numbers may be written in the report, the photos never). The tests are the held-out public photos and, if given, `--test-folder`
(photos the model never saw, one folder per class, like scripts/evaluate.py).

For each candidate and test set the report gives the accuracy of the plain best guess, then with the confidence limit (`--limit`, default
CONF_THRESHOLD or 0.80): accuracy, share of "not sure", accuracy of the sure answers and the share of WRONG sure answers (the wrong bin), plus
the time per photo on this machine and what it would take to run it on the dog (the Pi has onnxruntime and OpenCV but no scikit-learn).
Result: docs/reports/algo_comparison.md (numbers only, no photo, no path). Exit 0 = done, 2 = something to fix first.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

from pidog_recycling import dataset, imageprep, metrics  # noqa: E402

ALGOS = ("onnx", "classic-svm", "cnn-svm")
NOTES = {
    "onnx": "runs on the dog today (onnxruntime, about 6 ms per photo on the Pi)",
    "classic-svm": "OpenCV features run on the dog; the SVM would have to be exported to numpy (the Pi has no scikit-learn)",
    "cnn-svm": "the frozen backbone would be exported to ONNX (torch, on the PC) and the SVM to numpy; two files instead of one",
}


# ---------------------------------------------------------------- features
def _prepared_rgb(source, size=224, resize=256):
    """The same geometry as imageprep.preprocess (shorter side to 256, centre crop 224), as an RGB uint8 array."""
    from PIL import Image
    img = source if isinstance(source, Image.Image) else Image.open(Path(source))
    img = img.convert("RGB")
    w, h = img.size
    scale = resize / min(w, h)
    nw, nh = max(resize, round(w * scale)), max(resize, round(h * scale))
    img = img.resize((nw, nh), Image.BILINEAR)
    left, top = (nw - size) // 2, (nh - size) // 2
    return np.asarray(img.crop((left, top, left + size, top + size)), dtype=np.uint8)


_HOG = None


def classic_features(source):
    """About 1900 numbers: colour (HSV histogram, square-rooted), shape and texture (HOG), brightness statistics, edge density."""
    import cv2
    global _HOG
    if _HOG is None:
        _HOG = cv2.HOGDescriptor((128, 128), (32, 32), (16, 16), (16, 16), 9)
    rgb = _prepared_rgb(source)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256]).ravel()
    hist = np.sqrt(hist / (hist.sum() + 1e-9))
    grey = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    hog = _HOG.compute(cv2.resize(grey, (128, 128))).ravel()
    stats = np.concatenate([rgb.reshape(-1, 3).mean(axis=0) / 255.0, rgb.reshape(-1, 3).std(axis=0) / 255.0])
    edges = np.array([cv2.Canny(grey, 80, 160).mean() / 255.0])
    return np.concatenate([hist, hog, stats, edges]).astype(np.float32)


def cnn_extractor():
    """(function paths -> (N, 576) features, None) with the frozen ImageNet MobileNetV3-Small, or (None, reason) when torch is missing."""
    try:
        import torch
        from torchvision import models
    except ImportError as e:
        return None, f"torch/torchvision not installed ({e.name})"
    net = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT).eval()
    body = torch.nn.Sequential(net.features, net.avgpool, torch.nn.Flatten())

    def extract(paths, batch=32):
        out = []
        with torch.no_grad():
            for i in range(0, len(paths), batch):
                x = torch.from_numpy(np.stack([imageprep.preprocess(p) for p in paths[i:i + batch]]).astype(np.float32))
                out.append(body(x).numpy())
        return np.concatenate(out) if out else np.zeros((0, 576), dtype=np.float32)
    return extract, None


def features(paths, fn):
    t0 = time.perf_counter()
    X = np.stack([fn(p) for p in paths]) if paths else np.zeros((0, 1), dtype=np.float32)
    return X, (time.perf_counter() - t0) * 1000 / max(1, len(paths))


# ---------------------------------------------------------------- data
def build_data(a, classes):
    data_dir = Path(a.data_dir).expanduser()
    public, missing = dataset.collect_public(data_dir, classes)
    held = None
    vcsv = Path(a.val_csv) if a.val_csv else None
    if vcsv and vcsv.is_file():
        import csv
        with open(vcsv, newline="", encoding="utf-8") as fh:
            held = {r["file"] for r in csv.DictReader(fh)}
    if held is not None:
        val = [(n, c) for n, c in public if n in held]
        train_pub = [(n, c) for n, c in public if n not in held]
    else:
        train_pub, val = dataset.split_validation(public, a.val_ratio, a.seed)
    train = [(str(data_dir / n), c) for n, c in train_pub]
    val = [(str(data_dir / n), c) for n, c in val]
    own = dataset.collect_own(Path(a.own_dir), classes) if a.own_dir else []
    extra = []
    for d in a.extra_dir or []:
        extra += dataset.collect_own(Path(d).expanduser(), classes)
    tests = {"public validation (held out)": dataset.cap_per_class(val, a.max_per_class, a.seed)}
    if a.test_folder:
        import evaluate
        items, skipped = evaluate.items_from_folder(a.test_folder, classes)
        tests[f"own test photos ({a.test_folder})"] = [(str(p), c) for p, c in items]
    train = dataset.cap_per_class(train, a.max_per_class, a.seed)
    return train, own, extra, tests, missing, held is not None


# ---------------------------------------------------------------- models
def fit_svm(X, y, w):
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.svm import SVC
    clf = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=10.0, gamma="scale", probability=True, class_weight="balanced", random_state=42))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # newer scikit-learn announces a change for probability=True; the result is the same here
        clf.fit(X, y, svc__sample_weight=w)
    return clf


def to_columns(clf_classes, probs, classes):
    """Probabilities in the column order of `classes` (a class never seen in training gets 0)."""
    out = np.zeros((probs.shape[0], len(classes)), dtype=np.float32)
    for j, c in enumerate(clf_classes):
        if c in classes:
            out[:, classes.index(c)] = probs[:, j]
    return out


def evaluate_probs(probs, true, classes, limit):
    """Plain best guess, then the decision rule with the limit."""
    best = [classes[int(np.argmax(r))] for r in probs]
    plain = float(np.mean([b == t for b, t in zip(best, true)])) if true else None
    pred = [metrics.decide(r, classes, None, limit)[0] for r in probs]
    res = metrics.summary(true, pred, classes)
    sure = [(p, t) for p, t in zip(pred, true) if p != dataset.UNSURE]
    wrong_sure = sum(1 for p, t in sure if p != t)
    return {"plain": plain, "limit": res["accuracy"], "not_sure": res["not_sure_share"],
            "sure_acc": (1 - wrong_sure / len(sure)) if sure else None, "wrong_sure": wrong_sure / len(true) if true else None,
            "per_class": res["per_class"], "confusion": res["confusion"], "best": best}


def run_algo(name, a, classes, train, own, extra, tests):
    """{test name: result} plus the timing, or (None, reason)."""
    info = {}
    if name == "onnx":
        import evaluate
        import json
        session = evaluate.load_session(a.model)
        cj = json.loads((Path(a.model).parent / "classes.json").read_text(encoding="utf-8"))
        temp = float(cj.get("temperature", 1.0))
        out = {}
        for tname, items in tests.items():
            t0 = time.perf_counter()
            probs = evaluate.predict(session, [p for p, _ in items], temperature=temp)
            info["ms"] = (time.perf_counter() - t0) * 1000 / max(1, len(items))
            out[tname] = evaluate_probs(probs, [c for _, c in items], classes, a.limit)
        return out, info
    if name == "classic-svm":
        fn, ms_fit = classic_features, None
    else:
        fn, reason = cnn_extractor()
        if fn is None:
            return None, reason
        ms_fit = None
    items = list(train) + list(own) + list(extra)
    if not items:
        return None, "no training photo"
    weights = np.array([1.0] * len(train) + [float(a.own_weight)] * len(own) + [1.0] * len(extra), dtype=np.float32)
    paths = [p for p, _ in items]
    y = np.array([c for _, c in items])
    if name == "classic-svm":
        X, _ = features(paths, fn)
    else:
        X = fn(paths)
    t0 = time.perf_counter()
    clf = fit_svm(X, y, weights)
    info["fit_s"] = time.perf_counter() - t0
    out = {}
    for tname, titems in tests.items():
        tp = [p for p, _ in titems]
        t0 = time.perf_counter()
        Xt = features(tp, fn)[0] if name == "classic-svm" else fn(tp)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            probs = to_columns(list(clf.classes_), clf.predict_proba(Xt), classes)
        info["ms"] = (time.perf_counter() - t0) * 1000 / max(1, len(titems))
        out[tname] = evaluate_probs(probs, [c for _, c in titems], classes, a.limit)
    return out, info


# ---------------------------------------------------------------- report
def f(x):
    return "-" if x is None else f"{x:.3f}"


def render(results, infos, skipped, tests, classes, a, counts):
    L = ["# Comparison of classifiers", "",
         f"Same photos for every candidate. Limit for the \"with limit\" columns: {a.limit:.2f}. Training photos: {counts['train']} public"
         f" + {counts['own']} own (weight {a.own_weight}) + {counts['extra']} extra. Numbers only: no photo and no path in this file.", ""]
    L += [f"Public sources present on this machine: {', '.join(counts['sources']) or 'none'} (the real model was trained on realwaste and trashnet).", ""]
    if not counts["held"]:
        L += ["Note: no held-out list was found, so the public photos were split here with seed and ratio of train.py.", ""]
    for tname, items in tests.items():
        L += [f"## Test: {tname} ({len(items)} photos)", "",
              "| candidate | best guess | with limit | not sure | sure answers right | wrong bin (of all) | ms per photo here |",
              "|---|---|---|---|---|---|---|"]
        for algo in ALGOS:
            if algo in results:
                r = results[algo][tname]
                L.append(f"| {algo} | {f(r['plain'])} | {f(r['limit'])} | {f(r['not_sure'])} | {f(r['sure_acc'])} | {f(r['wrong_sure'])} | {infos[algo].get('ms', 0):.1f} |")
        L += ["", "Recall per class (the best guess without limit is not used here: this is the decision with the limit):", "",
              "| candidate | " + " | ".join(classes) + " |", "|---|" + "---|" * len(classes)]
        for algo in ALGOS:
            if algo in results:
                pc = results[algo][tname]["per_class"]
                L.append(f"| {algo} | " + " | ".join(f(pc[c]["recall"]) for c in classes) + " |")
        L.append("")
    L += ["## Not run", ""] + ([f"- {k}: {v}" for k, v in skipped.items()] or ["- nothing"]) + [""]
    L += ["## What it would take on the dog", ""] + [f"- {k}: {NOTES[k]}" for k in ALGOS if k in results] + [""]
    if any("fit_s" in i for i in infos.values()):
        L += ["Training time of the SVMs (seconds, this machine): " + ", ".join(f"{k} {i['fit_s']:.0f}" for k, i in infos.items() if "fit_s" in i) + ".", ""]
    L += ["## How to read it", "",
          "- \"with limit\" is the share of right answers when a \"not sure\" answer counts as a miss (except for an object that belongs to no bin); \"best guess\" ignores the limit.",
          "- A candidate is better only if it is better on the photos of the dog camera, not only on the public photos: the public photos come from other cameras.",
          "- \"Wrong bin\" counts the sure answers that are wrong: this is what a visitor sees as a mistake. \"Not sure\" is a safe answer that costs a second try.",
          "- The onnx model was trained on public photos of both datasets; if only one dataset is on the machine the SVMs get fewer photos than it did (a handicap for them).",
          "- The decision (which model goes on the dog) is written in the README only after the run on the dog photos.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--model", default=str(ROOT / "models" / "recycling.onnx"))
    ap.add_argument("--val-csv", default=str(ROOT / "models" / "validation.csv"), help="held-out public photos of the real model ('' = split here)")
    ap.add_argument("--val-ratio", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--own-dir", default=str(ROOT / "data" / "train"), help="own photos of the dog camera, <class>/ (split_dataset.py)")
    ap.add_argument("--own-weight", type=float, default=5.0)
    ap.add_argument("--extra-dir", action="append")
    ap.add_argument("--test-folder", help="photos the model never saw, one folder per class (like scripts/evaluate.py)")
    ap.add_argument("--algos", default=",".join(ALGOS))
    ap.add_argument("--limit", type=float, default=float(os.environ.get("CONF_THRESHOLD") or 0.80))
    ap.add_argument("--max-per-class", type=int, default=0, help="at most this many photos per class (0 = all), for a quick try")
    ap.add_argument("--out", default=str(ROOT / "docs" / "reports" / "algo_comparison.md"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    import json
    cj = Path(a.model).parent / "classes.json"
    if not cj.is_file():
        print(f"STOP: {cj} not found (train a model first: scripts/train.py)")
        return 2
    classes = list(json.loads(cj.read_text(encoding="utf-8"))["classes"])
    wanted = [x.strip() for x in a.algos.split(",") if x.strip()]
    bad = [x for x in wanted if x not in ALGOS]
    if bad:
        print(f"STOP: unknown candidate {bad}; choose among {', '.join(ALGOS)}")
        return 2
    manifest = Path(a.data_dir).expanduser() / "external" / "manifest.csv"
    if not manifest.is_file():
        print(f"STOP: {manifest} not found (python3 scripts/fetch_datasets.py)")
        return 2
    train, own, extra, tests, missing, held = build_data(a, classes)
    srcs = sorted({Path(p).parts[Path(p).parts.index("external") + 1] for p, _ in train if "external" in Path(p).parts})
    counts = {"train": len(train), "own": len(own), "extra": len(extra), "held": held, "sources": srcs}
    print(f"training photos: public {len(train)}, own {len(own)}, extra {len(extra)}; missing from the manifest: {missing}")
    for t, items in tests.items():
        print(f"test '{t}': {len(items)} photos")
    if a.dry_run:
        print("dry run: nothing read, nothing written")
        return 0
    results, infos, skipped = {}, {}, {}
    for name in wanted:
        print(f"--- {name} ...", flush=True)
        try:
            res, info = run_algo(name, a, classes, train, own, extra, tests)
        except ImportError as e:
            res, info = None, f"{e.name} is not installed"
        if res is None:
            skipped[name] = info
            print(f"    skipped: {info}")
            continue
        results[name], infos[name] = res, info
        for t, r in res.items():
            print(f"    {t}: best guess {f(r['plain'])}, with limit {f(r['limit'])}, not sure {f(r['not_sure'])}, wrong bin {f(r['wrong_sure'])}")
    if not results:
        print("STOP: no candidate could run")
        return 2
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(render(results, infos, skipped, tests, classes, a, counts), encoding="utf-8")
    print(f"written: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
