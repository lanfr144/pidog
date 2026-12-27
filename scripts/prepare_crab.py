#!/usr/bin/env python3
"""Cut the CRAB sorting-company photos into one crop per object, filed by class of this project. Not in Git: licence.

    python3 scripts/prepare_crab.py --dry-run                  # counts per class and per source class, writes nothing
    python3 scripts/prepare_crab.py                            # crops -> $DATA_DIR/crab_crops/{train,val}/<class>/crab-<kind>-<image>-<n>.jpg
    python3 scripts/prepare_crab.py --no-synthetic             # only the real photographs (train_part1 to 4), without the 640x640 renderings
    python3 scripts/prepare_crab.py --max-per-class 3000 --val-max-per-class 800

Input: the files the company gave, in `data/crab/` (ignored by Git): config*.yaml (class names), labels.zip (polygon labels of the
training images), train_part*.zip (images/), val*.zip (images/ and labels/). Each object (polygon -> bounding box) becomes a square
crop (the box + 10 %, resized to at most 256 px) of the class given by the table `crab.DEFAULT_MAP`. A CRAB class that is not in the table
(drink cartons, bags, wrappers) is not used. Crops smaller than --min-side pixels are dropped (the dog would never see an object so
small). At most --max-per-class crops per class are kept, so that the 5,826 public training photos are not swamped: the real
photographs come first, the synthetic renderings only fill what is left (fixed seed). `manifest.csv` in the output folder lists every crop (split, class, source class, kind real/synthetic, image).

Train with them:  python3 scripts/train.py --extra-dir $DATA_DIR/crab_crops/train --out models/all
Test on the val crops:  python3 scripts/evaluate.py --folder $DATA_DIR/crab_crops/val --model models/all/recycling.onnx --classes models/all/classes.json
Exit 0 = done, 2 = something to fix first.
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from pidog_recycling import crab  # noqa: E402

IMG = (".jpg", ".jpeg", ".png")


def safe(stem):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-")


def find_inputs(src):
    src = Path(src)
    return {"config": sorted(src.glob("config*.yaml")), "labels": sorted(src.glob("labels*.zip")),
            "val": sorted(src.glob("val*.zip")), "train": sorted(src.glob("train_part*.zip"))}


def read_labels(zf, prefix):
    """{stem: [lines]} for the .txt files of a zip, under `prefix` ('' = root, 'labels/')."""
    out = {}
    for n in zf.namelist():
        if n.endswith(".txt") and n.startswith(prefix) and "/" not in n[len(prefix):]:
            out[Path(n).stem] = zf.read(n).decode("utf-8", "replace").splitlines()
    return out


def image_size(zf, member):
    from PIL import Image
    with zf.open(member) as fh:
        return Image.open(fh).size


def candidates(zip_path, split, labels, names, mapping, args):
    """Every usable object of one zip: dicts with the source and the project class. Reads only the header of each image."""
    out, skipped = [], {"unmapped": 0, "tiny": 0, "no_label": 0, "broken": 0}
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.namelist():
            if not member.startswith("images/") or not member.lower().endswith(IMG):
                continue
            stem = Path(member).stem
            lines = labels.get(stem)
            if not lines:
                skipped["no_label"] += 1
                continue
            try:
                w, h = image_size(zf, member)
            except Exception:  # noqa: BLE001 - a damaged image is counted, the run goes on
                skipped["broken"] += 1
                continue
            kind = crab.kind_of(member, (w, h))
            if args.no_synthetic and kind == "synthetic":
                continue
            for i, line in enumerate(lines):
                parsed = crab.parse_label_line(line)
                if not parsed or parsed[0] >= len(names):
                    skipped["broken"] += 1
                    continue
                src_cls = names[parsed[0]]
                cls = mapping.get(src_cls)
                if cls is None:
                    skipped["unmapped"] += 1
                    continue
                box = crab.pixel_box(parsed[1], w, h, 0.0)
                if min(box[2] - box[0], box[3] - box[1]) < args.min_side:
                    skipped["tiny"] += 1
                    continue
                out.append({"split": split, "zip": Path(zip_path).name, "member": member, "stem": stem, "idx": i, "src": src_cls,
                            "cls": cls, "kind": kind, "box": parsed[1], "key": f"{split}/{Path(zip_path).name}/{member}#{i}"})
    return out, skipped


def write_crops(chosen, src, out_dir):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    by_zip = {}
    for c in chosen:
        by_zip.setdefault((c["zip"], c["member"]), []).append(c)
    rows, n = [], 0
    zips = {}
    try:
        for (zname, member), items in sorted(by_zip.items()):
            zf = zips.get(zname) or zips.setdefault(zname, zipfile.ZipFile(Path(src) / zname))
            img = Image.open(io.BytesIO(zf.read(member))).convert("RGB")
            w, h = img.size
            for c in items:
                box = crab.square_box(crab.pixel_box(c["box"], w, h, 0.0), w, h)
                crop = img.crop(box)
                crop.thumbnail((256, 256))
                d = Path(out_dir) / c["split"] / c["cls"]
                d.mkdir(parents=True, exist_ok=True)
                name = f"crab-{c['kind']}-{safe(c['stem'])}-{c['idx']:02d}.jpg"
                crop.save(d / name, quality=92)
                rows.append([c["split"], c["cls"], c["src"], c["kind"], c["zip"], c["member"], f"{c['split']}/{c['cls']}/{name}"])
                n += 1
            if n and n % 500 < len(items):
                print(f"  {n} crops written")
    finally:
        for z in zips.values():
            z.close()
    return rows


def table(title, chosen, pool):
    print(f"\n{title}")
    print(f"  {'':<10} {'chosen':>6}   {'real':>5} {'synthetic':>9}   | available: real, synthetic")
    for k in sorted({c["cls"] for c in pool}):
        part = [c for c in chosen if c["cls"] == k]
        real = sum(c["kind"] == "real" for c in part)
        avail = [c for c in pool if c["cls"] == k]
        a_real = sum(c["kind"] == "real" for c in avail)
        print(f"  {k:<10} {len(part):>6}   {real:>5} {len(part) - real:>9}   | {a_real:>6} {len(avail) - a_real:>9}")
    print(f"  {'total':<10} {len(chosen):>6}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=str(ROOT / "data" / "crab"), help="folder with the zips of the company (ignored by Git)")
    ap.add_argument("--out", help="default: $DATA_DIR/crab_crops")
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--max-per-class", type=int, default=1500, help="training crops per class (0 = all)")
    ap.add_argument("--val-max-per-class", type=int, default=400, help="validation crops per class (0 = all)")
    ap.add_argument("--min-side", type=int, default=40, help="smallest side of an object in source pixels")
    ap.add_argument("--no-synthetic", action="store_true", help="drop the 640x640 renderings")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    src = Path(a.src).expanduser()
    inputs = find_inputs(src)
    missing = [k for k in ("config", "labels", "val", "train") if not inputs[k]]
    if missing:
        print(f"STOP: nothing found for {', '.join(missing)} in {src}.\nPut the files of the company there (config*.yaml, labels.zip, "
              "train_part*.zip, val*.zip); the folder is ignored by Git.", file=sys.stderr)
        return 2
    out = Path(a.out or Path(a.data_dir).expanduser() / "crab_crops").expanduser().resolve()
    try:
        rel = out.relative_to(ROOT)
        if rel.parts[0] != "data":
            print(f"STOP: {out} is inside the Git folder and not under data/ (ignored). The crops come from licensed photos.", file=sys.stderr)
            return 2
    except ValueError:
        pass
    names = crab.parse_names(inputs["config"][0].read_text(encoding="utf-8"))
    mapping = dict(crab.DEFAULT_MAP)
    train_labels = {}
    for z in inputs["labels"]:
        with zipfile.ZipFile(z) as zf:
            train_labels.update(read_labels(zf, ""))
    cands, skipped = [], {}
    for z in inputs["train"]:
        with zipfile.ZipFile(z) as zf:
            extra = read_labels(zf, "labels/")
        got, sk = candidates(z, "train", {**extra, **train_labels}, names, mapping, a)
        cands += got
        for k, v in sk.items():
            skipped[k] = skipped.get(k, 0) + v
    for z in inputs["val"]:
        with zipfile.ZipFile(z) as zf:
            vl = read_labels(zf, "labels/")
        got, sk = candidates(z, "val", vl, names, mapping, a)
        cands += got
        for k, v in sk.items():
            skipped[k] = skipped.get(k, 0) + v
    chosen = []
    for split, limit in (("train", a.max_per_class), ("val", a.val_max_per_class)):
        part = [c for c in cands if c["split"] == split]
        keep = crab.pick_real_first([(c["key"], c["cls"], c["kind"]) for c in part], limit, a.seed)
        chosen += [c for c in part if c["key"] in keep]
    print(f"{len(names)} CRAB classes; objects usable: {len(cands)}; not used: {skipped}")
    for split in ("train", "val"):
        table(f"{split}: crops chosen (at most {a.max_per_class if split == 'train' else a.val_max_per_class} per class)",
              [c for c in chosen if c["split"] == split], [c for c in cands if c["split"] == split])
    print("\nNot used because they have no class here:", ", ".join(sorted(n for n in names if n not in mapping)))
    if a.dry_run:
        print("\ndry run: nothing written.")
        return 0
    out.mkdir(parents=True, exist_ok=True)
    rows = write_crops(chosen, src, out)
    with (out / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["split", "class", "source_class", "kind", "zip", "image", "file"])
        w.writerows(rows)
    (out / "NOTICE.txt").write_text("Crops of photos of the sorting company (CRAB). Licence: not for redistribution, NOT in Git.\n"
                                    "Made by scripts/prepare_crab.py.\n", encoding="utf-8")
    print(f"\n{len(rows)} crops in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
