#!/usr/bin/env python3
"""Export the photos corrected by a human, to retrain the model (spec 5.8, AC-10, TG-157 sprint 4).

    python3 scripts/export_dataset.py                       # logs/ -> dataset_export/
    python3 scripts/export_dataset.py --log-dir logs --out dataset_export

Reads `logs/log.jsonl` AND the logs moved by the page button to `logs/archive/*/`, keeps only the entries with a `human_label`,
and writes `dataset_export/<label>/<id>.jpg` plus `dataset_export/manifest.csv` (id, label, predicted, decision, source). `rien` (not a waste)
entries go to `dataset_export/rien/`: they are not a class of the model, use them as examples of "not sure" if you wish. The result is the
same when the script runs twice (sorted by id, nothing stamped with the time). The folder is not committed to Git (photos).
Exit 0 = done (also with no corrected entry), 2 = no log folder.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def logs_in(log_dir):
    """(log file, folder of its photos) of the current log and of every archive."""
    log_dir = Path(log_dir)
    found = [(log_dir / "log.jsonl", log_dir / "photos")]
    for sub in sorted((log_dir / "archive").glob("*")) if (log_dir / "archive").is_dir() else []:
        found.append((sub / "log.jsonl", sub / "photos"))
    return [(f, p) for f, p in found if f.is_file()]


def export(log_dir, out):
    out = Path(out)
    rows, missing = {}, 0
    for log_file, photos in logs_in(log_dir):
        for line in log_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            e = json.loads(line)
            if not e.get("human_label"):
                continue
            src = photos / Path(e["image"]).name
            if not src.is_file():
                missing += 1
                continue
            rows[e["id"]] = (e, src)
    manifest = []
    for eid in sorted(rows):
        e, src = rows[eid]
        target = out / e["human_label"]
        target.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, target / f"{eid}.jpg")
        manifest.append([eid, e["human_label"], e.get("predicted") or "", e.get("decision") or "", f"{e['human_label']}/{eid}.jpg"])
    out.mkdir(parents=True, exist_ok=True)
    with (out / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["id", "label", "predicted", "decision", "file"])
        w.writerows(manifest)
    return len(manifest), missing


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--log-dir", default=str(ROOT / "logs"))
    ap.add_argument("--out", default=str(ROOT / "dataset_export"))
    a = ap.parse_args(argv)
    if not Path(a.log_dir).is_dir():
        print(f"STOP: {a.log_dir} not found", file=sys.stderr)
        return 2
    n, missing = export(a.log_dir, a.out)
    print(f"{n} corrected photo(s) -> {a.out}" + (f" ({missing} entry without its photo skipped)" if missing else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
