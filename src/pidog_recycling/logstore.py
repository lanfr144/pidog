"""Log of the decisions and corrections by a human (spec 5.6, 5.7, section 8).

`log.jsonl` (one JSON object per line), `photos/<id>.jpg`; a correction also copies the photo to `corrections/<label>/<id>.jpg`
(that folder is kept out of Git, photos may never be committed). Nothing is logged when there is no object (5.3).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import threading
from datetime import datetime
from pathlib import Path

ID_RE = re.compile(r"^\d{8}-\d{6}-\d{4}$")
NOT_A_WASTE = "rien"


class LogError(ValueError):
    pass


class LogStore:
    def __init__(self, log_dir="logs", corrections_dir="data/corrections", labels=(), dog="pidog-bts", mode="sim"):
        self.dir, self.corrections = Path(log_dir), Path(corrections_dir)
        self.file, self.photos = self.dir / "log.jsonl", self.dir / "photos"
        self.labels, self.dog, self.mode = list(labels), dog, mode
        self.lock = threading.Lock()
        self.photos.mkdir(parents=True, exist_ok=True)

    def entries(self):
        if not self.file.is_file():
            return []
        out = []
        for line in self.file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                out.append(json.loads(line))
        return out

    def newest_first(self, limit=50):
        return list(reversed(self.entries()))[:limit]

    def add(self, image, predicted, probs, threshold, decision, now=None):
        with self.lock:
            now = now or datetime.now().astimezone()
            entries = self.entries()
            same = sum(1 for e in entries if e["id"].startswith(now.strftime("%Y%m%d-%H%M%S")))
            eid = f"{now.strftime('%Y%m%d-%H%M%S')}-{same + 1:04d}"
            image.convert("RGB").save(self.photos / f"{eid}.jpg", quality=90)
            entry = {"id": eid, "time": now.isoformat(timespec="seconds"), "image": f"photos/{eid}.jpg", "dog": self.dog,
                     "mode": self.mode, "predicted": predicted, "probs": {k: round(v, 4) for k, v in (probs or {}).items()},
                     "threshold": threshold, "decision": decision, "human_label": None, "corrected_at": None}
            with open(self.file, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            return entry

    def archive(self, now=None):
        """Clear the log of the page: log.jsonl and photos/ are MOVED to <log dir>/archive/<time>/, nothing is deleted
        (the corrected photos in data/corrections/ stay where they are). Returns the number of entries moved."""
        with self.lock:
            n = len(self.entries())
            if n == 0 and not any(self.photos.iterdir()):
                return 0
            target = self.dir / "archive" / (now or datetime.now().astimezone()).strftime("%Y%m%d-%H%M%S")
            target.mkdir(parents=True, exist_ok=True)
            if self.file.is_file():
                shutil.move(str(self.file), str(target / "log.jsonl"))
            shutil.move(str(self.photos), str(target / "photos"))
            self.photos.mkdir(parents=True, exist_ok=True)
            return n

    def photo_path(self, entry_id):
        if not ID_RE.match(entry_id or ""):
            raise LogError("unsafe photo name")
        path = self.photos / f"{entry_id}.jpg"
        if not path.is_file():
            raise LogError("no such photo")
        return path

    def correct(self, entry_id, label, now=None):
        """A person gives the right answer: one of the active labels, or `rien` (not a waste)."""
        if not ID_RE.match(entry_id or ""):
            raise LogError("unsafe entry id")
        allowed = set(self.labels) | {NOT_A_WASTE}
        if label not in allowed:
            raise LogError(f"{label!r} is not an active label (choose one of {sorted(allowed)})")
        with self.lock:
            entries = self.entries()
            hit = next((e for e in entries if e["id"] == entry_id), None)
            if hit is None:
                raise LogError("no such entry")
            hit["human_label"] = label
            hit["corrected_at"] = (now or datetime.now().astimezone()).isoformat(timespec="seconds")
            fd, tmp = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                for e in entries:
                    f.write(json.dumps(e, ensure_ascii=False) + "\n")
            os.replace(tmp, self.file)
            target = self.corrections / label
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.photo_path(entry_id), target / f"{entry_id}.jpg")
            return hit
