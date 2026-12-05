"""Exemples de comportements PiDog indépendants du matériel (testables dans WSL)."""

from __future__ import annotations

from typing import Any


def patrol_step(dog: Any, safe_distance_cm: float = 25.0) -> str:
    """Exécute un pas de patrouille avec évitement d'obstacle via le capteur ultrason.

    Retourne l'état choisi : `'avoid'`, `'forward'`, ou `'low_battery'`.
    """
    if dog.get_battery_voltage() < 6.5:
        dog.rgb_strip.set_mode("bark", "red", bps=2.0)
        dog.do_action("lie", step_count=1, speed=60)
        dog.wait_all_done()
        return "low_battery"

    distance = dog.read_distance()
    if 0 < distance < safe_distance_cm:
        dog.rgb_strip.set_mode("boom", "yellow", bps=2.0)
        dog.speak("angry")
        dog.do_action("backward", step_count=1, speed=50)
        dog.do_action("turn_right", step_count=2, speed=50)
        dog.wait_all_done()
        return "avoid"

    dog.rgb_strip.set_mode("breath", "green", bps=1.0)
    dog.do_action("forward", step_count=1, speed=50)
    dog.wait_all_done()
    return "forward"


def react_to_touch(dog: Any) -> str:
    """Réagit au capteur tactile double (`'N'`, `'L'`, `'R'`, `'LS'`, `'RS'`)."""
    touch = dog.dual_touch.read()
    if touch in ("LS", "RS"):
        dog.rgb_strip.set_mode("breath", "pink", bps=1.5)
        dog.do_action("wag_tail", step_count=3, speed=55)
        dog.speak("pant")
        dog.wait_all_done()
        return "happy"
    if touch in ("L", "R"):
        dog.rgb_strip.set_mode("listen", "cyan", bps=1.0)
        dog.head_move([[0, 0, 15]], speed=40)
        dog.wait_all_done()
        return "curious"
    return "idle"


def track_color_step(dog: Any, vilib: Any, deadzone_px: int = 40) -> str:
    """Oriente la tête du PiDog vers l'objet coloré détecté par `vilib`.

    Retourne `'left'`, `'right'`, `'centered'` ou `'not_found'`.
    """
    params = vilib.detect_obj_parameter
    if params.get("color_n", 0) <= 0:
        return "not_found"

    center_x = vilib.camera_width / 2
    offset = params.get("color_x", center_x) - center_x

    if offset < -deadzone_px:
        dog.head_move([[25, 0, 0]], speed=40)
        dog.wait_head_done()
        return "left"
    if offset > deadzone_px:
        dog.head_move([[-25, 0, 0]], speed=40)
        dog.wait_head_done()
        return "right"

    dog.head_move([[0, 0, 0]], speed=40)
    dog.wait_head_done()
    return "centered"
