#!/usr/bin/env python3
"""One gesture of the dog, head and tail only (the legs never move): turn the head to a bin, say its name, wag the tail, go back.

Run it ON THE PI, in a normal ssh session, with Buddy stopped:

    python3 dog_gesture.py --yaw -19 --voice voice/blue.mp3          # dry run: prints the steps, nothing moves
    python3 dog_gesture.py --yaw -19 --voice voice/blue.mp3 --go     # blue bin: head -19, voice, tail, back to the centre
    python3 dog_gesture.py --roll 12 --voice voice/unsure.mp3 --go   # "not sure": head tilted by 12, voice, no tail
    python3 dog_gesture.py --yaw 10 --go --no-wag                    # only the head, to measure where a bin stands

What it is for: TG-109 (first head turn, then voice and tail), TG-110 (calibrate the yaw of each bin at its real place: change
--yaw until the head points to the bin, write the value in BIN_YAWS of .env), TG-114 (one voice file on the speaker) and the tilt
of "not sure" (--roll, to find with the dog in front of you; the tilt is a roll of the head servo, the library action that tilts
the head moves the legs and is not used).

Safety: no `Pidog()`; speed at most 60; yaw -35..35, pitch -20..20, roll -20..20 (cut to the limit and said out loud); refuses to start if
Buddy (main.py) or another app.py runs; head and tail are centred at the end, also after Ctrl+C.
"""
import argparse
import sys
import time

import dog_parts as dp

SPEED = 40


def limited(value, limit, name):
    v = dp.clamp(value, limit)
    return v, ([f"{name} {value:g} is outside -{limit}..{limit}: using {v:g}"] if v != value else [])


def main(argv=None):
    ap = argparse.ArgumentParser(description="head turn + voice + tail, no legs")
    ap.add_argument("--yaw", type=float, default=0.0, help="degrees, -35..35 (negative = left, as the bins -19, 0, +19)")
    ap.add_argument("--pitch", type=float, default=dp.CAMERA_PITCH, help="degrees, -20..20 (default: camera horizontal)")
    ap.add_argument("--roll", type=float, default=0.0, help="head tilt in degrees, -20..20 (0 = straight)")
    ap.add_argument("--voice", help="sound file to play once the head is in place (.mp3 or .wav)")
    ap.add_argument("--no-wag", action="store_true", help="do not wag the tail")
    ap.add_argument("--hold", type=float, default=1.0, help="seconds to stay in the pose after the voice")
    ap.add_argument("--go", action="store_true", help="really move (without it: dry run)")
    a = ap.parse_args(argv)
    yaw, n1 = limited(a.yaw, dp.YAW_LIMIT, "yaw")
    pitch, n2 = limited(a.pitch, dp.PITCH_LIMIT, "pitch")
    roll, n3 = limited(a.roll, dp.ROLL_LIMIT, "roll")
    for n in n1 + n2 + n3:
        print("NOTE:", n)
    tag = "[GO] " if a.go else "[DRY] "
    steps = [f"head to yaw {yaw:g}, pitch {pitch:g}, roll {roll:g} at speed {dp.clamp_speed(SPEED)}"]
    if a.voice:
        steps.append(f"voice: {a.voice}")
    if not a.no_wag:
        steps.append("wag the tail x4")
    steps.append("head and tail back to the centre")
    for s in steps:
        print(tag + s + " (legs not used)")
    if not a.go:
        return 0
    busy = dp.other_programs_running("dog_gesture")
    if busy:
        print("STOP: another program seems to use the dog:")
        for line in busy:
            print("  ", line)
        return 2
    dog = dp.HeadTail()
    try:
        dog.head_to(yaw, pitch, SPEED, roll)
        if a.voice and not dp.play(a.voice):
            print("no sound: file or player (mpg123 / aplay) missing")
        if not a.no_wag:
            dog.wag(4, 55)
        time.sleep(max(0.0, a.hold))
        return 0
    except KeyboardInterrupt:
        print("Interrupted.")
        return 130
    finally:
        dog.centre(SPEED)


if __name__ == "__main__":
    sys.exit(main())
