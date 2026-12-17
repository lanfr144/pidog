#!/usr/bin/env python3
"""File the photos of the dog camera that you named by object into data/raw/<class>/ (TG-54, TG-56). Copies, never moves or deletes.

Photos named  <object>_<n>.jpg  (e.g. soda-can_3.jpg) in a folder are copied to  data/raw/<class>/<class>_<object>_<nnn>.jpg,
the name that scripts/split_dataset.py expects (it keeps all photos of one object on the same side of the split).
You say which class each object belongs to; an object you do not name is left alone and listed (decide it later or leave it out).

    python3 scripts/sort_photos.py                                        # dry run: lists the objects found, nothing is copied
    python3 scripts/sort_photos.py soda-can=metal newspaper=paper         # dry run with a plan
    python3 scripts/sort_photos.py soda-can=metal newspaper=paper --go    # really copy
    python3 scripts/sort_photos.py --folder test_photos/dog_cam --raw data/raw ...

Files that do not look like <object>_<n>.jpg (dog_cam_2026..., camera_test_dog.jpg) are ignored. Classes = the ids of labels.json.
Photos of the same object already in data/raw keep their numbers: numbering continues, nothing is overwritten. Objects only, never people:
check afterwards with /usr/bin/python3 scripts/check_no_people.py data/raw. Exit 0 = ok, 2 = something to fix (unknown class, bad pair).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^(?P<obj>[a-z0-9][a-z0-9-]{0,40})_(?P<n>\d+)\.(?:jpg|jpeg|png)$", re.IGNORECASE)


def find_objects(folder):
    """{object: [files sorted by their number]} for the files named <object>_<n>.jpg."""
    found = {}
    for f in Path(folder).iterdir():
        m = NAME.match(f.name)
        if f.is_file() and m and not f.name.startswith(("dog_cam_", "camera_test")):
            found.setdefault(m.group("obj").lower(), []).append((int(m.group("n")), f))
    return {o: [f for _, f in sorted(v)] for o, v in sorted(found.items())}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pairs", nargs="*", help="object=class")
    ap.add_argument("--folder", default=str(ROOT / "test_photos" / "dog_cam"))
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--labels", default=str(ROOT / "labels.json"))
    ap.add_argument("--go", action="store_true", help="really copy (without it: dry run)")
    a = ap.parse_args(argv)
    folder = Path(a.folder)
    if not folder.is_dir():
        print(f"STOP: {folder} not found (./todo_wsl.sh fetch brings the photos of the dog).")
        return 2
    labels = [l["id"] for l in json.loads(Path(a.labels).read_text(encoding="utf-8"))["labels"]]
    plan, bad = {}, []
    for p in a.pairs:
        obj, _, cls = p.partition("=")
        if not obj or not cls:
            bad.append(f"'{p}': write object=class")
        elif cls not in labels:
            bad.append(f"'{p}': unknown class '{cls}' (classes: {' '.join(labels)})")
        else:
            plan[obj.lower()] = cls
    objects = find_objects(folder)
    bad += [f"'{o}': no photo named {o}_<n>.jpg in {folder}" for o in plan if o not in objects]
    if bad:
        print("STOP:\n  " + "\n  ".join(bad))
        return 2
    for obj, files in objects.items():
        cls = plan.get(obj)
        if not cls:
            print(f"  {obj:<26} {len(files):>2} photo(s)  -> (no class given: left alone)")
            continue
        dest = Path(a.raw) / cls
        have = len(list(dest.glob(f"{cls}_{obj}_*.jpg"))) if dest.is_dir() else 0
        print(f"  {obj:<26} {len(files):>2} photo(s)  -> {dest}/{cls}_{obj}_{have + 1:03d}.jpg ...")
        if a.go:
            dest.mkdir(parents=True, exist_ok=True)
            for i, f in enumerate(files, 1):
                shutil.copy2(f, dest / f"{cls}_{obj}_{have + i:03d}.jpg")
    if not a.go:
        print("dry run: nothing copied (add --go)." if plan else "dry run: give object=class pairs to see a plan.")
    else:
        print("copied. Next: /usr/bin/python3 scripts/check_no_people.py data/raw ; python3 scripts/split_dataset.py --dry-run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
