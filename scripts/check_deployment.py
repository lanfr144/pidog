#!/usr/bin/env python3
"""Script de vérification complète du laboratoire WSL et du déploiement Raspberry Pi.

Usage :
    # En WSL (mode laboratoire hors-ligne)
    python3 scripts/check_deployment.py

    # Sur le Raspberry Pi (vérifie aussi le matériel I2C/SPI/GPIO/caméra/SunFounder)
    ssh pidog "python3 ~/pidog/scripts/check_deployment.py"
"""

from __future__ import annotations

import importlib
import importlib.metadata as metadata
import os
import platform
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pidog_app import is_raspberry_pi  # noqa: E402


def check_cli(name: str) -> tuple[bool, str]:
    path = shutil.which(name)
    return (path is not None, path or "introuvable")


def check_import(module_name: str) -> tuple[bool, str]:
    try:
        mod = importlib.import_module(module_name)
        version = getattr(mod, "__version__", None)
        return True, f"OK{f' ({version})' if version else ''}"
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def check_dist(dist_name: str) -> tuple[bool, str]:
    try:
        ver = metadata.version(dist_name)
        return True, f"installé ({ver})"
    except metadata.PackageNotFoundError:
        return False, "non installé"


def print_section(title: str) -> None:
    print(f"\n=== {title} ===")


def report(label: str, ok: bool, detail: str, required: bool = True) -> bool:
    if ok:
        tag = "[ OK ]"
    elif required:
        tag = "[FAIL]"
    else:
        tag = "[WARN]"
    print(f"  {tag} {label:<30} {detail}")
    return ok or not required


def main() -> int:
    on_rpi = is_raspberry_pi()
    env_label = "Raspberry Pi (matériel réel)" if on_rpi else "WSL / PC (laboratoire simulation)"
    print(f"Environnement détecté : {env_label}")
    print(f"Système : {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Python  : {sys.version.split()[0]} ({sys.executable})")

    all_required_ok = True

    print_section("1. Prérequis Python & Outils CLI")
    py_ok = sys.version_info >= (3, 10)
    all_required_ok &= report("Python >= 3.10", py_ok, sys.version.split()[0], required=True)
    for tool in ("git", "ssh", "rsync", "curl", "pytest", "mpg123"):
        ok, detail = check_cli(tool)
        all_required_ok &= report(f"CLI {tool}", ok, detail, required=(tool in ("git", "ssh", "rsync")))

    ssh_cfg = Path.home() / ".ssh" / "config"
    report("~/.ssh/config", ssh_cfg.is_file(), str(ssh_cfg) if ssh_cfg.is_file() else "non configuré", required=False)
    env_file = ROOT / ".env"
    env_example = ROOT / ".env.example"
    all_required_ok &= report(".env.example", env_example.is_file(), str(env_example) if env_example.is_file() else "ABSENT", required=True)
    report(".env (local, ignoré Git)", env_file.is_file(), str(env_file) if env_file.is_file() else "non créé (cp .env.example .env)", required=False)

    print_section("2. Dépendances cœur du laboratoire")
    for mod in ("pidog_app", "numpy", "cv2", "dotenv"):
        ok, detail = check_import(mod)
        all_required_ok &= report(f"import {mod}", ok, detail, required=True)

    print_section("3. Vision, Web, IA & Audio/Voix (extras)")
    extras = (
        "PIL",
        "imutils",
        "pyzbar",
        "qrcode",
        "flask",
        "openai",
        "pygame",
        "vosk",
        "edge_tts",
        "onnxruntime",
        "pyaudio",
        "sounddevice",
        "sunfounder_voice_assistant",
    )
    for mod in extras:
        ok, detail = check_import(mod)
        report(f"import {mod}", ok, detail, required=False)

    print_section("4. Bibliothèques bas niveau & distributions SunFounder")
    for mod in ("gpiozero", "lgpio", "smbus2", "spidev", "serial"):
        ok, detail = check_import(mod)
        report(f"import {mod}", ok, detail, required=on_rpi)

    for dist in ("pidog", "robot_hat", "vilib", "sunfounder-voice-assistant"):
        ok, detail = check_dist(dist)
        report(f"package {dist}", ok, detail, required=on_rpi)

    print_section("5. Interfaces matérielles Raspberry Pi")
    hw_paths = (
        ("/proc/device-tree/model", "Device-tree RPi"),
        ("/dev/i2c-1", "Bus I2C (Robot HAT/IMU/RGB)"),
        ("/dev/spidev0.0", "Bus SPI (direction sonore)"),
        ("/dev/gpiochip0", "GPIO chip"),
    )
    for path, desc in hw_paths:
        exists = os.path.exists(path)
        detail = "présent" if exists else ("absent (normal en WSL)" if not on_rpi else "ABSENT")
        all_required_ok &= report(desc, exists, detail, required=on_rpi)

    if on_rpi:
        print_section("6. Imports matériels directs (Raspberry Pi)")
        for mod in ("smbus", "robot_hat", "pidog", "picamera2", "vilib"):
            ok, detail = check_import(mod)
            all_required_ok &= report(f"import {mod}", ok, detail, required=True)
        ok, detail = check_cli("robot_hat")
        all_required_ok &= report("CLI robot_hat", ok, detail, required=True)

    print("\n=== Résumé ===")
    if all_required_ok:
        print("OK : Tous les prérequis obligatoires pour cet environnement sont validés.")
        return 0
    print("ECHEC : Au moins un prérequis obligatoire manque ou est mal configuré.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
