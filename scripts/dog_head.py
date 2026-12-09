#!/usr/bin/env python3
"""Hold the head of the dog in a pose, for example looking down at an object while photos are taken.

Run it ON THE PI, in a normal ssh session, with the dog on the floor and Buddy stopped:

    python3 dog_head.py                       # dry run: prints the pose, nothing moves
    python3 dog_head.py --pitch -15 --go      # head tilted by -15 (try +15 if the head goes the wrong way)
    python3 dog_head.py --yaw 10 --pitch -15 --go

The head stays in the pose until you press Enter or Ctrl+C in this window. In another window take the photos
(./scripts/dog_photos.sh on the PC): the camera is on the head, so the picture follows the pose. At the end the
head goes back to the centre and the dog is closed cleanly.

Safety (rules of the Student Guide): speed never above 60, head yaw -35..35, head pitch -20..20 (values outside are
cut to the limit and said out loud), no legs, no tail; refuses to start if Buddy (main.py) or another app.py runs.
"""
import argparse
import subprocess
import sys
import time

SPEED_MAX = 60
YAW_LIMIT, PITCH_LIMIT = 35, 20
HEAD_SPEED = 40


def clamp(value, limit):
    return max(-limit, min(limit, value))


def pose(yaw, pitch):
    """(yaw, pitch, notes): the pose cut to the limits, and a note for each value that was cut."""
    notes = []
    y, p = clamp(yaw, YAW_LIMIT), clamp(pitch, PITCH_LIMIT)
    if y != yaw:
        notes.append(f"yaw {yaw:g} is outside -{YAW_LIMIT}..{YAW_LIMIT}: using {y:g}")
    if p != pitch:
        notes.append(f"pitch {pitch:g} is outside -{PITCH_LIMIT}..{PITCH_LIMIT}: using {p:g}")
    return y, p, notes


def other_programs_running():
    out = subprocess.run(["pgrep", "-af", r"main\.py|app\.py"], capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if "dog_head" not in l and "pgrep" not in l]


def main(argv=None):
    ap = argparse.ArgumentParser(description="hold the head of the dog in a pose")
    ap.add_argument("--yaw", type=float, default=0.0, help="left/right, degrees, -35..35 (negative = one side)")
    ap.add_argument("--pitch", type=float, default=0.0, help="up/down, degrees, -20..20 (try both signs the first time)")
    ap.add_argument("--go", action="store_true", help="really move the head (without it: dry run)")
    a = ap.parse_args(argv)
    yaw, pitch, notes = pose(a.yaw, a.pitch)
    for n in notes:
        print("NOTE:", n)
    target = [yaw, 0, pitch]
    print(("[GO] " if a.go else "[DRY] ") + f"head to yaw {yaw:g}, pitch {pitch:g} at speed {min(HEAD_SPEED, SPEED_MAX)}")
    if not a.go:
        return 0
    busy = other_programs_running()
    if busy:
        print("STOP: another program seems to use the dog:")
        for line in busy:
            print("  ", line)
        return 2
    from pidog import Pidog
    dog = Pidog()
    try:
        time.sleep(0.5)
        dog.head_move([target], immediately=True, speed=min(HEAD_SPEED, SPEED_MAX))
        dog.wait_head_done()
        print("Head in position. Take the photos in another window. Press Enter (or Ctrl+C) here to finish.")
        try:
            input()
        except (KeyboardInterrupt, EOFError):
            pass
        return 0
    finally:
        try:
            dog.head_move([[0, 0, 0]], immediately=True, speed=min(HEAD_SPEED, SPEED_MAX))
            dog.wait_head_done()
        finally:
            dog.close()


if __name__ == "__main__":
    sys.exit(main())
