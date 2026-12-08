#!/usr/bin/env python3
"""Download the public waste datasets RealWaste (4752 photos) and TrashNet (2527 photos) into the data tree.

The root of the tree is the variable DATA_DIR of .env (or --data-dir). Result:

    $DATA_DIR/external/realwaste/<class>/rw-<original name>.jpg      (CC BY 4.0, 524 x 524)
    $DATA_DIR/external/trashnet/<class>/tn-<original name>.jpg       (MIT, 512 x 384)
    $DATA_DIR/external/manifest.csv                                   one line per photo: source, source class, file, label of the
                                                                      ACTIVE label set (empty = no bin: used to test "not sure")
    $DATA_DIR/external/labelled/<label>/<file>                        links to the photos of each active label (for training)
    $DATA_DIR/external/<source>/LICENCE.txt                           licence and how to cite

The label of a photo depends on the active labels (.env LABELS, see labels.json "sources"), so after a change of LABELS run
`python3 scripts/fetch_datasets.py --remap`: no download, only manifest.csv and labelled/ are rebuilt.
Photos taken with the dog camera stay in a separate place and are the test set (prefix own-); tn- and rw- photos only train.

    python3 scripts/fetch_datasets.py                  # download what is missing, then build manifest and labelled/
    python3 scripts/fetch_datasets.py --only trashnet  # one source
    python3 scripts/fetch_datasets.py --dry-run        # show what would be done, nothing is written
    python3 scripts/fetch_datasets.py --remap          # no download

Safe to run again: a source whose photos are all there is not downloaded again; a cut download is resumed.
Exit 0 = done, 1 = a problem (network, wrong zip, missing photos), 2 = DATA_DIR not set.
"""
from __future__ import annotations

import argparse
import csv
import http.client
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

IMG = {".jpg", ".jpeg", ".png"}
MIN_FREE_BYTES = 2 * 1024 ** 3

SOURCES = {
    "realwaste": {
        "prefix": "rw",
        "urls": ["https://archive.ics.uci.edu/static/public/908/realwaste.zip"],
        "expected": {"cardboard": 461, "food_organics": 411, "glass": 420, "metal": 790, "miscellaneous_trash": 495,
                     "paper": 500, "plastic": 921, "textile_trash": 318, "vegetation": 436},
        "licence": ("RealWaste - CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)\n"
                    "Single, S., Iranmanesh, S., & Raad, R. (2023). RealWaste [Dataset]. UCI Machine Learning Repository.\n"
                    "https://doi.org/10.24432/C5SS4G  (https://archive.ics.uci.edu/dataset/908/realwaste)\n"
                    "Credit is required when the photos or a model trained on them are shown.\n"),
    },
    "trashnet": {
        "prefix": "tn",
        "urls": ["https://raw.githubusercontent.com/garythung/trashnet/master/data/dataset-resized.zip",
                 "https://github.com/garythung/trashnet/raw/master/data/dataset-resized.zip"],
        "expected": {"cardboard": 403, "glass": 501, "metal": 410, "paper": 594, "plastic": 482, "trash": 137},
        "licence": ("TrashNet - MIT licence (https://github.com/garythung/trashnet/blob/master/LICENSE)\n"
                    "Yang, M., & Thung, G. (2016). Classification of Trash for Recyclability Status. Stanford CS229 project.\n"
                    "https://github.com/garythung/trashnet\n"
                    "Keep this notice with the photos.\n"),
    },
}


def say(text: str) -> None:
    print(text, flush=True)


def norm_class(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def safe_stem(name: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "_", Path(name).stem.lower()).strip("_.") or "img"


def _fetch(url: str, part: Path) -> None:
    """One attempt: append to `part` (resume with Range when part exists). Raises on a cut connection."""
    have = part.stat().st_size if part.exists() else 0
    req = urllib.request.Request(url, headers={"User-Agent": "pidog-fetch/1.0"})
    if have:
        req.add_header("Range", f"bytes={have}-")
    with urllib.request.urlopen(req, timeout=60) as resp:
        status = getattr(resp, "status", 200)
        mode = "ab" if have and status == 206 else "wb"
        total = int(resp.headers.get("Content-Length") or 0) + (have if mode == "ab" else 0)
        done = have if mode == "ab" else 0
        shown = -1
        with part.open(mode) as out:
            while chunk := resp.read(1 << 20):
                out.write(chunk)
                done += len(chunk)
                step = done * 10 // total if total else done // (50 << 20)      # 10 % steps, or every 50 MB without a size
                if step != shown:
                    shown = step
                    say(f"   {done / 1e6:.0f}" + (f" / {total / 1e6:.0f}" if total else "") + " MB")


def _curl(url: str, part: Path) -> None:
    """Last resort: curl resumes by itself and retries on a cut connection."""
    subprocess.run(["curl", "-fL", "--retry", "8", "--retry-delay", "3", "-C", "-", "-o", str(part), url], check=True)


def download(urls: list[str], dest: Path, attempts: int = 5, pause: float = 3.0) -> None:
    """Download the first URL that gives a real zip file.

    A cut connection (IncompleteRead, timeout) is retried `attempts` times and resumed from the bytes already received; if the
    server never lets it finish and curl exists, curl tries. A downloaded file that is not a zip is dropped (error page, Git LFS).
    """
    part = dest.with_suffix(".part")
    last = "no address"
    for url in urls:
        methods = [_fetch] * attempts + ([_curl] if shutil.which("curl") else [])
        for n, method in enumerate(methods):
            try:
                method(url, part)
            except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError, subprocess.CalledProcessError) as exc:
                last = f"{url}: {type(exc).__name__} {exc}"
                if n < len(methods) - 1:
                    say(f"   connection cut ({type(exc).__name__}), new try {n + 2} of {len(methods)}, resuming from {part.stat().st_size / 1e6 if part.exists() else 0:.0f} MB")
                    time.sleep(pause)
                continue
            if zipfile.is_zipfile(part):
                part.replace(dest)
                return
            last = f"{url}: not a zip file (a Git LFS pointer or an error page?)"
            part.unlink(missing_ok=True)
            break
    raise RuntimeError(f"download failed: {last}")


def extract(zip_path: Path, source: str, out_dir: Path) -> dict[str, int]:
    """Copy the photos of the zip to out_dir/<class>/<prefix>-<name>. Only the file NAME of a member is used (no path tricks)."""
    prefix = SOURCES[source]["prefix"]
    counts: dict[str, int] = {}
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            parts = [p for p in info.filename.split("/") if p]
            if info.is_dir() or len(parts) < 2 or parts[0] == "__MACOSX" or parts[-1].startswith("."):
                continue
            if Path(parts[-1]).suffix.lower() not in IMG:
                continue
            cls = norm_class(parts[-2])
            if not cls:
                continue
            target_dir = out_dir / cls
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / f"{prefix}-{safe_stem(parts[-1])}{Path(parts[-1]).suffix.lower()}"
            with z.open(info) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            counts[cls] = counts.get(cls, 0) + 1
    return counts


def count_photos(folder: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    if folder.is_dir():
        for d in sorted(p for p in folder.iterdir() if p.is_dir()):
            n = sum(1 for f in d.iterdir() if f.suffix.lower() in IMG)
            if n:
                counts[d.name] = n
    return counts


def complete(source: str, counts: dict[str, int]) -> bool:
    exp = SOURCES[source]["expected"]
    return all(counts.get(c, 0) >= n for c, n in exp.items())


def assign(labels, source: str, cls: str, fold=None) -> str:
    """Label of a source class among the active labels. When several labels claim it (paper and paper_cardboard),
    the most specific one (fewest source classes) wins; a tie goes to the first in the list.
    `fold` (labels.json fold_into): a class nobody claims goes with its partner (no cardboard class: cardboard photos join paper)."""
    best = None
    for index, label in enumerate(labels):
        if cls in label.sources.get(source, []):
            size = sum(len(v) for v in label.sources.values())
            if best is None or (size, index) < best[0]:
                best = ((size, index), label.id)
    if best:
        return best[1]
    return assign(labels, source, fold[cls]) if fold and cls in fold else ""


def remove_tree(path: Path, tries: int = 5) -> None:
    """rmtree that tries again: on a Windows drive seen from WSL (/mnt/d) a folder can be 'not empty' for a moment after its files went."""
    for i in range(tries - 1):
        try:
            shutil.rmtree(path)
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.5 * (i + 1))
    if path.exists():
        shutil.rmtree(path)


def build_manifest(ext: Path, labels, licences: dict[str, str], fold=None, copy: bool = False) -> dict[str, int]:
    """Write manifest.csv and the links of labelled/ (real copies with copy=True: Windows Explorer shows a WSL link as 0 bytes).
    Returns the number of photos per label ('' = no bin)."""
    labelled = ext / "labelled"
    if labelled.exists():
        remove_tree(labelled)
    per_label: dict[str, int] = {"": 0}
    for lab in labels:
        per_label[lab.id] = 0
    rows = []
    for source in SOURCES:
        for cls, _ in count_photos(ext / source).items():
            label = assign(labels, source, cls, fold)
            for f in sorted((ext / source / cls).iterdir()):
                if f.suffix.lower() not in IMG:
                    continue
                rows.append((source, cls, f.relative_to(ext).as_posix(), label, licences.get(source, "")))
                per_label[label] += 1
                if label:
                    d = labelled / label
                    d.mkdir(parents=True, exist_ok=True)
                    link = d / f.name
                    if copy:
                        shutil.copyfile(f, link)  # content only: setting the dates fails on a Windows drive seen from WSL
                        continue
                    try:
                        link.symlink_to(os.path.relpath(f, d))
                    except OSError:  # file system without links
                        shutil.copyfile(f, link)  # content only: setting the dates fails on a Windows drive seen from WSL
    with (ext / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["source", "source_class", "file", "label", "licence"])
        w.writerows(rows)
    return per_label


def outside_or_ignored(data_dir: Path) -> bool:
    """True when data_dir is outside the Git folder, or inside it but ignored by Git (the photos must never be committed)."""
    try:
        data_dir.resolve().relative_to(ROOT.resolve())
    except ValueError:
        return True
    import subprocess
    probe = data_dir / "external" / "x.jpg"
    try:
        return subprocess.run(["git", "check-ignore", "-q", str(probe)], cwd=ROOT, capture_output=True).returncode == 0
    except OSError:
        return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", help="root of the data tree (default: DATA_DIR of .env)")
    ap.add_argument("--only", choices=sorted(SOURCES), help="one source only")
    ap.add_argument("--remap", action="store_true", help="no download: rebuild manifest.csv and labelled/ for the active labels")
    ap.add_argument("--copy", action="store_true", help="labelled/ gets real copies of the photos, not links (Windows shows links as 0 bytes; needs disk space)")
    ap.add_argument("--dry-run", action="store_true", help="show what would be done, write nothing")
    ap.add_argument("--keep-zip", action="store_true", help="keep the downloaded zip files (default: delete them after extraction)")
    ap.add_argument("--url", action="append", default=[], metavar="SOURCE=URL", help="another address for a source (also file:// path)")
    a = ap.parse_args(argv)

    raw = a.data_dir or os.environ.get("DATA_DIR", "")
    if not raw.strip():
        say("DATA_DIR is not set: write DATA_DIR=~/pidog_data in .env and load it (set -a; . ./.env; set +a), or use --data-dir.")
        return 2
    data_dir = Path(raw).expanduser()
    ext = data_dir / "external"
    if not a.dry_run and not outside_or_ignored(data_dir):
        say(f"DATA_DIR is inside the Git folder and Git does not ignore it: the photos would end up in Git. Use a folder outside, e.g. ~/pidog_data.")
        return 2
    for item in a.url:
        name, _, url = item.partition("=")
        if name not in SOURCES or not url:
            say(f"--url expects SOURCE=URL with SOURCE in {sorted(SOURCES)}")
            return 2
        SOURCES[name]["urls"] = [url]

    from pidog_recycling import config  # noqa: E402  (after sys.path change)
    try:
        labels = config.build_labels(os.environ, config.HARD_MAX_YAW, ROOT)
    except config.ConfigError as exc:
        say(f"LABELS: {exc}")
        return 1
    chosen = [a.only] if a.only else sorted(SOURCES)
    problems = 0

    if not a.remap:
        for source in chosen:
            have = count_photos(ext / source)
            total = sum(SOURCES[source]["expected"].values())
            if complete(source, have):
                say(f"{source}: {sum(have.values())} photos already there, nothing to download")
                continue
            say(f"{source}: {sum(have.values())} of {total} photos present -> download from {SOURCES[source]['urls'][0] if SOURCES[source]['urls'] else '?'}")
            if a.dry_run:
                continue
            free = shutil.disk_usage(data_dir if data_dir.exists() else data_dir.anchor or ".").free
            if free < MIN_FREE_BYTES:
                say(f"{source}: only {free / 1e9:.1f} GB free in {data_dir}, at least {MIN_FREE_BYTES / 1e9:.0f} GB needed")
                problems += 1
                continue
            dl = ext / "_downloads"
            dl.mkdir(parents=True, exist_ok=True)
            zip_path = dl / f"{source}.zip"
            try:
                if not zip_path.exists():
                    download(SOURCES[source]["urls"], zip_path)
                counts = extract(zip_path, source, ext / source)
            except (RuntimeError, zipfile.BadZipFile) as exc:
                say(f"{source}: {exc}")
                if isinstance(exc, zipfile.BadZipFile):
                    zip_path.unlink(missing_ok=True)
                problems += 1
                continue
            (ext / source / "LICENCE.txt").write_text(SOURCES[source]["licence"], encoding="utf-8")
            if not a.keep_zip:
                zip_path.unlink(missing_ok=True)
            now = sum(counts.values())
            say(f"{source}: {now} photos extracted in {len(counts)} classes")
            if not complete(source, counts):
                missing = {c: n - counts.get(c, 0) for c, n in SOURCES[source]["expected"].items() if counts.get(c, 0) < n}
                say(f"{source}: photos missing {missing}")
                problems += 1
            elif now != total:
                say(f"{source}: {now} photos instead of {total} (extra photos in the zip, kept)")

    if a.dry_run:
        say("dry run: nothing written")
        return 1 if problems else 0
    ext.mkdir(parents=True, exist_ok=True)
    licences = {s: ("CC BY 4.0" if s == "realwaste" else "MIT") for s in SOURCES}
    per_label = build_manifest(ext, labels, licences, config.load_labels(ROOT).get("fold_into", {}), a.copy)
    say(f"\nactive labels: {', '.join(x.id for x in labels)}")
    say(f"{'label':<18}photos")
    for lab in labels:
        n = per_label[lab.id]
        say(f"{lab.id:<18}{n}" + ("   <- no photo for this label in RealWaste/TrashNet (own photos needed)" if n == 0 else ""))
    say(f"{'(no bin)':<18}{per_label['']}   <- kept to test the 'not sure' answer")
    say(f"manifest: {ext / 'manifest.csv'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
