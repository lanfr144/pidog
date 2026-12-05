#!/usr/bin/env python3
"""Help to check that photos contain no person (rule: objects only, never people).

Looks for faces and full/upper bodies with the Haar detectors that ship with OpenCV.
It is a first filter, NOT a guarantee: a human must still look at every flagged photo, and a quick look at
a contact sheet of the others. Exit code 1 if some photo is flagged, 3 if the detectors cannot be loaded.

    python3 scripts/check_no_people.py data/raw            # every image under the folder
"""
from __future__ import annotations

import sys
from pathlib import Path

IMG = {".jpg", ".jpeg", ".png"}


def load_detectors():
    import cv2
    names = ["haarcascade_frontalface_default.xml", "haarcascade_profileface.xml", "haarcascade_upperbody.xml"]
    dets = []
    for n in names:
        path = Path(getattr(cv2.data, "haarcascades", "")) / n
        c = cv2.CascadeClassifier(str(path)) if path.is_file() else None
        if c is None or c.empty():
            raise RuntimeError(f"detector file {n} not found in this OpenCV build ({cv2.__version__}); "
                               "use opencv-python-headless 4.x (see requirements.txt) or check the photos by eye")
        dets.append((n.replace("haarcascade_", "").replace(".xml", ""), c))
    return cv2, dets


def flagged(cv2, dets, path: Path):
    img = cv2.imread(str(path))
    if img is None:
        return ["unreadable file"]
    gray = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    h = gray.shape[0]
    scale = 480 / h if h > 480 else 1.0
    if scale != 1.0:
        gray = cv2.resize(gray, None, fx=scale, fy=scale)
    hits = []
    for name, det in dets:
        found = det.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=6, minSize=(40, 40))
        if len(found):
            hits.append(f"{name} x{len(found)}")
    return hits


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    try:
        cv2, dets = load_detectors()
    except (ImportError, RuntimeError) as exc:
        print(f"cannot run: {exc}")
        return 3
    files = sorted(p for a in argv for p in Path(a).rglob("*") if p.suffix.lower() in IMG)
    bad = 0
    for f in files:
        hits = flagged(cv2, dets, f)
        if hits:
            bad += 1
            print(f"CHECK BY EYE  {f}  ({', '.join(hits)})")
    print(f"{len(files)} image(s) checked, {bad} flagged")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
