#!/usr/bin/env python3
"""Check that .env and .env.example have the same variable NAMES (values are never read or printed).

    python3 scripts/check_env_sync.py            # compares .env with .env.example
    python3 scripts/check_env_sync.py A B        # compares two other files

Exit 0 = in sync, 1 = names differ or a forbidden name (anything containing PASSWORD or PASSWD) is present, 2 = file missing.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAME = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=")


def names(path: Path) -> list[str]:
    return [m.group(1) for line in path.read_text(encoding="utf-8").splitlines() if (m := NAME.match(line))]


def compare(real: Path, example: Path) -> tuple[list[str], list[str], list[str]]:
    """Return (missing in .env, unknown in .env, forbidden names)."""
    a, b = set(names(real)), set(names(example))
    forbidden = sorted(n for n in a | b if "PASSWORD" in n.upper() or "PASSWD" in n.upper())
    return sorted(b - a), sorted(a - b), forbidden


def main(argv: list[str]) -> int:
    real = Path(argv[0]) if argv else ROOT / ".env"
    example = Path(argv[1]) if len(argv) > 1 else ROOT / ".env.example"
    for p in (real, example):
        if not p.is_file():
            print(f"missing file: {p}")
            return 2
    missing, unknown, forbidden = compare(real, example)
    for n in missing:
        print(f"missing in {real.name}: {n}   (copy the line from {example.name})")
    for n in unknown:
        print(f"not in {example.name}: {n}   (delete it from {real.name}, or add it to {example.name} with a harmless value)")
    for n in forbidden:
        print(f"forbidden name: {n}   (no password variable: SSH uses a key)")
    if missing or unknown or forbidden:
        return 1
    print(f"{real.name} and {example.name} are in sync ({len(names(example))} names, no password).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
