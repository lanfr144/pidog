#!/usr/bin/env bash
# Read or set the PiDog availability flag (file PIDOG_STATUS at the repo root, listed in .gitignore).
#   scripts/pidog_status.sh get                     -> prints available | unavailable (missing file = unavailable)
#   scripts/pidog_status.sh set available           -> the owner says the dog may be used
#   scripts/pidog_status.sh set unavailable
# "available" allows read-only checks and tests; any movement still needs the owner's separate "go".
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLAG="$ROOT/PIDOG_STATUS"

case "${1:-}" in
  get)
    if [ -f "$FLAG" ]; then
      v="$(tr -d '[:space:]' < "$FLAG" | tr 'A-Z' 'a-z')"
      case "$v" in available|unavailable) echo "$v" ;; *) echo unavailable ;; esac
    else
      echo unavailable
    fi
    ;;
  set)
    case "${2:-}" in
      available|unavailable) printf '%s\n' "$2" > "$FLAG"; echo "PIDOG_STATUS = $2" ;;
      *) echo "usage: $0 set available|unavailable" >&2; exit 2 ;;
    esac
    ;;
  *) echo "usage: $0 get | set available|unavailable" >&2; exit 2 ;;
esac
