"""Settings of the application: .env variables + the PIDOG_STATUS and LLM_STATUS flag files.

Rules (specs/spec.md section 6):
  - every setting comes from the environment (the .env file is sourced by the shell or by Docker);
  - an environment variable always wins over the defaults chosen from the flag;
  - the dog is only driven (GESTURE=dog) when the code runs ON the Pi AND the flag says "available";
  - the classes (kinds of waste) come from labels.json (catalogue); the bins (colour + one or several classes) from BINS in .env
    (or, the old way, LABELS + BIN_COLORS = one bin per class); BIN_YAWS, CONF_THRESHOLDS.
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


def _join(names: list, lang: str) -> str:
    """'a', 'a and b', 'a, b and c' (French: et)."""
    word = " et " if lang == "fr" else " and "
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + word + names[-1]


@dataclass(frozen=True)
class Bin:
    """One physical bin: a colour, one or several classes of waste, and where the head turns to reach it."""
    colour: str
    colour_fr: str
    colour_en: str
    hex: str
    yaw: float
    classes: tuple          # ids of the classes that go in this bin
    names_fr: tuple = ()
    names_en: tuple = ()

    @property
    def id(self) -> str:
        return self.colour

    @property
    def category(self) -> str:
        return _join(list(self.names_fr), "fr")

    @property
    def category_en(self) -> str:
        return _join(list(self.names_en), "en")

    def speech(self, lang: str = "fr") -> str:
        if lang == "en":
            return f"{self.colour_en.capitalize()} bin, {self.category_en}"
        return f"Bac {self.colour_fr}, {self.category}"


def parse_bins(text: str, cat: dict) -> list:
    """'blue=paper+cardboard,yellow=plastic+metal' -> [('blue', ['paper', 'cardboard']), ('yellow', ['plastic', 'metal'])].
    Bins are separated by a comma, the classes of a bin by a plus: no character the shell treats specially, so `. ./.env` keeps the line whole."""
    known = {x["id"] for x in cat["labels"]}
    out = []
    for item in (text or "").split(","):
        item = item.strip()
        if not item:
            continue
        colour, sep, classes = item.partition("=")
        colour = colour.strip()
        ids = [c.strip() for c in classes.split("+") if c.strip()]
        if not sep or not colour or not ids:
            raise ConfigError(f"BINS: {item!r} is not of the form colour=class+class")
        if colour not in cat["colours"]:
            raise ConfigError(f"BINS: colour {colour!r} unknown; known: {sorted(cat['colours'])}")
        unknown = [c for c in ids if c not in known]
        if unknown:
            raise ConfigError(f"BINS: unknown class(es) {unknown}; known: {sorted(known)}")
        out.append((colour, ids))
    return out


def build_bins_and_labels(env, yaw_limit: float, root: Path = ROOT, dog: bool = False) -> tuple:
    """(bins, labels): the bins from left to right and the active classes.

    BINS=blue=paper+cardboard,yellow=plastic+metal,white=glass  (a bin has a colour and one or several classes), or the old way
    LABELS (+ BIN_COLORS): one bin per class. Neither set: labels.json "default_bins". BIN_YAWS: colour=degrees (BINS) or class=degrees (LABELS).
    """
    cat = load_labels(root)
    by_id = {x["id"]: x for x in cat["labels"]}
    bins_text = (env.get("BINS") or "").strip()
    labels_text = (env.get("LABELS") or "").strip()
    if bins_text and (labels_text or (env.get("BIN_COLORS") or "").strip()):
        raise ConfigError("BINS replaces LABELS and BIN_COLORS: leave those two empty (the colour is written in BINS)")
    if labels_text:
        ids = cat["presets"][labels_text] if labels_text in cat["presets"] else [x.strip() for x in labels_text.split(",") if x.strip()]
        unknown = [i for i in ids if i not in by_id]
        if unknown:
            raise ConfigError(f"LABELS: unknown label(s) {unknown}; known: {sorted(by_id)} or a preset {sorted(cat['presets'])}")
        if len(set(ids)) != len(ids):
            raise ConfigError("LABELS: a label is listed twice")
        colours = _pairs(env.get("BIN_COLORS", ""), "BIN_COLORS")
        extra = [k for k in colours if k not in ids]
        if extra:
            raise ConfigError(f"BIN_COLORS: {extra} is not an active label")
        groups = []
        for label_id in ids:
            colour = colours.get(label_id, by_id[label_id]["colour"])
            if colour not in cat["colours"]:
                raise ConfigError(f"BIN_COLORS: colour {colour!r} unknown; known: {sorted(cat['colours'])}")
            groups.append((colour, [label_id]))
        yaw_keys = {c: lab for c, [lab] in groups}      # BIN_YAWS names a class in this mode
        name = "LABELS"
    else:
        groups = parse_bins(bins_text or cat["default_bins"], cat)
        yaw_keys = None
        name = "BINS"
    flat = [c for _, ids in groups for c in ids]
    if len(set(flat)) != len(flat):
        raise ConfigError(f"{name}: a class is in two bins")
    colours_used = [c for c, _ in groups]
    if len(set(colours_used)) != len(colours_used):
        dup = sorted({c for c in colours_used if colours_used.count(c) > 1})
        raise ConfigError(f"two bins have the same colour {dup}: choose another one")
    low, high = cat["min_labels"], cat["max_labels"]
    if not low <= len(groups) <= high:
        raise ConfigError(f"{name}: {len(groups)} bin(s), expected {low} to {high}")
    if dog and len(groups) > cat["max_labels_dog"]:
        raise ConfigError(f"{name}: {len(groups)} bins refused on the dog (at most {cat['max_labels_dog']}: the Student Guide asks for 3 to 6 categories)")
    yaws = _pairs(env.get("BIN_YAWS", ""), "BIN_YAWS")
    allowed = set(yaw_keys.values()) if yaw_keys else set(colours_used)
    extra = [k for k in yaws if k not in allowed]
    if extra:
        raise ConfigError(f"BIN_YAWS: {extra} is not an active " + ("label" if yaw_keys else "bin colour"))
    auto = auto_yaws(len(groups), yaw_limit, float(cat.get("bin_spacing_deg", 19)))
    bins, labels = [], []
    for i, (colour, ids) in enumerate(groups):
        key = ids[0] if yaw_keys else colour
        try:
            yaw = float(yaws[key]) if key in yaws else auto[i]
        except ValueError as exc:
            raise ConfigError(f"BIN_YAWS: {yaws[key]!r} is not a number") from exc
        if abs(yaw) > yaw_limit:
            raise ConfigError(f"yaw {yaw:g} of bin {colour} is outside PIDOG_HEAD_YAW_LIMIT={yaw_limit:g}")
        c = cat["colours"][colour]
        entries = [by_id[x] for x in ids]
        bins.append(Bin(colour, c["fr"], c["en"], c["hex"], yaw, tuple(ids), tuple(e["category"]["fr"] for e in entries),
                        tuple(e["category"]["en"] for e in entries)))
        for e in entries:
            labels.append(Label(e["id"], e["category"]["fr"], e["category"]["en"], colour, c["fr"], c["en"], c["hex"], yaw,
                                e.get("sources", {})))
    return tuple(bins), tuple(labels)


def build_labels(env, yaw_limit: float, root: Path = ROOT, dog: bool = False) -> tuple:
    """The active classes (what the classifier learns), bin by bin from left to right. Each carries the colour and yaw of its bin."""
    return build_bins_and_labels(env, yaw_limit, root, dog)[1]


def build_bins(env, yaw_limit: float, root: Path = ROOT, dog: bool = False) -> tuple:
    """The bins from left to right."""
    return build_bins_and_labels(env, yaw_limit, root, dog)[0]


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
    labels: tuple = ()          # active classes (Label objects), bin by bin from left to right
    bins: tuple = ()            # Bin objects, left to right
    fold_into: dict = field(default_factory=dict)  # class without bin -> class whose bin it uses
    llm_provider: str = "auto"
    demo: bool = False          # DEMO=1: demo day, only the school LLM server (teacher's rule of 2026-12-10)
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

    def bin_for(self, class_id: str):
        """The Bin of a class, or None = 'not sure'. A class that has no bin of its own goes with its fold_into class
        (no cardboard bin: cardboard goes with paper); any other class is not handled."""
        for b in self.bins:
            if class_id in b.classes:
                return b
        target = self.fold_into.get(class_id)
        if target:
            for b in self.bins:
                if target in b.classes:
                    return b
        return None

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
    bins, labels = build_bins_and_labels(env, yaw_limit, root, dog=(gesture == "dog" or camera == "dog"))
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
    demo_raw = (env.get("DEMO") or "0").strip()
    if demo_raw not in ("0", "1"):
        raise ConfigError(f"DEMO={demo_raw!r}: expected 0 or 1")
    demo = demo_raw == "1"
    if demo and provider != "school":
        raise ConfigError("DEMO=1 refused: demo day uses the school LLM server only, set LLM_PROVIDER=school")
    if demo and external_api_key(env):
        raise ConfigError("DEMO=1 refused: no external LLM on demo day, empty EXTERNAL_LLM_API_KEY")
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
        voice_format=voice_format, labels=labels, bins=bins, fold_into=dict(load_labels(root).get("fold_into", {})), llm_provider=provider, demo=demo, llm_status=read_llm_status(root),
        external_base_url=(env.get("EXTERNAL_LLM_BASE_URL") or "").rstrip("/"),
        external_model_fast=env.get("EXTERNAL_LLM_MODEL_FAST") or "",
        external_model_general=env.get("EXTERNAL_LLM_MODEL_GENERAL") or "",
        data_dir=str(Path(data_dir).expanduser()))


if __name__ == "__main__":  # python -m pidog_recycling.config  (from src/): prints the settings, never a secret
    print(load_settings())
