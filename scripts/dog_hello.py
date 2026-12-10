#!/usr/bin/env python3
"""PiDog hardware smoke test: wag the tail, then bark 3 times with a small nod. The legs never move.

Run it ON THE PI, in a normal ssh session (not as a one-line `ssh host "python ..."`), with Buddy stopped:

    python3 dog_hello.py            # dry run: prints what it would do, nothing moves
    python3 dog_hello.py --go       # really moves the tail and the head

Safety: one servo of a leg is burnt (2026-12-10), so this script does not create `Pidog()` (it would send angles to the legs when it
starts and `close()` would lie the dog down). Head and tail only, through `dog_parts.py`:
  - speed never above 60, head yaw -35..35, head pitch -20..20
  - refuses to start if Buddy (main.py) or another app.py is running
  - head and tail go back to the centre at the end, also on Ctrl+C
The bark is the sound file of the SunFounder library played with `mpg123 -q`.
"""
import sys
import time

import dog_parts as dp

WAG_STEPS, WAG_SPEED = 6, 55
BARKS = 3
HEAD_SPEED = 55


def main(go):
    if go:
        busy = dp.other_programs_running("dog_hello")
        if busy:
            print("STOP: another program seems to use the dog:")
            for line in busy:
                print("  ", line)
            print("Stop Buddy first (button 'Send Buddy to sleep') and check nobody else uses the dog.")
            return 2
        dog = dp.HeadTail()
    else:
        dog = None

    def act(msg, fn=None):
        print(("[GO] " if go else "[DRY] ") + msg + " (legs not used)")
        if go and fn:
            fn()

    try:
        time.sleep(0.5)
        act("wag tail x%d, speed %d" % (WAG_STEPS, dp.clamp_speed(WAG_SPEED)),
            lambda: dog.wag(WAG_STEPS, WAG_SPEED))
        for i in range(1, BARKS + 1):
            act("bark %d/%d: head up %d degrees + bark sound" % (i, BARKS, dp.PITCH_LIMIT),
                lambda: (dog.head_to(0, dp.PITCH_LIMIT, HEAD_SPEED), print("  sound played" if dp.bark() else "  no sound: file or mpg123 missing")))
            time.sleep(0.15)
            act("bark %d/%d: head back to centre" % (i, BARKS), lambda: dog.head_to(0, 0, HEAD_SPEED))
            time.sleep(0.6)
        print("Done.")
        return 0
    except KeyboardInterrupt:
        print("Interrupted.")
        return 130
    finally:
        if dog is not None:
            dog.centre(HEAD_SPEED)


if __name__ == "__main__":
    sys.exit(main("--go" in sys.argv[1:]))
