#!/usr/bin/env python3
"""Exemple exécutable dans WSL (en mode MockPidog) et sur Raspberry Pi (mode réel).

Exécution dans WSL :
    python3 examples/demo_wsl.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Permet l'exécution directe sans `pip install -e .`
ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pidog_app import MockPidog, MockVilib, create_pidog, get_vilib  # noqa: E402
from pidog_app.behaviors import patrol_step, react_to_touch, track_color_step  # noqa: E402


def main() -> None:
    dog = create_pidog(verbose=True)
    vilib = get_vilib(verbose=True)
    mode = "SIMULATION (MockPidog + MockVilib)" if isinstance(dog, MockPidog) else "MATÉRIEL RÉEL (Raspberry Pi)"
    print(f"=== Démarrage démo PiDog — mode : {mode} ===")

    vilib.camera_start(vflip=False, hflip=False)
    vilib.color_detect("red")

    try:
        dog.do_action("stand", step_count=1, speed=35)
        dog.wait_all_done()

        # 1. Voie libre
        if isinstance(dog, MockPidog):
            dog.set_simulated_distance(60.0)
        state = patrol_step(dog)
        print(f"-> État patrouille (60 cm) : {state}")

        # 2. Obstacle proche
        if isinstance(dog, MockPidog):
            dog.set_simulated_distance(12.0)
        state = patrol_step(dog)
        print(f"-> État patrouille (12 cm) : {state}")

        # 3. Caresse sur la tête (slide arrière -> avant)
        if isinstance(dog, MockPidog):
            dog.set_simulated_touch("LS")
        mood = react_to_touch(dog)
        print(f"-> Réaction tactile ('LS') : {mood}")

        # 4. Suivi visuel d'un objet rouge via Vilib / MockVilib
        if vilib is MockVilib:
            vilib.set_simulated_color(x=120, y=240, w=60, h=60, n=1)
        direction = track_color_step(dog, vilib)
        print(f"-> Suivi couleur rouge : {direction}")

        print(f"-> Tension batterie : {dog.get_battery_voltage()} V")
    finally:
        vilib.camera_close()
        dog.close()

    if isinstance(dog, MockPidog):
        print(f"=== Fin de la démo ({len(dog.history)} événements simulés enregistrés) ===")


if __name__ == "__main__":
    main()
