"""What the dog does after a decision (spec sections 5.1, 5.2, 10): head, voice, tail. THE LEGS NEVER MOVE.

One interface, three implementations; the pipeline only calls these methods:
    head_to(yaw, pitch)       turn the head (centring)
    act(decision)             sure: head to the bin, say its name, wag the tail, head back. Not sure: tilt, say it, head back
    cannot_see()              centring failed: say so
    reset()                   back to the start position (head straight, tail centred, current gesture stops)
    state                     dict {yaw, pitch, roll, tail, said} that the web page draws

SimActuator keeps the head state and prints one `[SIM]` line per action (PC, and the demo without the dog).
DogActuator drives `scripts/dog_parts.HeadTail` (robot_hat servos, never `Pidog()`); it is only built on the Pi with PIDOG_STATUS=available.
ArmActuator sends one POST to ARM_URL/sort (spec 5.11).
Nothing here imports pidog or robot_hat: the hardware object is given by app.py.
"""
from __future__ import annotations

import threading

HOME_PITCH = -15      # the camera looks horizontally (measured 2026-12-11), same as scripts/dog_parts.CAMERA_PITCH


def clamp(value, limit):
    return max(-limit, min(limit, value))


class _Base:
    camera_follows_head = True

    def __init__(self, settings, tilt_roll=16.0, say=None):
        self.settings = settings
        self.tilt_roll = clamp(tilt_roll, 20.0)
        self.cancel = threading.Event()
        self.state = {"yaw": 0.0, "pitch": HOME_PITCH, "roll": 0.0, "tail": 0, "said": ""}
        self._say_hook = say

    def limits(self, yaw, pitch):
        """A pose beyond a limit is refused (ValueError), not clipped silently (AC-06)."""
        if abs(yaw) > self.settings.yaw_limit or abs(pitch) > self.settings.pitch_limit:
            raise ValueError(f"head pose yaw={yaw:g} pitch={pitch:g} is outside yaw +-{self.settings.yaw_limit:g} / pitch +-{self.settings.pitch_limit:g}")

    def act(self, decision):
        self.cancel.clear()
        if decision.bin is not None and decision.sure:
            self._to(decision.bin.yaw, HOME_PITCH, 0.0)
            self._say(decision.bin.id, decision.bin.speech("fr"))
            self._wag()
        else:
            self._to(0.0, HOME_PITCH, self.tilt_roll)
            self._say("unsure", "Je ne suis pas sûr")
        self._home()

    def cannot_see(self):
        self._say("unsure", "Je ne vois pas bien l'objet")

    def head_to(self, yaw, pitch=HOME_PITCH):
        self.limits(yaw, pitch)
        self._to(yaw, pitch, 0.0)

    def reset(self):
        self.cancel.set()
        self._home()

    def _home(self):
        self._to(0.0, HOME_PITCH, 0.0)
        self.state["tail"] = 0

    def _say(self, key, text):
        self.state["said"] = text
        if self._say_hook:
            self._say_hook(key, text)


class SimActuator(_Base):
    """The same calls as the dog, no hardware: prints `[SIM]` lines, keeps the head state that the page draws."""
    camera_follows_head = False       # the picture does not move in simulation: the pipeline computes the offset (spec 5.4)

    def __init__(self, settings, tilt_roll=16.0, out=print, say=None):
        super().__init__(settings, tilt_roll, say)
        self.out, self.history = out, []

    def _log(self, line):
        self.history.append(line)
        self.out("[SIM] " + line)

    def _to(self, yaw, pitch, roll):
        self.state.update(yaw=yaw, pitch=pitch, roll=roll)
        self._log(f"head yaw={yaw:g}, pitch={pitch:g}, roll={roll:g}")

    def _wag(self):
        self.state["tail"] = 1
        self._log("wag_tail")

    def _say(self, key, text):
        super()._say(key, text)
        self._log(f'say "{text}"')


class DogActuator(_Base):
    """Real dog: `parts` is a `dog_parts.HeadTail`, `play` plays a file, `voice_dir` holds <bin colour>.wav, unsure.wav."""

    def __init__(self, settings, parts, play, voice_dir="voice", fmt="wav", tilt_roll=16.0, speed=40):
        super().__init__(settings, tilt_roll)
        self.parts, self.play, self.voice_dir, self.fmt = parts, play, voice_dir, fmt
        self.speed = min(int(speed), settings.max_speed)

    def _to(self, yaw, pitch, roll):
        self.parts.head_to(yaw, pitch, self.speed, roll)
        self.state.update(yaw=yaw, pitch=pitch, roll=roll)

    def _wag(self):
        self.state["tail"] = 1
        self.parts.wag(steps=4, speed=self.speed)

    def _say(self, key, text):
        super()._say(key, text)
        self.play(f"{self.voice_dir}/{key}.{self.fmt}")

    def _home(self):
        self.parts.centre(self.speed)
        self.state.update(yaw=0.0, pitch=HOME_PITCH, roll=0.0, tail=0)


class ArmActuator(_Base):
    """Robot arm by a web call (spec 5.11): one POST per sure decision; an error or 10 s counts as "not sure"."""
    camera_follows_head = False

    def __init__(self, settings, url, post=None, timeout=10):
        super().__init__(settings)
        self.url, self.timeout = url.rstrip("/"), timeout
        if post is None:
            import requests
            post = requests.post
        self.post = post

    def _to(self, yaw, pitch, roll):
        self.state.update(yaw=yaw, pitch=pitch, roll=roll)

    def _wag(self):
        pass

    def act(self, decision, object_id="0"):
        if decision.bin is None or not decision.sure:
            self._say("unsure", "Je ne suis pas sûr")
            return False
        try:
            r = self.post(f"{self.url}/sort", json={"object_id": object_id, "bin": decision.bin.id, "confidence": round(decision.p, 4)},
                          timeout=self.timeout)
            ok = r.status_code == 200
        except Exception:
            ok = False
        if not ok:
            self._say("unsure", "Je ne suis pas sûr")
        return ok
