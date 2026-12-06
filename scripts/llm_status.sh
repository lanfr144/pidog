#!/usr/bin/env bash
# Read or set the LLM availability flag (file LLM_STATUS at the repo root, listed in .gitignore). Same idea as PIDOG_STATUS.
#   scripts/llm_status.sh get                 -> available | unavailable (missing file = unavailable)
#   scripts/llm_status.sh set available       -> by hand (the school LLM answers)
#   scripts/llm_status.sh check               -> tests the school server (scripts/check_llm.py) and writes the flag
# The school LLM is behind the school firewall: from home the flag is normally 'unavailable' and the external LLM
# (EXTERNAL_LLM_* in .env) is used when LLM_PROVIDER=auto.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FLAG="$ROOT/LLM_STATUS"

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
      available|unavailable) printf '%s\n' "$2" > "$FLAG"; echo "LLM_STATUS = $2" ;;
      *) echo "usage: $0 set available|unavailable" >&2; exit 2 ;;
    esac
    ;;
  check) exec /usr/bin/python3 "$ROOT/scripts/check_llm.py" --provider school ;;
  *) echo "usage: $0 get | set available|unavailable | check" >&2; exit 2 ;;
esac
