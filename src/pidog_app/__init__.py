"""Application et simulateur hors-ligne (WSL) pour SunFounder PiDog."""

from .capabilities import discover_capabilities, format_capabilities_report, is_action_supported
from .factory import create_pidog, get_vilib, is_raspberry_pi
from .mock_pidog import MockPidog
from .mock_vilib import MockVilib

__all__ = [
    "MockPidog",
    "MockVilib",
    "create_pidog",
    "discover_capabilities",
    "format_capabilities_report",
    "get_vilib",
    "is_action_supported",
    "is_raspberry_pi",
]
