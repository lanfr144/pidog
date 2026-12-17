#!/usr/bin/env python3
"""Make the dog say its sentences, one voice file after the other (TG-114: voice on the speaker). Nothing moves: no head, no tail, no legs.

Run it ON THE PI, in a normal ssh session, from the project folder, Buddy stopped:

    python3 dog_say.py                         # dry run: lists the files it would play
    python3 dog_say.py --go                    # blue, white, yellow, unsure, none
    python3 dog_say.py --go voice/blue.wav     # only this file
    python3 dog_say.py --go --pause 2

Result per file: `played` or `NOT played` (file or player missing). Exit 0 = all played, 1 = at least one not played, 2 = no file.
The speaker amplifier is switched on by `dog_parts.play`; no `Pidog()` is created, so the legs stay as they are.
"""
import argparse
import sys
import time
from pathlib import Path

import dog_parts as dp

DEFAULT = ["blue", "white", "yellow", "unsure", "none"]


def main(argv=None, play=None, sleep=time.sleep):
    ap = argparse.ArgumentParser(description="play the voice files, nothing moves")
    ap.add_argument("files", nargs="*", help="files to play (default: voice/<blue,white,yellow,unsure,none>.wav)")
    ap.add_argument("--folder", default="voice")
    ap.add_argument("--pause", type=float, default=1.0, help="seconds between two files")
    ap.add_argument("--go", action="store_true", help="really play (without it: dry run)")
    a = ap.parse_args(argv)
    files = a.files or [str(Path(a.folder) / f"{n}.wav") for n in DEFAULT]
    missing = [f for f in files if not Path(f).expanduser().is_file()]
    if missing and not a.go:
        print("missing:", ", ".join(missing))
    if not a.go:
        print("dry run, would play:", ", ".join(files), "(add --go)")
        return 0 if not missing else 2
    play = play or dp.play
    bad = 0
    for f in files:
        ok = bool(play(f))
        bad += not ok
        print(f"  {'played' if ok else 'NOT played'}: {f}")
        sleep(a.pause)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
