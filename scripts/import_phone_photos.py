#!/usr/bin/env python3
"""Bring the photos taken with a phone into data/raw/ (spec 12, TG-54, TG-56). Copies, never moves, never overwrites.

Put the photos in folders named by class and by object (the file names do not matter):

    phone_photos/glass/jar-pickles/IMG_0012.jpg, IMG_0013.jpg ...
    phone_photos/metal/can-cola/IMG_0101.jpg ...

    python3 scripts/import_phone_photos.py phone_photos            # dry run: what would be copied, nothing is written
    python3 scripts/import_phone_photos.py phone_photos --go       # really copy to data/raw/<class>/<class>_ph-<object>_<nnn>.jpg

Each picture is turned upright (EXIF orientation), stripped of its metadata (location, camera, date) and reduced to at most 800 pixels on
the long side (the dog camera gives 640x480). The folder names are the class and the object: the class must be in labels.json, the object
is lower case letters, digits and hyphens (spaces and capitals are corrected, anything else is refused). The numbering continues when the
object already has photos. Objects only, never people: run `/usr/bin/python3 scripts/check_no_people.py data/raw` afterwards.
Exit 0 = ok, 2 = something to fix (nothing is copied then). HEIC pictures are not read: share them as JPEG.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
EXT = {".jpg", ".jpeg", ".png"}
MAX_SIDE = 800
OBJ = re.compile(r"^[a-z0-9][a-z0-9-]{0,36}$")


def classes_of(labels_json: Path) -> set:
    data = json.loads(labels_json.read_text(encoding="utf-8"))
    items = data.get("labels", data) if isinstance(data, dict) else data
    return {(x["id"] if isinstance(x, dict) else x) for x in items} if not isinstance(items, dict) else set(items)


def clean_object(name: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.strip().lower())).strip("-")


def plan(src: Path, raw: Path, classes: set):
    """Returns (jobs, problems, ignored). A job is (source file, destination file)."""
    jobs, problems, ignored = [], [], []
    for cls_dir in sorted(p for p in src.iterdir() if p.is_dir()):
        if cls_dir.name not in classes:
            problems.append(f"folder '{cls_dir.name}' is not a class of labels.json ({', '.join(sorted(classes))})")
            continue
        for obj_dir in sorted(p for p in cls_dir.iterdir() if p.is_dir()):
            obj = clean_object(obj_dir.name)
            if not OBJ.match(obj):
                problems.append(f"object folder '{cls_dir.name}/{obj_dir.name}': use letters, digits and hyphens")
                continue
            pics = sorted(p for p in obj_dir.iterdir() if p.is_file())
            good = [p for p in pics if p.suffix.lower() in EXT]
            ignored += [str(p.relative_to(src)) for p in pics if p.suffix.lower() not in EXT]
            dest_dir = raw / cls_dir.name
            stem = f"{cls_dir.name}_ph-{obj}_"
            used = [int(m.group(1)) for f in dest_dir.glob(stem + "*.jpg") if (m := re.search(r"_(\d+)\.jpg$", f.name))] if dest_dir.is_dir() else []
            n = max(used, default=0)
            for p in good:
                n += 1
                jobs.append((p, dest_dir / f"{stem}{n:03d}.jpg"))
        loose = [p for p in cls_dir.iterdir() if p.is_file() and p.suffix.lower() in EXT]
        if loose:
            problems.append(f"{len(loose)} picture(s) directly in '{cls_dir.name}': put them in a folder named after the object")
    for p in src.iterdir():
        if p.is_file():
            ignored.append(p.name)
    return jobs, problems, ignored


def convert(src_file: Path, dest: Path) -> None:
    with Image.open(src_file) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        clean = Image.new("RGB", im.size)
        clean.paste(im)
        clean.save(dest, "JPEG", quality=92)          # a new image: no EXIF, no GPS, no date


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("folder", help="folder with <class>/<object>/ pictures")
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--labels", default=str(ROOT / "labels.json"))
    ap.add_argument("--go", action="store_true", help="really copy (without it: dry run)")
    a = ap.parse_args(argv)
    src = Path(a.folder)
    if not src.is_dir():
        print(f"STOP: folder {src} not found")
        return 2
    jobs, problems, ignored = plan(src, Path(a.raw), classes_of(Path(a.labels)))
    for msg in problems:
        print("STOP:", msg)
    if problems:
        print("Nothing was copied.")
        return 2
    per = {}
    for _, d in jobs:
        key = d.name.rsplit("_", 1)[0]
        per[key] = per.get(key, 0) + 1
    for key, n in sorted(per.items()):
        print(f"  {n:3} photo(s) -> {key}_NNN.jpg")
    if ignored:
        print(f"  ignored ({len(ignored)}): {', '.join(ignored[:5])}{' ...' if len(ignored) > 5 else ''}")
    if not a.go:
        print(f"dry run: {len(jobs)} photo(s) would be copied to {a.raw} (add --go)")
        return 0
    bad = 0
    for s, d in jobs:
        try:
            convert(s, d)
        except (OSError, ValueError) as exc:
            print(f"  cannot read {s.name}: {type(exc).__name__}")
            bad += 1
    print(f"copied {len(jobs) - bad} photo(s) to {a.raw}" + (f", {bad} unreadable" if bad else ""))
    print("Next: /usr/bin/python3 scripts/check_no_people.py data/raw   then   python3 scripts/split_dataset.py")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
