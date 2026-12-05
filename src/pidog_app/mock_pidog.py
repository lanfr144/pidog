"""Simulation fidèle de l'API SunFounder PiDog (v1.4.0) pour développer et tester dans WSL."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


VALID_ACTIONS: dict[str, str] = {
    # Legs
    "stand": "legs",
    "sit": "legs",
    "lie": "legs",
    "lie_with_hands_out": "legs",
    "forward": "legs",
    "backward": "legs",
    "turn_left": "legs",
    "turn_right": "legs",
    "trot": "legs",
    "stretch": "legs",
    "push_up": "legs",
    "doze_off": "legs",
    "half_sit": "legs",
    # Head
    "nod_lethargy": "head",
    "shake_head": "head",
    "tilting_head_left": "head",
    "tilting_head_right": "head",
    "tilting_head": "head",
    "head_bark": "head",
    "head_up_down": "head",
    # Tail
    "wag_tail": "tail",
}


@dataclass
class ActionRecord:
    """Enregistrement d'une commande exécutée par MockPidog."""

    kind: str
    detail: dict[str, Any] = field(default_factory=dict)


class MockRGBStrip:
    """Mock du bandeau LED RGB (pidog.rgb_strip.RGBStrip)."""

    COLORS: dict[str, list[int]] = {
        "white": [255, 255, 255],
        "black": [0, 0, 0],
        "red": [255, 0, 0],
        "yellow": [255, 225, 0],
        "green": [0, 255, 0],
        "blue": [0, 0, 255],
        "cyan": [0, 255, 255],
        "magenta": [255, 0, 255],
        "pink": [255, 100, 100],
    }
    STYLES: list[str] = [
        "monochromatic",
        "breath",
        "boom",
        "bark",
        "speak",
        "listen",
    ]

    def __init__(self, parent: MockPidog) -> None:
        self._parent = parent
        self.style: str | None = "breath"
        self.color: str | list[int] = "black"
        self.bps: float = 1.0
        self.brightness: float = 1.0

    def set_mode(
        self,
        style: str = "breath",
        color: str | list[int] = "black",
        bps: float = 1.0,
        brightness: float = 1.0,
    ) -> None:
        if style not in self.STYLES:
            raise ValueError(f"Style RGB inconnu: {style!r} (attendus: {self.STYLES})")
        self.style = style
        self.color = color
        self.bps = bps
        self.brightness = brightness
        self._parent._record(
            "rgb",
            style=style,
            color=color,
            bps=bps,
            brightness=brightness,
        )

    def close(self) -> None:
        self.style = None
        self.color = "black"
        self._parent._record("rgb_close")


class MockDualTouch:
    """Mock du capteur tactile double (valeurs: 'N', 'L', 'R', 'LS', 'RS')."""

    VALID_VALUES = ("N", "L", "R", "LS", "RS")

    def __init__(self) -> None:
        self._value: str = "N"

    def set_simulated_touch(self, value: str) -> None:
        if value not in self.VALID_VALUES:
            raise ValueError(f"Valeur tactile invalide: {value!r} (attendues: {self.VALID_VALUES})")
        self._value = value

    def read(self) -> str:
        return self._value

    def close(self) -> None:
        self._value = "N"


class MockSoundDirection:
    """Mock du capteur de direction sonore (angle 0-359 ou -1)."""

    def __init__(self) -> None:
        self._direction: int = -1

    def set_simulated_direction(self, angle: int | None) -> None:
        if angle is None or angle < 0:
            self._direction = -1
        else:
            self._direction = int(angle) % 360

    def isdetected(self) -> bool:
        return self._direction >= 0

    def read(self) -> int:
        return self._direction


class MockUltrasonic:
    """Mock du capteur ultrason (distance en cm)."""

    def __init__(self, distance_cm: float = 50.0) -> None:
        self._distance_cm: float = float(distance_cm)

    def set_simulated_distance(self, distance_cm: float) -> None:
        self._distance_cm = float(distance_cm)

    def read(self) -> float:
        return round(self._distance_cm, 2)


class MockPidog:
    """Drop-in mock de `pidog.Pidog` utilisable sans matériel Raspberry Pi (WSL / CI)."""

    HEAD_PITCH_OFFSET = 45
    DEFAULT_LEGS_PINS = [2, 3, 7, 8, 0, 1, 10, 11]
    DEFAULT_HEAD_PINS = [4, 6, 5]
    DEFAULT_TAIL_PIN = [9]

    def __init__(
        self,
        leg_pins: list[int] | None = None,
        head_pins: list[int] | None = None,
        tail_pin: list[int] | None = None,
        leg_init_angles: list[float] | None = None,
        head_init_angles: list[float] | None = None,
        tail_init_angle: list[float] | None = None,
        verbose: bool = True,
    ) -> None:
        self.verbose = verbose
        self.history: list[ActionRecord] = []

        self.leg_pins = leg_pins or list(self.DEFAULT_LEGS_PINS)
        self.head_pins = head_pins or list(self.DEFAULT_HEAD_PINS)
        self.tail_pin = tail_pin or list(self.DEFAULT_TAIL_PIN)

        self.leg_current_angles: list[float] = list(
            leg_init_angles if leg_init_angles is not None else [45, -45, -45, 45, 45, -45, -45, 45]
        )
        self.head_current_angles: list[float] = list(
            head_init_angles if head_init_angles is not None else [0, 0, self.HEAD_PITCH_OFFSET]
        )
        self.tail_current_angles: list[float] = list(
            tail_init_angle if tail_init_angle is not None else [0]
        )

        self.legs_action_buffer: list[list[float]] = []
        self.head_action_buffer: list[list[float]] = []
        self.tail_action_buffer: list[list[float]] = []

        self.legs_speed = 90
        self.head_speed = 90
        self.tail_speed = 90

        # Capteurs simulés
        self.rgb_strip = MockRGBStrip(self)
        self.dual_touch = MockDualTouch()
        self.ears = MockSoundDirection()
        self.ultrasonic = MockUltrasonic(distance_cm=50.0)
        self.accData: list[float] = [0.0, 0.0, 16384.0]
        self.gyroData: list[float] = [0.0, 0.0, 0.0]
        self.pitch: float = 0.0
        self.roll: float = 0.0
        self._battery_voltage: float = 7.8
        self.is_closed: bool = False

        self._record("init")

    def _record(self, kind: str, **detail: Any) -> None:
        self.history.append(ActionRecord(kind=kind, detail=detail))
        if self.verbose:
            details_str = ", ".join(f"{k}={v!r}" for k, v in detail.items())
            print(f"[MockPidog] {kind}({details_str})")

    # --- Helpers de simulation pour les tests / démos ---

    def set_simulated_distance(self, distance_cm: float) -> None:
        self.ultrasonic.set_simulated_distance(distance_cm)

    def set_simulated_touch(self, value: str) -> None:
        self.dual_touch.set_simulated_touch(value)

    def set_simulated_sound_direction(self, angle: int | None) -> None:
        self.ears.set_simulated_direction(angle)

    def set_simulated_battery(self, voltage: float) -> None:
        self._battery_voltage = float(voltage)

    # --- API compatible avec pidog.Pidog ---

    def read_distance(self) -> float:
        return self.ultrasonic.read()

    def get_battery_voltage(self) -> float:
        return round(self._battery_voltage, 2)

    def do_action(
        self,
        action_name: str,
        step_count: int = 1,
        speed: int = 50,
        pitch_comp: float = 0,
    ) -> None:
        normalized = action_name.replace(" ", "_")
        if normalized not in VALID_ACTIONS:
            raise KeyError(f"Action PiDog inconnue: {action_name!r}")
        part = VALID_ACTIONS[normalized]
        self._record(
            "do_action",
            action=normalized,
            part=part,
            step_count=step_count,
            speed=speed,
            pitch_comp=pitch_comp,
        )

    def legs_move(
        self,
        target_angles: list[list[float]],
        immediately: bool = True,
        speed: int = 50,
    ) -> None:
        self.legs_speed = speed
        if target_angles:
            self.leg_current_angles = list(target_angles[-1])
        self._record("legs_move", frames=len(target_angles), immediately=immediately, speed=speed)

    def head_move(
        self,
        target_yrps: list[list[float]],
        roll_comp: float = 0,
        pitch_comp: float = 0,
        immediately: bool = True,
        speed: int = 50,
    ) -> None:
        self.head_speed = speed
        if target_yrps:
            self.head_current_angles = list(target_yrps[-1])
        self._record(
            "head_move",
            target_yrps=target_yrps,
            roll_comp=roll_comp,
            pitch_comp=pitch_comp,
            immediately=immediately,
            speed=speed,
        )

    def head_move_raw(
        self,
        target_angles: list[list[float]],
        immediately: bool = True,
        speed: int = 50,
    ) -> None:
        self.head_speed = speed
        if target_angles:
            self.head_current_angles = list(target_angles[-1])
        self._record("head_move_raw", target_angles=target_angles, immediately=immediately, speed=speed)

    def tail_move(
        self,
        target_angles: list[list[float]],
        immediately: bool = True,
        speed: int = 50,
    ) -> None:
        self.tail_speed = speed
        if target_angles:
            self.tail_current_angles = list(target_angles[-1])
        self._record("tail_move", target_angles=target_angles, immediately=immediately, speed=speed)

    def legs_stop(self) -> None:
        self.legs_action_buffer.clear()
        self._record("legs_stop")

    def head_stop(self) -> None:
        self.head_action_buffer.clear()
        self._record("head_stop")

    def tail_stop(self) -> None:
        self.tail_action_buffer.clear()
        self._record("tail_stop")

    def body_stop(self) -> None:
        self.legs_stop()
        self.head_stop()
        self.tail_stop()

    def stop_and_lie(self, speed: int = 85) -> None:
        self.body_stop()
        self.do_action("lie", step_count=1, speed=speed)

    def speak(self, name: str, volume: int = 100) -> bool:
        self._record("speak", name=name, volume=volume)
        return True

    def speak_block(self, name: str, volume: int = 100) -> bool:
        self._record("speak_block", name=name, volume=volume)
        return True

    def is_legs_done(self) -> bool:
        return len(self.legs_action_buffer) == 0

    def is_head_done(self) -> bool:
        return len(self.head_action_buffer) == 0

    def is_tail_done(self) -> bool:
        return len(self.tail_action_buffer) == 0

    def is_all_done(self) -> bool:
        return self.is_legs_done() and self.is_head_done() and self.is_tail_done()

    def wait_legs_done(self) -> None:
        return None

    def wait_head_done(self) -> None:
        return None

    def wait_tail_done(self) -> None:
        return None

    def wait_all_done(self) -> None:
        return None

    def close(self) -> None:
        if not self.is_closed:
            self.stop_and_lie()
            self.dual_touch.close()
            self.rgb_strip.close()
            self.is_closed = True
            self._record("close")
