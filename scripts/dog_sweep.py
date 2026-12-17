#!/usr/bin/env python3
"""Sweep the head of the dog over several yaw angles and take one picture at each (TG-172: camera field of view, pixel to angle).

Run it ON THE PI, in a normal ssh session, with Buddy stopped, the dog on the floor, ONE object (a bottle, a box) standing alone
in front of it on a plain background (objects only, never people):

    python3 dog_sweep.py                      # dry run: prints the yaw list and the folder, nothing moves
    python3 dog_sweep.py --go                 # yaw -30 -20 -10 0 10 20 30, one picture each
    python3 dog_sweep.py --go --yaws -35 0 35

Result: dog_photos/sweep_<date>_<time>/yaw_m30.jpg ... yaw_p30.jpg (m = minus, p = plus). Bring them to the PC with `./todo_wsl.sh fetch`.
Measuring how far the object moves in the picture between two yaws gives the pixels per degree: that number is what the centring
(TG-170) needs. The legs never move: no `Pidog()`, speed at most 60, yaw -35..35 (values outside are cut), head and tail centred at the end.
"""
import argparse
import os
import sys
import time

import dog_parts as dp

DEFAULT_YAWS = [-30, -20, -10, 0, 10, 20, 30]


def yaw_name(yaw):
    return f"yaw_{'m' if yaw < 0 else 'p'}{abs(int(round(yaw))):02d}.jpg"


def main(argv=None, dog_factory=None, photo=None, sleep=time.sleep):
    ap = argparse.ArgumentParser(description="head sweep with one picture per yaw, no legs")
    ap.add_argument("--yaws", type=float, nargs="+", default=DEFAULT_YAWS)
    ap.add_argument("--pitch", type=float, default=dp.CAMERA_PITCH)
    ap.add_argument("--out", default="dog_photos")
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args(argv)
    yaws = []
    for y in a.yaws:
        c = dp.clamp(y, dp.YAW_LIMIT)
        if c != y:
            print(f"NOTE: yaw {y:g} is outside -{dp.YAW_LIMIT}..{dp.YAW_LIMIT}: using {c:g}")
        yaws.append(c)
    folder = os.path.join(a.out, "sweep_" + time.strftime("%Y%m%d_%H%M%S"))
    print(("[GO] " if a.go else "[DRY] ") + f"yaws {yaws}, pitch {dp.clamp(a.pitch, dp.PITCH_LIMIT):g}, pictures in {folder} (legs not used)")
    if not a.go:
        return 0
    busy = dp.other_programs_running("dog_sweep")
    if busy:
        print("STOP: another program seems to use the dog:", *busy, sep="\n   ")
        return 2
    os.makedirs(folder, exist_ok=True)
    dog = (dog_factory or dp.HeadTail)()
    shoot = photo or dp.take_photo
    bad = 0
    try:
        for y in yaws:
            dog.head_to(y, a.pitch, 40)
            sleep(0.8)  # the head stops and the picture is sharp
            path = os.path.join(folder, yaw_name(y))
            ok = shoot(path)
            bad += not ok
            print(f"  yaw {y:+.0f}: {'saved ' + path if ok else 'NO PICTURE (camera busy?)'}")
        print(f"SWEEP={folder}")
        return 1 if bad else 0
    except KeyboardInterrupt:
        print("Interrupted.")
        return 130
    finally:
        dog.centre(40)


if __name__ == "__main__":
    sys.exit(main())
