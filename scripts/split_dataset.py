#!/usr/bin/env python3
"""Split the photos into train / test (about 80 / 20) WITHOUT leakage and count per category.

Input : data/raw/<label>/<label>_<object>_<nnn>.jpg   (label = an ACTIVE label of .env LABELS, default paper_cardboard | glass | pmc, see labels.json)
Output: data/train/<label>/... and test_photos/<label>/... (copies; test_photos is the test set the model never saw,
        and the folder that CAMERA=folder walks), plus data/split.json (kept in Git).

The split is made per OBJECT, not per photo: all photos of the same physical object go to the same side,
otherwise the test set contains near-copies of the training photos and the score is too good.
The object is the part of the file name between the label and the last number. A file whose name does not
follow the pattern counts as its own object (a warning is printed).
Reproducible: same photos + same --seed = same split.

    python3 scripts/split_dataset.py [--raw data/raw] [--test-ratio 0.2] [--seed 42] [--dry-run]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG = {".jpg", ".jpeg", ".png"}
ACTIVE_ENV_DEFAULT = 35.0  # only used to read the label names; angles are not needed here


def object_key(path: Path, label: str) -> tuple[str, bool]:
    m = re.match(rf"^{re.escape(label)}_(?P<obj>.+)_(?P<n>\d+)$", path.stem)
    if m:
        return m.group("obj"), True
    return path.stem, False


def split_label(files: list[Path], label: str, test_ratio: float, seed: int):
    groups: dict[str, list[Path]] = {}
    bad = 0
    for f in files:
        key, ok = object_key(f, label)
        bad += not ok
        groups.setdefault(key, []).append(f)
    # deterministic order: hash of seed + label + object
    order = sorted(groups, key=lambda k: hashlib.sha256(f"{seed}/{label}/{k}".encode()).hexdigest())
    total, target = len(files), test_ratio * len(files)
    test_keys, count = [], 0
    for k in order:  # take objects for the test side until about test_ratio of the photos
        if count + len(groups[k]) / 2 > target and test_keys:
            break
        test_keys.append(k)
        count += len(groups[k])
    if len(test_keys) == len(groups):
        test_keys = test_keys[:-1]  # always keep at least one object for training (a lone object stays in train)
    train = [f for k in order if k not in test_keys for f in groups[k]]
    test = [f for k in test_keys for f in groups[k]]
    return train, test, len(groups), bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--train-out", default=str(ROOT / "data" / "train"))
    ap.add_argument("--test-out", default=str(ROOT / "test_photos"))
    ap.add_argument("--split-json", default=str(ROOT / "data" / "split.json"))
    ap.add_argument("--test-ratio", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry-run", action="store_true", help="count only, copy nothing")
    a = ap.parse_args(argv)

    raw = Path(a.raw)
    sys.path.insert(0, str(ROOT / "src"))
    from pidog_recycling import config
    labels = [x.id for x in config.build_labels(os.environ, ACTIVE_ENV_DEFAULT, ROOT)]
    report, problems = {}, 0
    for label in labels:
        folder = raw / label
        files = sorted(p for p in folder.glob("*") if p.suffix.lower() in IMG) if folder.is_dir() else []
        if not files:
            print(f"!! {label}: no photos in {folder}")
            problems += 1
            report[label] = {"train": 0, "test": 0, "objects": 0}
            continue
        train, test, n_obj, bad = split_label(files, label, a.test_ratio, a.seed)
        if bad:
            print(f"warning: {label}: {bad} file(s) do not follow <label>_<object>_<nnn>.jpg (counted as separate objects)")
        if n_obj < 5:
            print(f"warning: {label}: only {n_obj} different object(s); photograph more objects, not only more angles")
        report[label] = {"train": len(train), "test": len(test), "objects": n_obj,
                         "test_objects": sorted({object_key(f, label)[0] for f in test})}
        if not a.dry_run:
            for dest_root, items in ((Path(a.train_out), train), (Path(a.test_out), test)):
                dest = dest_root / label
                if dest.exists():
                    shutil.rmtree(dest)
                dest.mkdir(parents=True)
                for f in items:
                    shutil.copy2(f, dest / f.name)
    width = max(len(x) for x in labels)
    print(f"\n{'label':<{width}}  train  test  objects")
    for label, r in report.items():
        print(f"{label:<{width}}  {r['train']:5}  {r['test']:4}  {r['objects']:7}")
    if not a.dry_run:
        Path(a.split_json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.split_json).write_text(json.dumps({"seed": a.seed, "test_ratio": a.test_ratio, "labels": report},
                                                   ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
