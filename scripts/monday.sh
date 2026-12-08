#!/usr/bin/env bash
# Monday tests, all in one place. Everything is READ-ONLY: nothing is installed, nothing moves.
#
#   ./scripts/monday.sh pc      tests that need no dog: .env, secrets, unit tests, prerequisites, LLM, TTS (wav / mp3), datasets
#   ./scripts/monday.sh dog     tests on the PiDog (needs PIDOG_STATUS=available): ssh, who uses it, versions, aplay / mpg123,
#                               microphone, sound-direction API, one camera photo and its size. NO movement.
#   ./scripts/monday.sh all     pc, then dog
#   ./scripts/monday.sh list    the list of tests and what each one decides
#
# The dog part sends read-only commands to the PiDog (ssh with the key, ps, ls, one camera photo, 5 s of microphone):
# it shows the list, then waits for Enter (or use --yes). Movement is never started here: it needs its own "go"
# (./todo_wsl.sh hello-go). The output is also written to logs/monday_<date>.log: paste that file in the report.
set -uo pipefail
cd "$(dirname "$0")/.."
PY=/usr/bin/python3
mkdir -p logs
LOG="logs/monday_$(date +%F).log"
set +x +v
if [ -f .env ]; then set -a; . ./.env; set +a; fi
RESULTS=()
YES=0
for a in "$@"; do [ "$a" = "--yes" ] && YES=1; done

hr()  { printf '\n=== %s ===\n' "$*"; }
run() {  # run <name> <command...> : prints PASS / FAIL and remembers it
  local name="$1"; shift
  hr "$name"
  if "$@"; then RESULTS+=("PASS  $name"); else RESULTS+=("FAIL  $name"); fi
}
note() { RESULTS+=("INFO  $1"); }

list() {
cat <<'TXT'
PC (no dog needed)
  P1  .env has the same names as .env.example                   scripts/check_env_sync.py
  P2  no secret or school address in the tracked files            scripts/check_secrets.py
  P3  unit tests                                                  PYTHONPATH=src python3 -m unittest discover -s tests -t .
  P4  Python packages (flask, numpy, cv2, onnxruntime ...)        scripts/check_prereqs.py
  P5  school LLM reachable? external LLM reachable? vision?       scripts/check_llm.py   -> LLM_STATUS
  P6  school TTS: wav? mp3?  -> VOICE_AUDIO_FORMAT                scripts/check_tts.py
  P7  datasets: what is downloaded, what is missing               scripts/fetch_datasets.py --dry-run
Dog (needs PIDOG_STATUS=available, read-only, owner present)
  D0  why does the ssh connection fail? (read-only)               scripts/ssh_debug.sh
  D1  ssh with the key, remote folder, web page                   todo_wsl.sh check
  D5b sound-direction sensor, 10 s (snap your fingers twice)      todo_wsl.sh sound
  D1b copy todo_pidog.sh and the check scripts to the dog (no .env)  todo_wsl.sh copy
  D2  who holds the camera / motors / audio (Buddy?)              todo_wsl.sh remote procs
  D3  OS, Python, temperature, disk, throttling                   todo_wsl.sh remote info
  D4  versions: aplay, mpg123, pidog, robot_hat, vilib, picamera2, onnxruntime, cv2   todo_wsl.sh remote versions
  D5  microphone present? two finger snaps recorded               todo_wsl.sh audio --record
  D6  sound-direction / battery / ultrasonic API                  todo_wsl.sh remote api
  D7  camera detected, one photo, size 640x480 or 640x640?        todo_wsl.sh camera
  D8  does the dog reach the internet? (information only)         in D4
Not here (needs its own "go"): sound test with aplay / mpg123 (a sound is played), movement (todo_wsl.sh hello-go)
TXT
}

photo_size() {
  local f; f="$(ls -t test_photos/dog_cam/*.jpg 2>/dev/null | head -1)"
  [ -n "$f" ] || { echo "no photo found in test_photos/dog_cam/"; return 1; }
  $PY - "$f" <<'PYEOF'
import sys
f = sys.argv[1]
try:
    import cv2
    img = cv2.imread(f)
    h, w = img.shape[:2]
except Exception:
    from PIL import Image
    w, h = Image.open(f).size
print(f"{f}: {w} x {h}")
print("matches the CRAB camera format (640x480 or 640x640)" if (w, h) in ((640, 480), (640, 640)) else "other size: tell the company which size the dog really gives (or resize their photos)")
PYEOF
}

pc() {
  run "P1 env names in sync"        $PY scripts/check_env_sync.py
  run "P2 secrets and addresses"    $PY scripts/check_secrets.py
  run "P3 unit tests"               env PYTHONPATH=src $PY -m unittest discover -s tests -t .
  run "P4 prerequisites"            $PY scripts/check_prereqs.py
  run "P5 LLM (school + external)"  $PY scripts/check_llm.py
  run "P6 TTS wav / mp3"            $PY scripts/check_tts.py
  run "P7 datasets (dry run)"       $PY scripts/fetch_datasets.py --dry-run
  note "LLM_STATUS = $(scripts/llm_status.sh get)"
}

dog() {
  if [ "$(scripts/pidog_status.sh get)" != "available" ]; then
    echo "PIDOG_STATUS is not 'available': stop. When the dog is reachable and you are the one using it:  scripts/pidog_status.sh set available"
    RESULTS+=("SKIP  dog tests (PIDOG_STATUS is not available)"); return
  fi
  if [ ! -x ./todo_wsl.sh ] && [ ! -f ./todo_wsl.sh ]; then
    echo "todo_wsl.sh not found at the repo root: copy todo_wsl.sh and todo_pidog.sh there first."; RESULTS+=("FAIL  todo_wsl.sh missing"); return
  fi
  cat <<'TXT'

WARNING - commands will be sent to the PiDog (read-only, nothing moves):
  ssh with your key, ps / ls / dpkg, 5 s of microphone (snap your fingers twice when asked), one camera photo.
  Nothing is installed, nothing is played, no motor is started.
TXT
  if [ "$YES" != 1 ]; then echo "Press Enter to continue, Ctrl-C to stop."; read -r _; fi
  run "D1 ssh + web page"          bash ./todo_wsl.sh check
  run "D1b copy todo_pidog.sh to the dog" bash ./todo_wsl.sh copy
  run "D2 who uses the dog"        bash ./todo_wsl.sh remote procs
  run "D3 system"                  bash ./todo_wsl.sh remote info
  run "D4 versions (aplay, mpg123, libraries)" bash ./todo_wsl.sh remote versions
  run "D5 microphone"              bash ./todo_wsl.sh audio --record
  run "D5b sound-direction sensor (snap twice)" bash ./todo_wsl.sh sound
  run "D6 library API"             bash ./todo_wsl.sh remote api
  run "D7 camera + photo"          bash ./todo_wsl.sh camera
  run "D7b photo size"             photo_size
}

summary() {
  hr "SUMMARY"
  printf '%s\n' "${RESULTS[@]}"
  echo
  echo "Log: $LOG   (paste it in the report; it contains no key)"
  echo "To decide: VOICE_AUDIO_FORMAT (P6 + D4), is the school LLM reachable from here (P5), microphone (D5), photo size (D7b)."
}

main() {
  case "${1:-list}" in
    list|help) list ;;
    pc) pc; summary ;;
    dog) dog; summary ;;
    all) pc; dog; summary ;;
    *) echo "usage: $0 pc | dog | all | list [--yes]"; exit 2 ;;
  esac
}
# everything printed (screen and log) goes through the filter: the values of .env (addresses, accounts, keys) become ${NAME}
main "$@" 2>&1 | $PY scripts/infra_guard.py --filter | tee -a "$LOG"
exit "${PIPESTATUS[0]}"
