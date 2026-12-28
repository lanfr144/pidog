#!/usr/bin/env python3
"""Write `dog.conf`, the settings file for the application ON THE DOG (spec 5.12, AC-22, TG-119).

    python3 scripts/make_dog_env.py                         # .env -> dog.conf, CAMERA=dog GESTURE=sim (nothing moves)
    python3 scripts/make_dog_env.py --gesture dog           # the real gesture (the owner asks for it, `todo_wsl.sh app-run`)

`.env` is never copied to the dog (school key, ssh settings, Taiga token). Only the names of ALLOWED are taken from it, quoted for
the shell (`set -a; . ./dog.conf; set +a`). CAMERA and GESTURE are not read from `.env`: they come from the options. A value that
looks like an address or a URL stops the script. Exit 0 = written, 2 = something to fix. Only the standard library is used.
"""
from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# What the application needs on the dog. Nothing that is a key, a token, an address, or a path of the PC (DATA_DIR, MODEL_DIR, LOG_DIR).
ALLOWED = (
    "PORT", "BINS", "LABELS", "BIN_COLORS", "BIN_YAWS", "CONF_THRESHOLD", "CONF_THRESHOLDS", "UNSURE_POLICY",
    "CENTRE_PX_PER_DEG", "CENTRE_TOLERANCE_PX", "TILT_ROLL",
    "PIDOG_MAX_SPEED", "PIDOG_HEAD_YAW_LIMIT", "PIDOG_HEAD_PITCH_LIMIT", "VOICE_AUDIO_FORMAT",
)
SUSPECT = re.compile(r"https?://|\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|[A-Za-z]:\\|^~|^/", re.I)


class DogEnvError(Exception):
    pass


def parse(text: str) -> dict:
    """KEY=value lines of a .env file (comments, `export`, quotes and inline ` #` comments removed)."""
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, value = line.split("=", 1)
        value = value.strip()
        if value[:1] in "'\"" and value[-1:] == value[:1] and len(value) >= 2:
            value = value[1:-1]
        else:
            value = re.split(r"\s+#", value, maxsplit=1)[0].strip()
        out[key.strip()] = value
    return out


def make(env_text: str, camera: str = "dog", gesture: str = "sim") -> str:
    if gesture not in ("sim", "dog"):
        raise DogEnvError(f"GESTURE={gesture!r} refused: sim or dog")
    if camera not in ("dog", "folder", "webcam"):
        raise DogEnvError(f"CAMERA={camera!r} refused: dog, folder or webcam")
    env = parse(env_text)
    lines = [
        "# dog.conf - made by scripts/make_dog_env.py from .env, allowed names only. No key, no token, no address. Do not edit on the dog.",
        f"CAMERA={camera}",
        f"GESTURE={gesture}",
    ]
    for name in ALLOWED:
        value = env.get(name, "")
        if not value:
            continue
        if SUSPECT.search(value):
            raise DogEnvError(f"{name} looks like an address or a path: refused, nothing written")
        lines.append(f"{name}={shlex.quote(value)}")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--env", default=str(ROOT / ".env"))
    ap.add_argument("--out", default=str(ROOT / "dog.conf"))
    ap.add_argument("--camera", default="dog")
    ap.add_argument("--gesture", default="sim", help="sim (default, nothing moves) or dog")
    a = ap.parse_args(argv)
    src = Path(a.env)
    if not src.is_file():
        print(f"STOP: {src} not found (cp .env.example .env)")
        return 2
    try:
        text = make(src.read_text(encoding="utf-8"), a.camera, a.gesture)
    except DogEnvError as exc:
        print(f"STOP: {exc}")
        return 2
    Path(a.out).write_text(text, encoding="utf-8", newline="\n")
    n = len(text.splitlines()) - 1
    print(f"{a.out}: {n} settings, CAMERA={a.camera} GESTURE={a.gesture} (names from .env: {n - 2})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
