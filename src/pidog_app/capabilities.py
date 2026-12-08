"""Interrogation dynamique des capacités réelles ou simulées du PiDog.

À utiliser au début de chaque exercice pour connaître exactement les actions,
capteurs, périphériques (caméra, micro, haut-parleur, LEDs) et limites de
sécurité disponibles avant d'envoyer des commandes au robot.
"""

from __future__ import annotations

import os
import shutil
from typing import Any

from .mock_pidog import VALID_ACTIONS, MockPidog
from .mock_vilib import MockVilib


def _read_int_env(name: str, default: int, hard: int | None = None) -> int:
    """Whole number of the environment variable; `hard` is the safety limit that .env can only lower (never raise)."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    if hard is not None and not 1 <= value <= hard:
        return default
    return value


def _discover_actions(dog: Any) -> dict[str, list[str]]:
    """Retourne les actions supportées par `dog`, regroupées par partie du corps."""
    grouped: dict[str, list[str]] = {"legs": [], "head": [], "tail": []}

    if hasattr(dog, "actions_dict"):
        actions_dict = dog.actions_dict
        for attr_name, attr_obj in type(actions_dict).__dict__.items():
            if attr_name.startswith("_") or not isinstance(attr_obj, property):
                continue
            try:
                _frames, part = actions_dict[attr_name]
            except Exception:
                part = VALID_ACTIONS.get(attr_name, "legs")
            grouped.setdefault(str(part), []).append(attr_name)
    else:
        for action_name, part in VALID_ACTIONS.items():
            grouped.setdefault(part, []).append(action_name)

    for part in grouped:
        grouped[part].sort()
    return grouped


def _detect_microphones() -> dict[str, Any]:
    """Détecte les entrées audio (microphones) visibles par Python (`sounddevice`)."""
    try:
        import sounddevice as sd

        inputs = [
            dev["name"]
            for dev in sd.query_devices()
            if int(dev.get("max_input_channels", 0)) > 0
        ]
        return {
            "available": len(inputs) > 0,
            "input_devices": inputs,
            "note": (
                "Micro détecté localement"
                if inputs
                else "Aucun micro ALSA local (en WSL, utiliser un fichier .wav, le micro navigateur ou school-stt)"
            ),
        }
    except Exception as exc:
        return {
            "available": False,
            "input_devices": [],
            "note": f"Détection micro indisponible ({type(exc).__name__})",
        }


def is_action_supported(dog: Any, action_name: str) -> bool:
    """Vérifie si une action donnée est reconnue par l'instance `dog`."""
    normalized = action_name.replace(" ", "_")
    actions = _discover_actions(dog)
    return any(normalized in names for names in actions.values())


def discover_capabilities(dog: Any, vilib: Any = None) -> dict[str, Any]:
    """Interroge `dog` (et optionnellement `vilib`) pour lister toutes ses capacités."""
    is_mock = isinstance(dog, MockPidog)
    actions_by_part = _discover_actions(dog)
    all_actions = sorted({name for names in actions_by_part.values() for name in names})

    max_speed = _read_int_env("PIDOG_MAX_SPEED", 60, 60)
    yaw_limit = _read_int_env("PIDOG_HEAD_YAW_LIMIT", 35, 35)
    pitch_limit = _read_int_env("PIDOG_HEAD_PITCH_LIMIT", 20, 20)

    rgb = getattr(dog, "rgb_strip", None)
    rgb_styles = list(getattr(rgb, "STYLES", [])) if rgb is not None else []
    rgb_colors = sorted(getattr(rgb, "COLORS", {}).keys()) if rgb is not None else []

    camera_backend = "none"
    camera_resolution = None
    camera_detectors: list[str] = []
    if vilib is not None:
        camera_backend = "MockVilib" if vilib is MockVilib else "vilib"
        camera_resolution = list(getattr(vilib, "camera_size", (640, 480)))
        for det_name, method_name in (
            ("color", "color_detect"),
            ("face", "face_detect_switch"),
            ("qrcode", "qrcode_detect_switch"),
            ("traffic_sign", "traffic_detect_switch"),
            ("hands", "hands_detect_switch"),
            ("pose", "pose_detect_switch"),
            ("take_photo", "take_photo"),
        ):
            if hasattr(vilib, method_name):
                camera_detectors.append(det_name)

    audio_players = [p for p in ("mpg123", "aplay") if shutil.which(p) is not None]

    return {
        "mode": "simulation" if is_mock else "hardware",
        "actions": {
            "by_part": actions_by_part,
            "all": all_actions,
            "count": len(all_actions),
        },
        "safety_limits": {
            "max_speed": max_speed,
            "head_yaw_range": [-yaw_limit, yaw_limit],
            "head_pitch_range": [-pitch_limit, pitch_limit],
        },
        "options": {
            "camera": {
                "available": vilib is not None,
                "backend": camera_backend,
                "resolution": camera_resolution,
                "detectors": camera_detectors,
            },
            "speaker": {
                "available": hasattr(dog, "speak"),
                "cli_players": audio_players,
                "recommended_mp3_player": "mpg123 -q <file.mp3>",
            },
            "microphone": _detect_microphones(),
            "ultrasonic": {
                "available": hasattr(dog, "read_distance"),
                "unit": "cm",
            },
            "dual_touch": {
                "available": hasattr(dog, "dual_touch"),
                "values": ["N", "L", "R", "LS", "RS"],
            },
            "sound_direction": {
                "available": hasattr(dog, "ears"),
                "range": "0..359 deg (-1 = aucun son)",
            },
            "imu": {
                "available": hasattr(dog, "accData") and hasattr(dog, "gyroData"),
                "fields": ["accData", "gyroData", "pitch", "roll"],
            },
            "rgb_strip": {
                "available": rgb is not None,
                "styles": rgb_styles,
                "colors": rgb_colors,
            },
            "battery": {
                "available": hasattr(dog, "get_battery_voltage"),
                "unit": "V",
            },
        },
    }


def format_capabilities_report(caps: dict[str, Any]) -> str:
    """Met en forme les capacités du PiDog en texte lisible."""
    lines: list[str] = []
    lines.append(f"=== Capacités PiDog (mode : {caps['mode']}) ===")

    limits = caps["safety_limits"]
    lines.append(
        f"Limites de sécurité : speed <= {limits['max_speed']}, "
        f"head yaw {limits['head_yaw_range']}, head pitch {limits['head_pitch_range']}"
    )

    lines.append(f"\nActions supportées ({caps['actions']['count']}) :")
    for part, names in caps["actions"]["by_part"].items():
        lines.append(f"  - {part:<5} : {', '.join(names)}")

    opts = caps["options"]
    lines.append("\nOptions & périphériques :")
    cam = opts["camera"]
    lines.append(
        f"  - Caméra          : {'OUI' if cam['available'] else 'NON'} "
        f"(backend={cam['backend']}, res={cam['resolution']}, détecteurs={', '.join(cam['detectors'])})"
    )
    spk = opts["speaker"]
    players = ", ".join(spk["cli_players"]) if spk["cli_players"] else "aucun CLI local"
    lines.append(
        f"  - Haut-parleur    : {'OUI' if spk['available'] else 'NON'} "
        f"(lecteurs CLI: {players} ; recommandé: {spk['recommended_mp3_player']})"
    )
    mic = opts["microphone"]
    lines.append(
        f"  - Microphone      : {'OUI' if mic['available'] else 'NON'} ({mic['note']})"
    )
    lines.append(
        f"  - Ultrason        : {'OUI' if opts['ultrasonic']['available'] else 'NON'} (cm)"
    )
    lines.append(
        f"  - Tactile double  : {'OUI' if opts['dual_touch']['available'] else 'NON'} "
        f"({', '.join(opts['dual_touch']['values'])})"
    )
    lines.append(
        f"  - Direction son   : {'OUI' if opts['sound_direction']['available'] else 'NON'} "
        f"({opts['sound_direction']['range']})"
    )
    lines.append(
        f"  - IMU (6 axes)    : {'OUI' if opts['imu']['available'] else 'NON'} "
        f"({', '.join(opts['imu']['fields'])})"
    )
    rgb = opts["rgb_strip"]
    lines.append(
        f"  - Bandeau LED RGB : {'OUI' if rgb['available'] else 'NON'} "
        f"(styles: {', '.join(rgb['styles'])} ; couleurs: {', '.join(rgb['colors'])})"
    )
    lines.append(
        f"  - Batterie        : {'OUI' if opts['battery']['available'] else 'NON'} (V)"
    )

    return "\n".join(lines)
