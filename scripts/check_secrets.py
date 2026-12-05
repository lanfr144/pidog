#!/usr/bin/env python3
"""Look for passwords, keys and tokens in the files that Git tracks (or would track). Values are never printed.

    python3 scripts/check_secrets.py              # tracked files + files not ignored
    python3 scripts/check_secrets.py --history    # also every past commit (slow on big repos)

Exit 0 = nothing found, 1 = something found.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_PREFIX = ("docs/teacher/",)           # the teacher's documents are not ours to change
SKIP_FILES = {"scripts/check_secrets.py", "tests/test_check_secrets.py", "scripts/check_env_sync.py"}
BINARY = {".png", ".jpg", ".jpeg", ".pdf", ".docx", ".zip", ".onnx", ".mp3", ".gif"}
# name = value, with a real-looking value (not empty, not a placeholder, not a $variable)
ASSIGN = re.compile(r"""\b([A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY)[A-Z0-9_]*)\s*[=:]\s*["']?([^\s"'#$<>{}()]{6,})""")
PLACEHOLDER = re.compile(r"(?i)^(changeme|example|your.*|xxx+|\.\.\.|none|null|false|true)$")
KEYS = re.compile(r"sk-[A-Za-z0-9_-]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}\.")


def scan_text(text: str) -> list[tuple[int, str]]:
    """Return (line number, name or kind) for each finding; never the value."""
    found = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in ASSIGN.finditer(line):
            if not PLACEHOLDER.match(m.group(2)):
                found.append((i, m.group(1)))
        if KEYS.search(line):
            found.append((i, "key-like value"))
    return found


def git_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def scan_files(files: list[str]) -> list[str]:
    report = []
    for f in files:
        if skipped(f):
            continue
        path = ROOT / f
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        report += [f"{f}:{n}: {what}" for n, what in scan_text(text)]
    return report


def skipped(path: str) -> bool:
    return path in SKIP_FILES or path.startswith(SKIP_PREFIX) or Path(path).suffix.lower() in BINARY


def scan_log(log: str) -> list[str]:
    """Findings in the added lines of `git log -p --format=@@%h` output: commit, file, name (never the value)."""
    report, commit, path = [], "?", ""
    for line in log.splitlines():
        if line.startswith("@@"):
            commit = line[2:]
        elif line.startswith("+++ "):
            path = line[4:].removeprefix("b/")
        elif line.startswith("+") and not skipped(path):
            report += [f"history {commit} {path}: {what}" for _, what in scan_text(line[1:])]
    return report


def scan_history() -> list[str]:
    log = subprocess.run(["git", "log", "--all", "-p", "--no-color", "--format=@@%h"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    return scan_log(log)


def main(argv: list[str]) -> int:
    try:
        report = scan_files(git_files())
        if "--history" in argv:
            report += scan_history()
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("not a Git repository (or git missing)")
        return 2
    for r in report:
        print(r)
    print(f"{len(report)} finding(s)." if report else "No password, key or token found in the files.")
    return 1 if report else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
