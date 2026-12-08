#!/usr/bin/env python3
"""Keep the real addresses, accounts and secrets in .env only: they must never appear in a file that Git tracks.

Used by check_secrets.py (detects them) and export_taiga.py (replaces them before writing the export).
Values are never printed.

    python3 scripts/infra_guard.py --replace-file ~/replace.txt
        writes "value==>${NAME}" lines from your .env, for `git filter-repo --replace-text` (keep that file out of Git, then shred it)
    python3 scripts/infra_guard.py --scrub README.md docs/x.md
        replaces, in those files, every value of your .env by ${NAME} (and other private IPs by <private-ip>)
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
# variables whose VALUE (or the host part of a URL value) must stay out of Git
SENSITIVE = ["PIDOG_HOST", "PIDOG_SSH_USER", "PIDOG_BASE_URL", "SCHOOL_BASE_URL", "TAIGA_URL", "ARM_URL",
             "SCHOOL_API_KEY", "TAIGA_TOKEN", "EXTERNAL_LLM_API_KEY"]
URL_NAMES = {"PIDOG_BASE_URL", "SCHOOL_BASE_URL", "TAIGA_URL", "ARM_URL"}
PRIVATE_IP = re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})\b")
NAME = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


def read_env(path: Path) -> dict[str, str]:
    env: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = NAME.match(line)
            if m and not line.lstrip().startswith("#"):
                env[m.group(1)] = m.group(2).strip("'\"")
    return env


def sensitive_values(env: dict[str, str]) -> dict[str, list[str]]:
    """name -> literal strings to look for (the value, and the host of a URL). Short values are ignored."""
    out: dict[str, list[str]] = {}
    for name in SENSITIVE:
        value = (env.get(name) or "").strip()
        if len(value) < 4 or "$" in value:
            continue
        items = [value]
        if name in URL_NAMES:
            host = urlparse(value).hostname
            if host and len(host) >= 4:
                items.append(host)
        out[name] = sorted(set(items), key=len, reverse=True)
    return out


def find(text: str, values: dict[str, list[str]]) -> list[str]:
    """Names of the variables whose value appears in the text, plus 'private IP address'."""
    hits = [name for name, items in values.items() if any(i in text for i in items)]
    if PRIVATE_IP.search(text):
        hits.append("private IP address")
    return hits


def scrub(text: str, values: dict[str, list[str]]) -> str:
    """Replace each sensitive value by ${NAME} (longest first), and any other private IP by <private-ip>."""
    pairs = sorted(((i, n) for n, items in values.items() for i in items), key=lambda p: -len(p[0]))
    for item, name in pairs:
        text = text.replace(item, "${%s}" % name)
    return PRIVATE_IP.sub("<private-ip>", text)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--replace-file", help="write the replacement list for git filter-repo")
    ap.add_argument("--scrub", nargs="+", metavar="FILE", help="replace the values of .env by ${NAME} in these files, in place")
    ap.add_argument("--filter", action="store_true", help="read stdin, write it to stdout with every value of .env replaced by ${NAME} (line by line)")
    ap.add_argument("--env", default=str(ROOT / ".env"))
    args = ap.parse_args(argv)
    values = sensitive_values({**read_env(Path(args.env)), **{k: v for k, v in os.environ.items() if k in SENSITIVE and v}})
    if args.filter:
        for line in sys.stdin:
            sys.stdout.write(scrub(line, values))
            sys.stdout.flush()
        return 0
    if args.scrub:
        for name in args.scrub:
            path = Path(name)
            old = path.read_text(encoding="utf-8")
            new = scrub(old, values)
            if new != old:
                path.write_text(new, encoding="utf-8", newline="\n")
                print(f"scrubbed {name}")
        return 0
    if not args.replace_file:
        print(f"{sum(len(v) for v in values.values())} value(s) from {len(values)} variable(s) are watched (names: {', '.join(values) or 'none'}).")
        return 0
    lines = [f"{item}==>${{{name}}}" for name, items in values.items() for item in items]
    lines.append("regex:" + PRIVATE_IP.pattern + "==><private-ip>")
    Path(args.replace_file).write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(args.replace_file, 0o600)
    print(f"wrote {args.replace_file} ({len(lines)} rules, mode 600); keep it out of Git and shred it afterwards")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
