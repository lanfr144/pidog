"""CRAB sorting-company data (valor_10): 21 packaging classes, polygon labels (YOLO segmentation), real photos and synthetic renderings.

These photos are NOT in Git (licence, see docs/datasets.md): they stay in `data/crab/` (ignored) and the crops made from them in
`$DATA_DIR/crab_crops/` (outside the repository). This module is pure Python (no PIL, no numpy) so that the mapping and the label
parsing are tested without the photos.

A label line is `class x1 y1 x2 y2 ...` (polygon, coordinates 0..1) or `class cx cy w h` (box); both give a bounding box.
"""
from __future__ import annotations

import hashlib
import re

# order of config.yaml (names: 0 .. 20)
NAMES = ["cap_iron", "can_iron", "bottle_pet_transparent_food", "can_aluminium", "bottle_pet_green_food", "tray_plastic_transparent",
         "cup_plastic_drink_nonpackaging", "beverage_carton_composite", "bottle_pet_sleeve_food", "tube_hdpe_toothpaste_colgate",
         "cap_plastic", "film_aluminium", "bottle_hdpe_nonfood", "wrapper_composite", "bottle_hdpe_milk", "pot_plastic_yoghurt_packaging",
         "bag_plastic_packaging", "bottle_pet_nonfood", "bottle_pet_opaque_food", "spraycan", "tray_metal"]

# CRAB class -> class of this project. A class that is not listed here is NOT used (None):
#  - beverage_carton_composite (1745 instances): a drink carton is neither `paper` nor `cardboard` for the blue bin and the project has no
#    carton class; teaching it as another class would teach a wrong bin. Decide with the sorting guide of the teacher, then change this table.
#  - bag_plastic_packaging (7) and wrapper_composite (2): films and bags, rights to the yellow bin not settled (docs/datasets.md), very few.
DEFAULT_MAP = {
    "cap_iron": "metal", "can_iron": "metal", "can_aluminium": "metal", "film_aluminium": "metal", "spraycan": "metal", "tray_metal": "metal",
    "bottle_pet_transparent_food": "plastic", "bottle_pet_green_food": "plastic", "bottle_pet_sleeve_food": "plastic",
    "bottle_pet_nonfood": "plastic", "bottle_pet_opaque_food": "plastic", "bottle_hdpe_nonfood": "plastic", "bottle_hdpe_milk": "plastic",
    "tray_plastic_transparent": "plastic", "cup_plastic_drink_nonpackaging": "plastic", "pot_plastic_yoghurt_packaging": "plastic",
    "tube_hdpe_toothpaste_colgate": "plastic", "cap_plastic": "plastic",
}


def parse_names(yaml_text):
    """Names of config.yaml (`names:` block `  0: cap_iron`). Falls back to NAMES when the block is absent."""
    found = {int(m.group(1)): m.group(2) for m in re.finditer(r"^\s+(\d+):\s*(\S+)\s*$", yaml_text, re.M)}
    return [found[i] for i in sorted(found)] if found else list(NAMES)


def parse_label_line(line):
    """(class index, (x0, y0, x1, y1) normalised) for a polygon or box line; None for an empty or broken line."""
    parts = line.split()
    if len(parts) < 5:
        return None
    try:
        cls, v = int(parts[0]), [float(x) for x in parts[1:]]
    except ValueError:
        return None
    if len(v) == 4:
        cx, cy, w, h = v
        box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    elif len(v) >= 6 and len(v) % 2 == 0:
        xs, ys = v[0::2], v[1::2]
        box = (min(xs), min(ys), max(xs), max(ys))
    else:
        return None
    x0, y0, x1, y1 = (min(1.0, max(0.0, t)) for t in box)
    return (cls, (x0, y0, x1, y1)) if x1 > x0 and y1 > y0 else None


def pixel_box(box, width, height, margin=0.10):
    """Box in pixels with a margin around it (a fraction of the box), cut to the picture: (left, top, right, bottom)."""
    x0, y0, x1, y1 = box
    mx, my = (x1 - x0) * margin, (y1 - y0) * margin
    return (max(0, int(round((x0 - mx) * width))), max(0, int(round((y0 - my) * height))),
            min(width, int(round((x1 + mx) * width))), min(height, int(round((y1 + my) * height))))


def square_box(box_px, width, height, grow=1.10, min_side=32):
    """Square window around a pixel box (the classifier resizes to a square: a long bottle would lose its ends in a centre crop).
    Side = longest side of the box x `grow`, at least `min_side`, at most the short side of the picture; centred on the box and moved
    inside the picture when it would stick out. Returns (left, top, right, bottom)."""
    left, top, right, bottom = box_px
    side = int(round(max(right - left, bottom - top) * grow))
    side = max(min_side, min(side, width, height))
    cx, cy = (left + right) / 2, (top + bottom) / 2
    x0 = int(round(min(max(cx - side / 2, 0), width - side)))
    y0 = int(round(min(max(cy - side / 2, 0), height - side)))
    return (x0, y0, x0 + side, y0 + side)


def kind_of(image_name, size):
    """`synthetic` for the 640 x 640 renderings of train_part5/6 (train_<n>.png), `real` for the photographs."""
    return "synthetic" if tuple(size) == (640, 640) and image_name.lower().endswith(".png") else "real"


def sample_key(seed, name):
    return hashlib.sha256(f"{seed}/{name}".encode()).hexdigest()


def pick(candidates, limit, seed):
    """Deterministic choice of at most `limit` candidates per project class. candidate = (key, class). limit 0 = keep all."""
    by_class = {}
    for key, cls in candidates:
        by_class.setdefault(cls, []).append(key)
    chosen = set()
    for cls, keys in by_class.items():
        order = sorted(keys, key=lambda k: sample_key(seed, k))
        chosen.update(order[:limit] if limit else order)
    return chosen


def pick_real_first(candidates, limit, seed):
    """Like `pick`, but the real photographs come first: the cap is filled with real crops and only the rest with synthetic ones.
    candidate = (key, class, kind). Returns the set of chosen keys."""
    by_class = {}
    for key, cls, kind in candidates:
        by_class.setdefault(cls, []).append((kind != "real", sample_key(seed, key), key))
    chosen = set()
    for cls, rows in by_class.items():
        rows.sort()
        chosen.update(k for _, _, k in (rows[:limit] if limit else rows))
    return chosen
