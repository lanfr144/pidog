"""Head, tail and voice of the dog WITHOUT creating `Pidog()`.

Why: one servo of a leg is burnt (owner, 2026-12-10) and the legs must never move. `Pidog()` sends angles to the 8 leg servos
when it starts (pidog.py: `leg_init_angles` = the 'lie' pose, then `Robot(pin_list=leg_pins ...)`) and `close()` calls
`stop_and_lie()`. So the head and the tail are driven here through `robot_hat.Robot`, the class `Pidog` itself uses, with the pins and
the calibration file of `pidog.py`. The leg pins are never given to anything (the test `tests/test_no_legs.py` checks it).

Values copied from `pidog.py` of the dog (pidog 1.3.13, read on 2026-12-10): DEFAULT_HEAD_PINS [4, 6, 5] = yaw, roll, pitch;
DEFAULT_TAIL_PIN [9]; HEAD_PITCH_OFFSET 45 added to the pitch servo; calibration file `~/.config/pidog/pidog.conf`.
Not verified on the dog: the sign of the pitch, the tail swing (TAIL_SWING) and the speaker amplifier (`enable_speaker`).
"""
import os
import subprocess
import time

SPEED_MAX = 60                      # Student Guide: speed never above 60
YAW_LIMIT, PITCH_LIMIT = 35, 20     # Student Guide: head yaw -35..35, pitch -20..20
ROLL_LIMIT = 20                     # head tilt: not in the guide, our own prudent limit (owner may lower it)
CAMERA_PITCH = -15                  # measured by the owner on 2026-12-11: the camera looks horizontally
HEAD_PINS = [4, 6, 5]               # yaw, roll, pitch
TAIL_PIN = [9]
HEAD_PITCH_OFFSET = 45
TAIL_SWING = 25                     # degrees each side for a wag (to check by eye on the dog)
LEG_PINS = [2, 3, 7, 8, 0, 1, 10, 11]   # NEVER used: here only so that the test can check that nothing receives them
BARK_FILE = "~/pidog/sounds/single_bark_1.mp3"   # sound of the SunFounder library, only read and played with mpg123


def clamp(value, limit):
    return max(-limit, min(limit, value))


def clamp_speed(speed):
    return min(int(speed), SPEED_MAX)


def head_angles(yaw, pitch, roll=0):
    """Servo angles [yaw, roll, pitch + offset] for a head pose, cut to the limits."""
    return [clamp(yaw, YAW_LIMIT), clamp(roll, ROLL_LIMIT), clamp(pitch, PITCH_LIMIT) + HEAD_PITCH_OFFSET]


def default_config_file():
    try:
        from pidog.pidog import config_file          # the same path as the library
        return config_file
    except Exception:
        return os.path.expanduser("~/.config/pidog/pidog.conf")


class HeadTail:
    """Head (3 servos) and tail (1 servo). No legs."""

    def __init__(self, robot_factory=None, config_file=None):
        if robot_factory is None:
            from robot_hat import Robot as robot_factory
        db = config_file or default_config_file()
        self.head = robot_factory(pin_list=list(HEAD_PINS), name="head", init_angles=[0, 0, HEAD_PITCH_OFFSET], db=db)
        self.tail = robot_factory(pin_list=list(TAIL_PIN), name="tail", init_angles=[0], db=db)
        try:                                         # same speed scale as Pidog (class constants, nothing is started)
            from pidog.pidog import Pidog as _lib
            self.head.max_dps = _lib.HEAD_DPS
            self.tail.max_dps = _lib.TAIL_DPS
        except Exception:
            pass

    def head_to(self, yaw, pitch, speed=40, roll=0):
        self.head.servo_move(head_angles(yaw, pitch, roll), clamp_speed(speed))

    def wag(self, steps=6, speed=55, swing=TAIL_SWING):
        for _ in range(steps):
            self.tail.servo_move([swing], clamp_speed(speed))
            self.tail.servo_move([-swing], clamp_speed(speed))
        self.tail.servo_move([0], clamp_speed(speed))

    def centre(self, speed=40):
        """Head straight and tail centred. Always safe to call, also after Ctrl+C."""
        self.head_to(0, 0, speed)
        self.tail.servo_move([0], clamp_speed(speed))


def play(path):
    """Play a sound file: .mp3 with mpg123, .wav with aplay (no sudo, no key). Returns False if the file or the player is missing."""
    path = os.path.expanduser(str(path))
    if not os.path.isfile(path):
        return False
    try:                                             # the speaker amplifier: best effort, Pidog() would do it at start
        from robot_hat import utils
        utils.enable_speaker()
    except Exception:
        pass
    cmd = ["aplay", "-q", path] if path.lower().endswith(".wav") else ["mpg123", "-q", path]
    try:
        subprocess.run(cmd, check=False)
    except FileNotFoundError:
        return False
    return True


def set_volume(percent, control="Master"):
    """Playback volume of the speaker (ALSA simple control, `amixer sset Master 90%`). 0..100. Returns True when amixer accepted it.
    On the dog `amixer scontrols` lists Master and Capture (Google voiceHAT sound card); no sudo needed."""
    percent = max(0, min(100, int(round(percent))))
    try:
        r = subprocess.run(["amixer", "-q", "sset", control, f"{percent}%"], check=False, capture_output=True)
    except FileNotFoundError:
        return False
    return r.returncode == 0


def bark(path=BARK_FILE):
    """One bark of the SunFounder library."""
    return play(path)


def take_photo(out, width=640, height=480):
    """One picture of the camera with rpicam-still (or libcamera-still). Returns True when the file exists."""
    for tool in ("rpicam-still", "libcamera-still"):
        try:
            subprocess.run([tool, "--nopreview", "--width", str(width), "--height", str(height), "-t", "1500", "-o", str(out)],
                           check=False, capture_output=True)
        except FileNotFoundError:
            continue
        return os.path.isfile(out) and os.path.getsize(out) > 0
    return False


def other_programs_running(own_name):
    out = subprocess.run(["pgrep", "-af", r"main\.py|app\.py"], capture_output=True, text=True).stdout
    return [line for line in out.splitlines() if own_name not in line and "pgrep" not in line]
