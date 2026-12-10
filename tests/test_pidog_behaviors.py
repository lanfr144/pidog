"""Tests unitaires exécutables hors-ligne dans WSL avec pytest."""

from __future__ import annotations

import pytest

from pidog_app import MockPidog, create_pidog
from pidog_app.behaviors import patrol_step, react_to_touch


@pytest.fixture
def dog() -> MockPidog:
    instance = MockPidog(verbose=False)
    yield instance
    instance.close()


def test_create_pidog_uses_mock_in_wsl(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PIDOG_MOCK", raising=False)
    instance = create_pidog(verbose=False)
    try:
        assert isinstance(instance, MockPidog)
    finally:
        instance.close()


def test_patrol_step_moves_forward_when_clear(dog: MockPidog) -> None:
    dog.set_simulated_distance(80.0)

    state = patrol_step(dog, safe_distance_cm=25.0)

    assert state == "forward"
    actions = [r.detail["action"] for r in dog.history if r.kind == "do_action"]
    assert actions == ["forward"]
    assert dog.rgb_strip.color == "green"


def test_patrol_step_avoids_close_obstacle(dog: MockPidog) -> None:
    dog.set_simulated_distance(15.0)

    state = patrol_step(dog, safe_distance_cm=25.0)

    assert state == "avoid"
    actions = [r.detail["action"] for r in dog.history if r.kind == "do_action"]
    assert actions == ["backward", "turn_right"]
    assert dog.rgb_strip.color == "yellow"
    speaks = [r.detail["name"] for r in dog.history if r.kind == "speak"]
    assert "angry" in speaks


def test_patrol_step_lies_down_on_low_battery(dog: MockPidog) -> None:
    dog.set_simulated_battery(6.1)

    state = patrol_step(dog)

    assert state == "low_battery"
    actions = [r.detail["action"] for r in dog.history if r.kind == "do_action"]
    assert actions == ["lie"]
    assert dog.rgb_strip.color == "red"


@pytest.mark.parametrize(
    ("touch_value", "expected_mood"),
    [
        ("N", "idle"),
        ("L", "curious"),
        ("R", "curious"),
        ("LS", "happy"),
        ("RS", "happy"),
    ],
)
def test_react_to_touch(dog: MockPidog, touch_value: str, expected_mood: str) -> None:
    dog.set_simulated_touch(touch_value)

    mood = react_to_touch(dog)

    assert mood == expected_mood


def test_unknown_action_raises_key_error(dog: MockPidog) -> None:
    with pytest.raises(KeyError):
        dog.do_action("fly_to_the_moon")


def test_sound_direction_simulation(dog: MockPidog) -> None:
    assert not dog.ears.isdetected()
    assert dog.ears.read() == -1

    dog.set_simulated_sound_direction(90)
    assert dog.ears.isdetected()
    assert dog.ears.read() == 90


def test_real_pidog_is_refused_while_a_leg_servo_is_burnt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PIDOG_LEGS_OK", raising=False)
    with pytest.raises(RuntimeError, match="refusé"):
        create_pidog(force_mock=False, verbose=False)
