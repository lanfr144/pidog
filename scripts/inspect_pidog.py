#!/usr/bin/env python3
"""Interroge le PiDog (réel ou MockPidog) pour lister ses actions et options disponibles.

À lancer avant chaque exercice afin de ne jamais envoyer une commande non supportée :
    python3 scripts/inspect_pidog.py
    python3 scripts/inspect_pidog.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pidog_app import (  # noqa: E402
    create_pidog,
    discover_capabilities,
    format_capabilities_report,
    get_vilib,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Liste les actions et options disponibles du PiDog.")
    parser.add_argument("--json", action="store_true", help="Affiche la sortie au format JSON.")
    args = parser.parse_args()

    dog = create_pidog(verbose=False)
    vilib = get_vilib(verbose=False)
    try:
        caps = discover_capabilities(dog, vilib)
    finally:
        dog.close()

    if args.json:
        print(json.dumps(caps, indent=2, ensure_ascii=False))
    else:
        print(format_capabilities_report(caps))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
