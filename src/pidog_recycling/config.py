"""Settings of the application: .env variables + the PIDOG_STATUS and LLM_STATUS flag files.

Rules (specs/spec.md section 6):
  - every setting comes from the environment (the .env file is sourced by the shell or by Docker);
  - an environment variable always wins over the defaults chosen from the flag;
  - the dog is only driven (GESTURE=dog) when the code runs ON the Pi AND the flag says "available";
  - the labels (categories) come from labels.json (catalogue) and the .env variables LABELS, BIN_COLORS, BIN_YAWS, CONF_THRESHOLDS.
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
VOICE_FORMATS = ("wav", "mp3")
LLM_PROVIDERS = ("auto", "school", "external")
HARD_MAX_SPEED, HARD_MAX_YAW, HARD_MAX_PITCH = 60, 35.0, 20.0  # Student Guide safety rules: .env can only lower them


class ConfigError(ValueError):
    """A setting has an unusable value."""


def _read_flag(root: Path, name: str) -> str:
    """Return 'available' or 'unavailable'. A missing or unreadable file means unavailable."""
    try:
        value = (root / name).read_text(encoding="utf-8").strip().lower()
    except OSError:
        return "unavailable"
    return value if value in STATUS_VALUES else "unavailable"


def read_status(root: Path = ROOT) -> str:
    """PIDOG_STATUS: can the PiDog be reached by SSH right now? (no lock between the two students: they talk together)"""
    return _read_flag(root, "PIDOG_STATUS")


def read_llm_status(root: Path = ROOT) -> str:
    """LLM_STATUS: is the school LLM server reachable from here right now? (it sits behind the school firewall)"""
    return _read_flag(root, "LLM_STATUS")


def on_pi() -> bool:
    try:
        return "raspberry pi" in Path("/proc/device-tree/model").read_text(errors="ignore").lower()
    except OSError:
        return False


def load_labels(root: Path = ROOT) -> dict:
    """The catalogue (labels.json): every possible label, the presets, the colour names."""
    return json.loads((root / "labels.json").read_text(encoding="utf-8"))


def _pairs(text: str, name: str) -> dict:
    """Parse 'a=1, b=2' into {'a': '1', 'b': '2'}."""
    out = {}
    for item in (text or "").split(","):
        item = item.strip()
        if not item:
            continue
        key, sep, value = item.partition("=")
        if not sep or not key.strip() or not value.strip():
            raise ConfigError(f"{name}: {item!r} is not of the form id=value")
        out[key.strip()] = value.strip()
    return out


def auto_yaws(count: int, yaw_limit: float, spacing: float = 19.0) -> list:
    """Head angles (degrees, left to right) of `count` bins in a row, centred on the dog.

    Bins about 12 cm apart at 35 cm give about 19 degrees between two bins; with many bins the spacing shrinks so that
    the outer bins stay inside the head limit.
    """
    if count == 1:
        return [0.0]
    step = min(spacing, 2 * yaw_limit / (count - 1))
    return [round((i - (count - 1) / 2) * step, 1) for i in range(count)]


@dataclass(frozen=True)
class Label:
    """One bin: a category, the colour of its bin, and where the head turns to reach it."""
    id: str
    category: str      # French name
    category_en: str
    colour: str        # key of labels.json "colours"
    colour_fr: str
    colour_en: str
    hex: str           # colour used to draw the bin on the page
    yaw: float
    sources: dict = field(default_factory=dict)

    def speech(self, lang: str = "fr") -> str:
        if lang == "en":
            return f"{self.colour_en.capitalize()} bin, {self.category_en}"
        return f"Bac {self.colour_fr}, {self.category}"


def build_labels(env, yaw_limit: float, root: Path = ROOT, dog: bool = False) -> tuple:
    """Active labels, in the order of the bins from left to right, from LABELS / BIN_COLORS / BIN_YAWS."""
    cat = load_labels(root)
    by_id = {x["id"]: x for x in cat["labels"]}
    raw = (env.get("LABELS") or cat["default_labels"]).strip()
    ids = cat["presets"][raw] if raw in cat["presets"] else [x.strip() for x in raw.split(",") if x.strip()]
    unknown = [i for i in ids if i not in by_id]
    if unknown:
        raise ConfigError(f"LABELS: unknown label(s) {unknown}; known: {sorted(by_id)} or a preset {sorted(cat['presets'])}")
    if len(set(ids)) != len(ids):
        raise ConfigError("LABELS: a label is listed twice")
    low, high = cat["min_labels"], cat["max_labels"]
    if not low <= len(ids) <= high:
        raise ConfigError(f"LABELS: {len(ids)} label(s), expected {low} to {high}")
    if dog and len(ids) > cat["max_labels_dog"]:
        raise ConfigError(f"LABELS: {len(ids)} labels refused on the dog (at most {cat['max_labels_dog']}: the Student Guide asks for 3 to 6 categories)")
    colours = _pairs(env.get("BIN_COLORS", ""), "BIN_COLORS")
    yaws = _pairs(env.get("BIN_YAWS", ""), "BIN_YAWS")
    for name, given in (("BIN_COLORS", colours), ("BIN_YAWS", yaws)):
        extra = [k for k in given if k not in ids]
        if extra:
            raise ConfigError(f"{name}: {extra} is not an active label")
    auto = auto_yaws(len(ids), yaw_limit, float(cat.get("bin_spacing_deg", 19)))
    out = []
    for i, label_id in enumerate(ids):
        entry = by_id[label_id]
        colour = colours.get(label_id, entry["colour"])
        if colour not in cat["colours"]:
            raise ConfigError(f"BIN_COLORS: colour {colour!r} unknown; known: {sorted(cat['colours'])}")
        try:
            yaw = float(yaws[label_id]) if label_id in yaws else auto[i]
        except ValueError as exc:
            raise ConfigError(f"BIN_YAWS: {yaws[label_id]!r} is not a number") from exc
        if abs(yaw) > yaw_limit:
            raise ConfigError(f"yaw {yaw:g} of bin {label_id} is outside PIDOG_HEAD_YAW_LIMIT={yaw_limit:g}")
        c = cat["colours"][colour]
        out.append(Label(label_id, entry["category"]["fr"], entry["category"]["en"], colour, c["fr"], c["en"], c["hex"], yaw,
                         entry.get("sources", {})))
    used = [x.colour for x in out]
    if len(set(used)) != len(used):
        dup = sorted({c for c in used if used.count(c) > 1})
        raise ConfigError(f"two bins have the same colour {dup}: choose another one in BIN_COLORS")
    return tuple(out)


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
    max_speed: int = HARD_MAX_SPEED
    yaw_limit: float = HARD_MAX_YAW
    pitch_limit: float = HARD_MAX_PITCH
    school_base_url: str = ""  # real address only in .env
    model_fast: str = "school-fast"
    model_general: str = "school-general"
    model_tts: str = "school-tts"
    tts_voice: str = "male-french"
    voice_format: str = "wav"
    labels: tuple = ()          # active Label objects, left to right
    llm_provider: str = "auto"
    llm_status: str = "unavailable"   # flag file LLM_STATUS: is the school LLM reachable?
    external_base_url: str = ""
    external_model_fast: str = ""
    external_model_general: str = ""
    data_dir: str = ""

    def label_ids(self) -> list:
        return [x.id for x in self.labels]

    def llm_route(self, env=None) -> str:
        """Which LLM to call now: 'school', 'external' or 'none'."""
        return llm_route(self.llm_provider, self.llm_status, bool(self.school_base_url and school_api_key(env)),
                         bool(self.external_base_url and external_api_key(env)))

    def threshold_for(self, label_id: str) -> float:
        return self.thresholds.get(label_id, self.conf_threshold)


def _limit(env, name: str, hard: float) -> float:
    raw = (env.get(name) or "").strip()
    if not raw:
        return hard
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name}={raw!r} is not a number") from exc
    if not 0 < value <= hard:
        raise ConfigError(f"{name}={value:g} refused: must be above 0 and at most {hard:g} (safety rule)")
    return value


def school_api_key(env=None) -> str:
    """The only secret. Read it when a call is made; it is never stored in Settings and never printed."""
    return (os.environ if env is None else env).get("SCHOOL_API_KEY", "")


def external_api_key(env=None) -> str:
    """Secret of the external LLM (fallback when the school server is not reachable). Never stored, never printed."""
    return (os.environ if env is None else env).get("EXTERNAL_LLM_API_KEY", "")


def llm_route(provider: str, llm_status: str, school_configured: bool, external_configured: bool) -> str:
    if provider == "school":
        return "school" if school_configured else "none"
    if provider == "external":
        return "external" if external_configured else "none"
    if school_configured and llm_status == "available":
        return "school"
    return "external" if external_configured else "none"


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
    if camera == "dog" and not (pi and status == "available"):
        raise ConfigError("CAMERA=dog refused: it needs to run on the Pi and PIDOG_STATUS=available (another program may hold the camera)")

    default_limit = _threshold(env.get("CONF_THRESHOLD") or "0.80", "CONF_THRESHOLD")

    policy = env.get("UNSURE_POLICY") or "ask"
    if policy not in UNSURE_POLICIES:
        raise ConfigError(f"UNSURE_POLICY={policy!r}: expected one of {UNSURE_POLICIES}")
    try:
        port = int(env.get("PORT") or 8101)
    except ValueError as exc:
        raise ConfigError("PORT is not a number") from exc
    if not 1 <= port <= 65535:
        raise ConfigError(f"PORT={port} refused: expected 1 to 65535")
    arm_url = (env.get("ARM_URL") or "").rstrip("/")
    if gesture == "arm" and not arm_url:
        raise ConfigError("GESTURE=arm needs ARM_URL")
    max_speed_value = _limit(env, "PIDOG_MAX_SPEED", HARD_MAX_SPEED)
    if max_speed_value != int(max_speed_value):
        raise ConfigError(f"PIDOG_MAX_SPEED={max_speed_value:g} refused: expected a whole number from 1 to {HARD_MAX_SPEED}")
    max_speed = int(max_speed_value)
    yaw_limit = _limit(env, "PIDOG_HEAD_YAW_LIMIT", HARD_MAX_YAW)
    pitch_limit = _limit(env, "PIDOG_HEAD_PITCH_LIMIT", HARD_MAX_PITCH)
    labels = build_labels(env, yaw_limit, root, dog=(gesture == "dog" or camera == "dog"))
    if policy == "residual" and not {"residual", "misc_trash"} & {x.id for x in labels}:
        raise ConfigError("UNSURE_POLICY=residual needs an active label residual (or misc_trash) in LABELS")
    thresholds = {}
    for label_id, raw in _pairs(env.get("CONF_THRESHOLDS", ""), "CONF_THRESHOLDS").items():
        if label_id not in {x.id for x in labels}:
            raise ConfigError(f"CONF_THRESHOLDS: {label_id!r} is not an active label")
        thresholds[label_id] = _threshold(raw, f"CONF_THRESHOLDS[{label_id}]")
    voice_format = (env.get("VOICE_AUDIO_FORMAT") or "wav").lower()
    if voice_format not in VOICE_FORMATS:
        raise ConfigError(f"VOICE_AUDIO_FORMAT={voice_format!r}: expected one of {VOICE_FORMATS}")
    provider = (env.get("LLM_PROVIDER") or "auto").lower()
    if provider not in LLM_PROVIDERS:
        raise ConfigError(f"LLM_PROVIDER={provider!r}: expected one of {LLM_PROVIDERS}")
    data_dir = (env.get("DATA_DIR") or "~/pidog_data").strip()
    return Settings(
        status=status, on_pi=pi, camera=camera, gesture=gesture, port=port, conf_threshold=default_limit,
        thresholds=thresholds, unsure_policy=policy, arm_url=arm_url,
        max_speed=max_speed, yaw_limit=yaw_limit, pitch_limit=pitch_limit,
        school_base_url=(env.get("SCHOOL_BASE_URL") or Settings.school_base_url).rstrip("/"),
        model_fast=env.get("AI_MODEL_FAST") or Settings.model_fast,
        model_general=env.get("AI_MODEL_GENERAL") or Settings.model_general,
        model_tts=env.get("AI_MODEL_TTS") or Settings.model_tts,
        tts_voice=env.get("AI_TTS_VOICE") or Settings.tts_voice,
        voice_format=voice_format, labels=labels, llm_provider=provider, llm_status=read_llm_status(root),
        external_base_url=(env.get("EXTERNAL_LLM_BASE_URL") or "").rstrip("/"),
        external_model_fast=env.get("EXTERNAL_LLM_MODEL_FAST") or "",
        external_model_general=env.get("EXTERNAL_LLM_MODEL_GENERAL") or "",
        data_dir=str(Path(data_dir).expanduser()))


if __name__ == "__main__":  # python -m pidog_recycling.config  (from src/): prints the settings, never a secret
    print(load_settings())
