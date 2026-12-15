"""List the training photos (no torch, no image reading). Used by scripts/train.py and its tests.

Sources, as spec section 12 says:
  - public photos: `$DATA_DIR/external/manifest.csv` (fetch_datasets.py): a photo whose label is an active class trains that class;
    a photo with an empty label (a kind of waste that has no bin) trains `inconnu`;
  - own photos of the dog camera: `data/train/<class>/` (split_dataset.py). The test photos `test_photos/` are NEVER listed here.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

IMG = {".jpg", ".jpeg", ".png"}
UNSURE = "inconnu"


def collect_public(data_dir, classes, unsure=UNSURE):
    """Returns (items, missing): items = [(path relative to data_dir, class)], missing = files named in the manifest but absent."""
    root = Path(data_dir).expanduser()
    manifest = root / "external" / "manifest.csv"
    items, missing = [], 0
    with manifest.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            label = row["label"] or unsure
            if label not in classes:
                continue
            rel = Path("external") / row["file"]
            if (root / rel).is_file():
                items.append((rel.as_posix(), label))
            else:
                missing += 1
    return items, missing


def collect_own(own_dir, classes):
    """Photos of the dog camera under own_dir/<class>/ -> [(absolute path, class)]."""
    items = []
    base = Path(own_dir)
    for c in classes:
        d = base / c
        if d.is_dir():
            items += [(p.resolve().as_posix(), c) for p in sorted(d.rglob("*")) if p.suffix.lower() in IMG]
    return items


def _key(seed, name):
    return hashlib.sha256(f"{seed}/{name}".encode()).hexdigest()


def split_validation(items, ratio, seed):
    """Deterministic split inside each class: about `ratio` of the photos go to the provisional validation set."""
    by_class: dict[str, list] = {}
    for name, c in items:
        by_class.setdefault(c, []).append(name)
    train, val = [], []
    for c, names in sorted(by_class.items()):
        order = sorted(names, key=lambda n: _key(seed, n))
        n_val = round(len(order) * ratio) if len(order) >= 5 else 0
        val += [(n, c) for n in order[:n_val]]
        train += [(n, c) for n in order[n_val:]]
    return train, val


def cap_per_class(items, limit, seed):
    """Keeps at most `limit` photos per class (smoke tests); None = keep all."""
    if not limit:
        return list(items)
    kept, seen = [], {}
    for name, c in sorted(items, key=lambda it: _key(seed, it[0])):
        if seen.get(c, 0) < limit:
            kept.append((name, c))
            seen[c] = seen.get(c, 0) + 1
    return kept


def count(items):
    out: dict[str, int] = {}
    for _, c in items:
        out[c] = out.get(c, 0) + 1
    return out
