#!/usr/bin/env python3
"""PiDog Recycling Helper: camera -> classifier -> decision -> dog (head, voice, tail), with a web page (spec sections 3 to 10).

    set -a; . ./.env; set +a
    python3 app.py --check        # build everything, print the settings, start nothing
    python3 app.py                # PC: CAMERA=folder|webcam, GESTURE=sim; page on http://localhost:$PORT
    python3 app.py --once         # one round on the console, no web page

On the dog (owner present, Buddy stopped, PIDOG_STATUS=available, ssh session): GESTURE=dog CAMERA=dog python3 app.py
Esc in an interactive terminal = back to the start position, like the button of the page. THE LEGS NEVER MOVE (head and tail only).
"""
from __future__ import annotations

import argparse
import os
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))          # dog_parts (head and tail without Pidog())
sys.path.insert(0, str(ROOT))

from pidog_recycling import config, gesture  # noqa: E402
from pidog_recycling.camera import make_camera  # noqa: E402
from pidog_recycling.classifier import Classifier, ModelError  # noqa: E402
from pidog_recycling.logstore import LogStore  # noqa: E402
from pidog_recycling.pipeline import Pipeline  # noqa: E402
from pidog_recycling.web import create_app  # noqa: E402


def number(env, name, default, low, high):
    try:
        v = float(env.get(name) or default)
    except ValueError as exc:
        raise config.ConfigError(f"{name} is not a number") from exc
    if not low <= v <= high:
        raise config.ConfigError(f"{name}={v:g} refused: expected {low:g} to {high:g}")
    return v


def folder(env, name, default):
    p = Path(os.path.expanduser(env.get(name) or default))
    return p if p.is_absolute() else ROOT / p


def build(env=None, camera=None, classifier=None, actuator=None, root=ROOT):
    """Wire the layers from the settings. The arguments let the tests give fakes."""
    env = os.environ if env is None else env
    s = config.load_settings(env)
    px = number(env, "CENTRE_PX_PER_DEG", 13.3, 1, 100)
    tol = number(env, "CENTRE_TOLERANCE_PX", 40, 1, 320)
    roll = number(env, "TILT_ROLL", 16, 0, 20)
    clf = classifier or Classifier(folder(env, "MODEL_DIR", "models"))
    cam = camera or make_camera(s.camera, folder=root / "test_photos")
    if actuator is None:
        if s.gesture == "dog":
            import dog_parts as dp                      # robot_hat only on the Pi
            actuator = gesture.DogActuator(s, dp.HeadTail(), dp.play, voice_dir=str(root / "voice"), fmt=s.voice_format,
                                           tilt_roll=roll, speed=s.max_speed)
        elif s.gesture == "arm":
            actuator = gesture.ArmActuator(s, s.arm_url)
        else:
            actuator = gesture.SimActuator(s, tilt_roll=roll)
    store = LogStore(folder(env, "LOG_DIR", "logs"), root / "data" / "corrections", [x for c in clf.classes if c != clf.unsure for x in [c]],
                     mode=s.gesture)
    return s, Pipeline(s, cam, clf, actuator, store, px_per_deg=px, tolerance_px=tol), store


def watch_escape(callback):
    """Esc in an interactive terminal (ssh session): same function as the button. Does nothing without a terminal."""
    if not sys.stdin.isatty():
        return
    try:
        import termios
        import tty
    except ImportError:
        return

    def loop():
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            while True:
                if sys.stdin.read(1) == "\x1b":
                    callback()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
    threading.Thread(target=loop, daemon=True).start()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="build everything and print the settings, start nothing")
    ap.add_argument("--once", action="store_true", help="one round on the console, no web page")
    a = ap.parse_args(argv)
    try:
        s, pipe, store = build()
    except (config.ConfigError, ModelError, FileNotFoundError, RuntimeError) as exc:
        print("STOP:", exc)
        return 2
    bins = ", ".join(f"{b.colour}={'+'.join(b.classes)}@{b.yaw:g}" for b in s.bins)
    print(f"camera={s.camera} gesture={s.gesture} port={s.port} limits: speed<={s.max_speed} yaw +-{s.yaw_limit:g} pitch +-{s.pitch_limit:g}")
    print(f"bins: {bins}; limit {s.conf_threshold:g}; legs: never moved")
    if a.check:
        return 0
    try:
        if a.once:
            r = pipe.run_once()
            print(r.state, r.decision.decision if r.decision else "", f"{r.decision.p:.2f}" if r.decision else "")
            return 0
        watch_escape(pipe.reset)
        create_app(pipe, store, s).run(host="0.0.0.0", port=s.port, threaded=True)
    except KeyboardInterrupt:
        pass
    finally:
        pipe.reset()                                    # head straight and tail centred, also after Ctrl+C
    return 0


if __name__ == "__main__":
    sys.exit(main())
