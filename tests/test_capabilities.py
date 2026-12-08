"""Tests pour l'interrogation des capacités du PiDog avant chaque exercice."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from pidog_app import (
    MockPidog,
    MockVilib,
    discover_capabilities,
    format_capabilities_report,
    is_action_supported,
)

ROOT = Path(__file__).resolve().parents[1]


def test_discover_capabilities_lists_actions_and_options() -> None:
    dog = MockPidog(verbose=False)
    MockVilib.reset(verbose=False)
    try:
        caps = discover_capabilities(dog, MockVilib)
    finally:
        dog.close()

    assert caps["mode"] == "simulation"
    assert caps["actions"]["count"] >= 20
    assert "stand" in caps["actions"]["by_part"]["legs"]
    assert "wag_tail" in caps["actions"]["by_part"]["tail"]
    assert "tilting_head_left" in caps["actions"]["by_part"]["head"]

    assert caps["safety_limits"]["max_speed"] <= 60
    assert caps["safety_limits"]["head_yaw_range"] == [-35, 35]
    assert caps["safety_limits"]["head_pitch_range"] == [-20, 20]

    opts = caps["options"]
    assert opts["camera"]["available"] is True
    assert opts["speaker"]["available"] is True
    assert "available" in opts["microphone"]
    assert opts["ultrasonic"]["available"] is True
    assert opts["dual_touch"]["available"] is True
    assert opts["sound_direction"]["available"] is True
    assert opts["imu"]["available"] is True
    assert opts["rgb_strip"]["available"] is True
    assert opts["battery"]["available"] is True


def test_is_action_supported() -> None:
    dog = MockPidog(verbose=False)
    try:
        assert is_action_supported(dog, "stand") is True
        assert is_action_supported(dog, "turn left") is True
        assert is_action_supported(dog, "backflip_360") is False
    finally:
        dog.close()


def test_format_capabilities_report_contains_key_sections() -> None:
    dog = MockPidog(verbose=False)
    try:
        report = format_capabilities_report(discover_capabilities(dog, MockVilib))
    finally:
        dog.close()

    for keyword in ("Actions supportées", "Caméra", "Haut-parleur", "Microphone", "Limites de sécurité"):
        assert keyword in report


def test_inspect_pidog_cli_json_output() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "inspect_pidog.py"), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    payload = json.loads(result.stdout)
    assert payload["mode"] == "simulation"
    assert payload["actions"]["count"] >= 20


def test_environment_can_only_lower_the_safety_limits(monkeypatch) -> None:
    from pidog_app.capabilities import _read_int_env

    monkeypatch.setenv("PIDOG_MAX_SPEED", "40")
    assert _read_int_env("PIDOG_MAX_SPEED", 60, 60) == 40
    for bad in ("999", "0", "-3", "abc"):
        monkeypatch.setenv("PIDOG_MAX_SPEED", bad)
        assert _read_int_env("PIDOG_MAX_SPEED", 60, 60) == 60, bad
