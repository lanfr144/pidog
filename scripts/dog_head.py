#!/usr/bin/env python3
"""Hold the head of the dog in a pose, for example looking down at an object while photos are taken.

Run it ON THE PI, in a normal ssh session, with Buddy stopped:

    python3 dog_head.py                       # dry run: prints the pose, nothing moves
    python3 dog_head.py --pitch -15 --go      # head tilted by -15 (try +15 if the head goes the wrong way)
    python3 dog_head.py --yaw 10 --pitch -15 --go

The head stays in the pose until you press Enter or Ctrl+C in this window. In another window take the photos
(./scripts/dog_photos.sh on the PC): the camera is on the head, so the picture follows the pose. At the end the
head goes back to the centre.

Safety: one servo of a leg is burnt, so the LEGS NEVER MOVE: this script does not create `Pidog()` (which sends angles to the
legs when it starts and when it closes) but drives only the head servos through `dog_parts.py`. Speed never above 60,
head yaw -35..35, head pitch -20..20 (values outside are cut to the limit and said out loud); refuses to start if Buddy (main.py) or
another app.py runs.
"""
import argparse
import sys

import dog_parts as dp

HEAD_SPEED = 40


def pose(yaw, pitch):
    """(yaw, pitch, notes): the pose cut to the limits, and a note for each value that was cut."""
    notes = []
    y, p = dp.clamp(yaw, dp.YAW_LIMIT), dp.clamp(pitch, dp.PITCH_LIMIT)
    if y != yaw:
        notes.append(f"yaw {yaw:g} is outside -{dp.YAW_LIMIT}..{dp.YAW_LIMIT}: using {y:g}")
    if p != pitch:
        notes.append(f"pitch {pitch:g} is outside -{dp.PITCH_LIMIT}..{dp.PITCH_LIMIT}: using {p:g}")
    return y, p, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description="hold the head of the dog in a pose (no legs)")
    ap.add_argument("--yaw", type=float, default=0.0, help="left/right, degrees, -35..35 (negative = one side)")
    ap.add_argument("--pitch", type=float, default=0.0, help="up/down, degrees, -20..20 (try both signs the first time)")
    ap.add_argument("--go", action="store_true", help="really move the head (without it: dry run)")
    a = ap.parse_args(argv)
    yaw, pitch, notes = pose(a.yaw, a.pitch)
    for n in notes:
        print("NOTE:", n)
    speed = dp.clamp_speed(HEAD_SPEED)
    print(("[GO] " if a.go else "[DRY] ") + f"head to yaw {yaw:g}, pitch {pitch:g} at speed {speed} (legs not used)")
    if not a.go:
        return 0
    busy = dp.other_programs_running("dog_head")
    if busy:
        print("STOP: another program seems to use the dog:")
        for line in busy:
            print("  ", line)
        return 2
    dog = dp.HeadTail()
    try:
        dog.head_to(yaw, pitch, speed)
        print("Head in position. Take the photos in another window. Press Enter (or Ctrl+C) here to finish.")
        try:
            input()
        except (KeyboardInterrupt, EOFError):
            pass
        return 0
    finally:
        dog.centre(speed)


if __name__ == "__main__":
    sys.exit(main())
