"""Tests de validation du déploiement (outils système, dépendances installées et matériel RPi)."""

from __future__ import annotations

import importlib
import importlib.metadata as metadata
import os
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from pidog_app import is_raspberry_pi

ROOT = Path(__file__).resolve().parents[1]
ON_RPI = is_raspberry_pi()


# ---------------------------------------------------------------------------
# 1. Structure du déploiement & outils système (WSL + Raspberry Pi)
# ---------------------------------------------------------------------------


def test_python_version_supported() -> None:
    assert sys.version_info >= (3, 10), f"Python >= 3.10 requis, trouvé {sys.version}"


@pytest.mark.parametrize("tool", ["git", "ssh", "rsync", "python3"])
def test_required_cli_tools_installed(tool: str) -> None:
    assert shutil.which(tool) is not None, f"Outil CLI manquant : {tool}"


@pytest.mark.parametrize(
    "rel_path",
    [
        ".gitignore",
        ".env.example",
        "pyproject.toml",
        "README.md",
        "src/pidog_app/__init__.py",
        "src/pidog_app/capabilities.py",
        "src/pidog_app/factory.py",
        "src/pidog_app/mock_pidog.py",
        "src/pidog_app/mock_vilib.py",
        "src/pidog_app/behaviors.py",
        "examples/demo_wsl.py",
        "scripts/check_deployment.py",
        "scripts/inspect_pidog.py",
    ],
)
def test_project_files_present(rel_path: str) -> None:
    assert (ROOT / rel_path).is_file(), f"Fichier manquant dans le déploiement : {rel_path}"


def test_gitignore_protects_env_secrets() -> None:
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".env" in gitignore
    assert "!.env.example" in gitignore


def test_dotenv_module_importable() -> None:
    mod = importlib.import_module("dotenv")
    assert hasattr(mod, "load_dotenv")


# ---------------------------------------------------------------------------
# 2. Dépendances cœur fonctionnelles (WSL + Raspberry Pi)
# ---------------------------------------------------------------------------


def test_numpy_and_opencv_functional() -> None:
    img = np.zeros((64, 64, 3), dtype=np.uint8)
    img[:, :, 2] = 255  # Rouge en BGR
    ok, encoded = cv2.imencode(".jpg", img)
    assert ok is True
    assert len(encoded) > 0


# ---------------------------------------------------------------------------
# 3. Bibliothèques installées dans le laboratoire (vision, web, voix, bus)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "module_name",
    [
        # Vision
        "PIL",
        "imutils",
        "pyzbar",
        "qrcode",
        # Web / GUI
        "flask",
        "pygame",
        # Voix / IA / Audio
        "vosk",
        "edge_tts",
        "onnxruntime",
        "pyaudio",
        "sounddevice",
        "sunfounder_voice_assistant",
        # Bas niveau GPIO / bus Python
        "gpiozero",
        "lgpio",
        "smbus2",
        "spidev",
        "serial",
    ],
)
def test_installed_lab_python_modules_importable(module_name: str) -> None:
    mod = importlib.import_module(module_name)
    assert mod is not None


@pytest.mark.parametrize(
    "dist_name",
    [
        "pidog",
        "robot_hat",
        "vilib",
        "sunfounder-voice-assistant",
        "piper-tts",
        "pytest",
    ],
)
def test_installed_distribution_metadata_present(dist_name: str) -> None:
    version = metadata.version(dist_name)
    assert version and len(version) > 0


# ---------------------------------------------------------------------------
# 4. Script autonome de diagnostic du déploiement
# ---------------------------------------------------------------------------


def test_check_deployment_script_succeeds() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "check_deployment.py")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"check_deployment.py a échoué:\n{result.stdout}\n{result.stderr}"
    assert "OK : Tous les prérequis obligatoires" in result.stdout


# ---------------------------------------------------------------------------
# 5. Vérifications matérielles (exécutées uniquement sur le Raspberry Pi)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not ON_RPI, reason="Interfaces matérielles vérifiées uniquement sur Raspberry Pi")
@pytest.mark.parametrize(
    "device_path",
    [
        "/proc/device-tree/model",
        "/dev/i2c-1",
        "/dev/spidev0.0",
        "/dev/gpiochip0",
    ],
)
def test_raspberry_pi_hardware_interfaces_present(device_path: str) -> None:
    assert os.path.exists(device_path), f"Interface matérielle absente sur le Pi : {device_path}"


@pytest.mark.skipif(not ON_RPI, reason="Imports matériels SunFounder vérifiés uniquement sur Raspberry Pi")
@pytest.mark.parametrize("module_name", ["smbus", "robot_hat", "pidog", "picamera2", "vilib"])
def test_raspberry_pi_sunfounder_modules_importable(module_name: str) -> None:
    mod = importlib.import_module(module_name)
    assert mod is not None


@pytest.mark.skipif(not ON_RPI, reason="CLI robot_hat vérifiée uniquement sur Raspberry Pi")
def test_robot_hat_cli_available() -> None:
    assert shutil.which("robot_hat") is not None
