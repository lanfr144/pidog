#!/usr/bin/env python3
"""PiDog hardware smoke test: wag the tail, then bark 3 times.

Run it ON THE PI, in a normal ssh session (not as a one-line `ssh host "python ..."`),
with the dog on the floor and Buddy stopped:

    python3 dog_hello.py            # dry run: prints what it would do, nothing moves
    python3 dog_hello.py --go       # really moves the dog

Safety (rules of the Student Guide):
  - speed never above 60, head yaw -35..35, head pitch -20..20
  - no leg walking, only tail and head; the dog stays in its start pose
  - refuses to start if Buddy (main.py) or another app.py is running
  - always closes the dog cleanly, also on Ctrl+C
"""
import subprocess
import sys
import time

SPEED_MAX = 60
YAW_LIMIT, PITCH_LIMIT = 35, 20
WAG_STEPS, WAG_SPEED = 6, 55
BARKS, BARK_SOUND = 3, "single_bark_1"
HEAD_SPEED = 55


def clamp_speed(speed):
    return min(int(speed), SPEED_MAX)


def clamp_head(yaw, roll, pitch):
    return [max(-YAW_LIMIT, min(YAW_LIMIT, yaw)), roll, max(-PITCH_LIMIT, min(PITCH_LIMIT, pitch))]


def other_programs_running():
    """Return the command lines of Buddy / other apps that would use the motors."""
    out = subprocess.run(["pgrep", "-af", r"main\.py|app\.py"], capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if "dog_hello" not in l and "pgrep" not in l]


def main(go):
    if go:
        busy = other_programs_running()
        if busy:
            print("STOP: another program seems to use the dog:")
            for line in busy:
                print("  ", line)
            print("Stop Buddy first (button 'Send Buddy to sleep') and check nobody else uses the dog.")
            return 2
        from pidog import Pidog
        dog = Pidog()
    else:
        dog = None

    def act(msg, fn=None):
        print(("[GO] " if go else "[DRY] ") + msg)
        if go and fn:
            fn()

    try:
        time.sleep(0.5)
        act("wag tail x%d, speed %d" % (WAG_STEPS, WAG_SPEED),
            lambda: (dog.do_action("wag_tail", step_count=WAG_STEPS, speed=clamp_speed(WAG_SPEED)),
                     dog.wait_all_done()))
        for i in range(1, BARKS + 1):
            up = clamp_head(0, 0, PITCH_LIMIT)
            act("bark %d/%d: head up %s + sound '%s'" % (i, BARKS, up, BARK_SOUND),
                lambda up=up: (dog.head_move([up], immediately=True, speed=clamp_speed(HEAD_SPEED)),
                               dog.speak(BARK_SOUND), dog.wait_head_done()))
            time.sleep(0.15)
            act("bark %d/%d: head back to centre" % (i, BARKS),
                lambda: (dog.head_move([clamp_head(0, 0, 0)], immediately=True, speed=clamp_speed(HEAD_SPEED)),
                         dog.wait_head_done()))
            time.sleep(0.6)
        print("Done.")
        return 0
    except KeyboardInterrupt:
        print("Interrupted.")
        return 130
    finally:
        if dog is not None:
            try:
                dog.tail_stop()
                dog.head_move([[0, 0, 0]], immediately=True, speed=clamp_speed(HEAD_SPEED))
                dog.wait_all_done()
            finally:
                dog.close()


if __name__ == "__main__":
    sys.exit(main("--go" in sys.argv[1:]))
