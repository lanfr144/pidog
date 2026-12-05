"""Settings of the application: .env variables + the PIDOG_STATUS flag file.

Rules (specs/spec.md section 6):
  - every setting comes from the environment (the .env file is sourced by the shell or by Docker);
  - an environment variable always wins over the defaults chosen from the flag;
  - the dog is only driven (GESTURE=dog) when the code runs ON the Pi AND the flag says "available".
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATUS_VALUES = ("available", "unavailable")
CAMERAS = ("webcam", "folder", "dog")
GESTURES = ("sim", "dog", "arm")
UNSURE_POLICIES = ("ask", "residual")


class ConfigError(ValueError):
    """A setting has an unusable value."""


def read_status(root: Path = ROOT) -> str:
    """Return 'available' or 'unavailable'. A missing or unreadable file means unavailable."""
    try:
        value = (root / "PIDOG_STATUS").read_text(encoding="utf-8").strip().lower()
    except OSError:
        return "unavailable"
    return value if value in STATUS_VALUES else "unavailable"


def on_pi() -> bool:
    try:
        return "raspberry pi" in Path("/proc/device-tree/model").read_text(errors="ignore").lower()
    except OSError:
        return False


def load_labels(root: Path = ROOT) -> dict:
    return json.loads((root / "labels.json").read_text(encoding="utf-8"))


def _threshold(text: str, name: str) -> float:
    try:
        value = float(text)
    except ValueError as exc:
        raise ConfigError(f"{name}={text!r} is not a number") from exc
    if not 0.0 <= value <= 1.0:
        raise ConfigError(f"{name}={value} must be between 0 and 1")
    return value


@dataclass(frozen=True)
class Settings:
    status: str
    on_pi: bool
    camera: str
    gesture: str
    port: int
    conf_threshold: float
    thresholds: dict = field(default_factory=dict)  # label id -> limit actually used
    unsure_policy: str = "ask"
    arm_url: str = ""

    def threshold_for(self, label_id: str) -> float:
        return self.thresholds.get(label_id, self.conf_threshold)


def default_modes(status: str, pi: bool, has_webcam: bool = True) -> tuple[str, str]:
    """Default (CAMERA, GESTURE) chosen from the flag. Environment variables override them."""
    if pi and status == "available":
        return "dog", "dog"
    return ("webcam" if has_webcam else "folder"), "sim"


def load_settings(env=None, root: Path = ROOT, pi: bool | None = None, has_webcam: bool | None = None) -> Settings:
    env = os.environ if env is None else env
    pi = on_pi() if pi is None else pi
    has_webcam = Path("/dev/video0").exists() if has_webcam is None else has_webcam
    status = read_status(root)
    cam_default, ges_default = default_modes(status, pi, has_webcam)

    camera = env.get("CAMERA") or cam_default
    gesture = env.get("GESTURE") or ges_default
    if camera not in CAMERAS:
        raise ConfigError(f"CAMERA={camera!r}: expected one of {CAMERAS}")
    if gesture not in GESTURES:
        raise ConfigError(f"GESTURE={gesture!r}: expected one of {GESTURES}")
    # Safety: the dog moves only on the Pi and only when the owner has set the flag to "available".
    if gesture == "dog" and not (pi and status == "available"):
        raise ConfigError("GESTURE=dog refused: it needs to run on the Pi and PIDOG_STATUS=available")
    if camera == "dog" and not pi:
        raise ConfigError("CAMERA=dog refused: the dog camera can only be read on the Pi")

    default_limit = _threshold(env.get("CONF_THRESHOLD") or "0.80", "CONF_THRESHOLD")
    thresholds = {}
    for label in load_labels(root)["labels"]:
        raw = env.get(label["threshold_env"], "")
        if raw.strip():
            thresholds[label["id"]] = _threshold(raw, label["threshold_env"])

    policy = env.get("UNSURE_POLICY") or "ask"
    if policy not in UNSURE_POLICIES:
        raise ConfigError(f"UNSURE_POLICY={policy!r}: expected one of {UNSURE_POLICIES}")
    try:
        port = int(env.get("PORT") or 8101)
    except ValueError as exc:
        raise ConfigError("PORT is not a number") from exc
    arm_url = (env.get("ARM_URL") or "").rstrip("/")
    if gesture == "arm" and not arm_url:
        raise ConfigError("GESTURE=arm needs ARM_URL")
    return Settings(status, pi, camera, gesture, port, default_limit, thresholds, policy, arm_url)


if __name__ == "__main__":  # python -m pidog_recycling.config  (from src/): prints the settings, never a secret
    print(load_settings())
