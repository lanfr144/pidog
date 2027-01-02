#!/usr/bin/env bash
# Monday tests, all in one place. Everything is READ-ONLY: nothing is installed, nothing moves.
#
#   ./scripts/monday.sh pc      tests that need no dog: .env, secrets, unit tests, prerequisites, LLM, TTS (wav / mp3), datasets
#   ./scripts/monday.sh dog     tests on the PiDog (needs PIDOG_STATUS=available): ssh, who uses it, versions, aplay / mpg123,
#                               microphone, sound-direction API, one camera photo and its size. NO movement.
#   ./scripts/monday.sh all     pc, then dog
#   ./scripts/monday.sh day1    day one WITHOUT interruption and WITHOUT movement: pc, dog (no Enter asked), speed of the model on the dog,
#                               copy of the application and ONE round with the dog camera (gesture simulated). Then, for the movement:
#                               ./todo_wsl.sh move-session   (one go, one sudo password, voice + head sweep + yaw of each bin + tilt + gestures)
#   ./scripts/monday.sh llm     school LLM reachable? then school-fast and school-general on the same photos as the local model (can be
#                               run from home on the school VPN, no dog needed); a second pass asks only the photos without answer
#   ./scripts/monday.sh algos   MobileNetV3-Small against the classic features + SVM (and the frozen CNN + SVM when torch is installed)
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
Day one in two commands:  ./scripts/monday.sh day1   (nothing moves)   then   ./todo_wsl.sh move-session   (head and tail only, ONE go)
On the school network or VPN only:  ./scripts/monday.sh llm      (no VPN needed for  ./scripts/monday.sh algos)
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

day1() {
  YES=1
  pc
  dog
  if [ "$(scripts/pidog_status.sh get)" = "available" ]; then
    run "D8 speed of the model on the dog (no movement)" bash ./todo_wsl.sh bench
    run "D8b school AI server seen from the dog (HTTP code only)" bash ./todo_wsl.sh school-net
    run "D9 copy the application (no .env), one round with the dog camera, gesture simulated" bash ./todo_wsl.sh app-once
    note "next: ./todo_wsl.sh move-session (owner next to the dog)"
  fi
}

llm() {  # no dog needed; the school server answers only on the school network or the school VPN
  run "L1 school LLM reachable" $PY scripts/check_llm.py --provider school
  if [ "$(scripts/llm_status.sh get)" != "available" ]; then
    echo "The school LLM is not reachable from here (LLM_STATUS is not available): connect to the school VPN and run again."
    RESULTS+=("SKIP  LLM series (school LLM not reachable)"); return
  fi
  local m out
  for m in school-fast school-general; do
    case "$m" in school-fast) out=docs/reports/llm_experiment.md ;; *) out=docs/reports/llm_experiment_general.md ;; esac
    for pass in 1 2; do   # pass 2 asks only the photos that have no answer yet (the server drops some calls)
      run "L2 $m, public validation photos (10 per class), pass $pass" $PY scripts/llm_classify.py --csv models/validation.csv --limit 10 --model "$m" --provider school --out "$out"
    done
    if [ -d test_photos ] && [ -n "$(ls -A test_photos 2>/dev/null)" ]; then
      for pass in 1 2; do
        run "L3 $m, own test photos of the dog camera, pass $pass" $PY scripts/llm_classify.py --folder test_photos --limit 0 --model "$m" --provider school --out "docs/reports/llm_dog_${m#school-}.md"
      done
    else
      note "no test_photos yet: the LLM series on the dog photos is for later"
    fi
  done
}

algos() {  # no dog needed
  local t=()
  [ -d test_photos ] && [ -n "$(ls -A test_photos 2>/dev/null)" ] && t=(--test-folder test_photos)
  # the frozen CNN needs torch + torchvision, and the SVMs need scikit-learn: use the project's virtual environment when it has them
  local apy=$PY
  if [ -x .venv313/bin/python ] && .venv313/bin/python -c "import torch, torchvision, sklearn, cv2" >/dev/null 2>&1; then apy=.venv313/bin/python; fi
  echo "python for the comparison: $apy  (needs torch, torchvision, scikit-learn, cv2 for the three candidates)"
  run "A1 classifiers compared on the same photos" $apy scripts/compare_algos.py "${t[@]}"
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
    day1) day1; summary ;;
    llm) llm; summary ;;
    algos) algos; summary ;;
    *) echo "usage: $0 pc | dog | all | day1 | llm | algos | list [--yes]"; exit 2 ;;
  esac
}
# everything printed (screen and log) goes through the filter: the values of .env (addresses, accounts, keys) become ${NAME}
main "$@" 2>&1 | $PY scripts/infra_guard.py --filter | tee -a "$LOG"
exit "${PIPESTATUS[0]}"
