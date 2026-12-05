"""Fabrique permettant de basculer automatiquement entre PiDog réel (RPi) et MockPidog (WSL)."""

from __future__ import annotations

import os
from typing import Any

from .mock_pidog import MockPidog
from .mock_vilib import MockVilib


def _should_use_mock(force_mock: bool | None) -> bool:
    if force_mock is not None:
        return force_mock
    env_val = os.environ.get("PIDOG_MOCK")
    if env_val is not None:
        return env_val.strip().lower() in ("1", "true", "yes", "on")
    return not is_raspberry_pi()


def is_raspberry_pi() -> bool:
    """Retourne True uniquement si l'environnement expose un device-tree Raspberry Pi."""
    model_path = "/proc/device-tree/model"
    if not os.path.isfile(model_path):
        return False
    try:
        with open(model_path, "r", encoding="utf-8", errors="ignore") as f:
            return "raspberry pi" in f.read().lower()
    except OSError:
        return False


def create_pidog(force_mock: bool | None = None, verbose: bool = True, **kwargs: Any) -> Any:
    """Instancie `pidog.Pidog` sur Raspberry Pi, ou `MockPidog` dans WSL / tests.

    Variables d'environnement supportées :
    - `PIDOG_MOCK=1` : force le mode simulation même sur Raspberry Pi.
    - `PIDOG_MOCK=0` : force le vrai `Pidog` (échoue si le matériel est absent).
    """
    if _should_use_mock(force_mock):
        return MockPidog(verbose=verbose, **kwargs)

    from pidog import Pidog  # Import tardif pour ne pas bloquer hors Raspberry Pi

    return Pidog(**kwargs)


def get_vilib(force_mock: bool | None = None, verbose: bool = True) -> Any:
    """Retourne la classe `vilib.Vilib` sur Raspberry Pi, ou `MockVilib` dans WSL / tests."""
    if _should_use_mock(force_mock):
        MockVilib.reset(verbose=verbose)
        return MockVilib

    from vilib import Vilib  # Import tardif (nécessite picamera2 sur Raspberry Pi)

    return Vilib
