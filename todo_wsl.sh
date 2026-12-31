#!/usr/bin/env bash
# todo_wsl.sh - commands to run on the PC (WSL), from the repo root (~/pidog), WHEN THE PIDOG IS CONNECTED.
# It copies files to the dog, starts the steps of todo_pidog.sh over ssh, brings photos and logs back,
# and lists every question to answer while the dog is available.
#
# usage:  ./todo_wsl.sh help | questions | check | copy | readonly | audio [--record] | camera | hello-dry | hello-go
#                       | bench | fetch | app-copy | app-once | app-run | move-session | remote <step> | shell
#
# Rules: PIDOG_STATUS must be 'available' (echo available > PIDOG_STATUS; it only says the dog can be reached: there is no lock,
# the two students tell each other when they use the dog). Everything uses the variables of .env
# (sourced). No password in a command: ssh and scp use the key PIDOG_SSH_KEY. Read-only steps first; movement
# only with 'hello-go' (owner present, dog on the floor). Every step is also written to logs/dog_session_<date>.log.
# If you get "\r: command not found":  sed -i 's/\r$//' todo_wsl.sh todo_pidog.sh
set -uo pipefail
cd "$(dirname "$0")"
set -a; . ./.env; set +a
: "${PIDOG_HOST:?missing in .env}" "${PIDOG_SSH_USER:?missing in .env}" "${PIDOG_REMOTE_DIR:?missing in .env}" "${PIDOG_SSH_KEY:?missing in .env}"
# A '~' in PIDOG_REMOTE_DIR is expanded locally when .env is sourced: strip it to get a path relative to the Pi home.
R="${PIDOG_REMOTE_DIR#"$HOME"/}"; R="${R#\~/}"
TARGET="$PIDOG_SSH_USER@$PIDOG_HOST"
mkdir -p logs; LOG="logs/dog_session_$(date +%F).log"

hr()   { printf '\n=== %s ===\n' "$*"; }
need_available() {
  s=$(cat PIDOG_STATUS 2>/dev/null || echo unavailable)
  [ "$s" = "available" ] || { echo "PIDOG_STATUS is '$s': stop. (echo available > PIDOG_STATUS when the dog is free)"; exit 2; }
}
pi_ssh()  { ssh -i "$PIDOG_SSH_KEY" "$TARGET" "$@"; }
pi_scp()  { scp -i "$PIDOG_SSH_KEY" "$@"; }
remote()  { pi_ssh -t "cd '$R' && bash todo_pidog.sh $*"; }   # -t so that sudo can ask its password

step_check() {
  hr "check: flag, key, ssh, web page (read-only)"
  echo "PIDOG_STATUS: $(cat PIDOG_STATUS 2>/dev/null || echo missing)"
  [ -f "$PIDOG_SSH_KEY" ] && ls -l "$PIDOG_SSH_KEY" || echo "key file $PIDOG_SSH_KEY not found"
  if ssh -i "$PIDOG_SSH_KEY" -o BatchMode=yes -o ConnectTimeout=8 "$TARGET" 'echo "ssh OK on $(hostname)"; cd "'"$R"'" 2>/dev/null && echo "remote folder OK: $(pwd)" || echo "remote folder $R missing"'; then :; else echo "ssh FAILED (key not installed? dog off?). Do NOT type the password in a script: ssh-copy-id -i \"$PIDOG_SSH_KEY.pub\" \"$TARGET\""; fi
  if command -v curl >/dev/null; then echo "web page $PIDOG_BASE_URL -> HTTP $(curl -s -o /dev/null -m 5 -w '%{http_code}' "$PIDOG_BASE_URL" || echo no-answer)"; fi
}

model_dir() {  # spec 12: models/dog/ (may be trained with CRAB photos, ignored by Git) wins over models/ when it holds both files
  if [ -f models/dog/recycling.onnx ] && [ -f models/dog/classes.json ]; then echo models/dog; else echo models; fi
}

step_copy() {
  hr "copy: project files to the dog ($R)"
  pi_ssh "mkdir -p '$R/scripts' '$R/dog_photos' '$R/src/pidog_recycling' '$R/models' '$R/voice'"
  for f in todo_pidog.sh scripts/dog_parts.py scripts/dog_hello.py scripts/dog_head.py scripts/dog_gesture.py scripts/dog_sweep.py scripts/dog_say.py; do
    if [ -f "$f" ]; then pi_scp "$f" "$TARGET:$R/"; else echo "skip (not found): $f"; fi
  done
  pi_ssh "rm -f '$R/scripts/dog_head.py' '$R/scripts/dog_hello.py'"   # old copies (2026-12-10) create Pidog(): the legs would move. The good ones are in $R/
  [ -f scripts/check_prereqs.py ] && pi_scp scripts/check_prereqs.py "$TARGET:$R/scripts/" || echo "skip: scripts/check_prereqs.py"
  [ -f scripts/check_onnx.py ] && pi_scp scripts/check_onnx.py "$TARGET:$R/scripts/" || echo "skip: scripts/check_onnx.py"
  for f in __init__ imageprep metrics; do pi_scp "src/pidog_recycling/$f.py" "$TARGET:$R/src/pidog_recycling/"; done   # what check_onnx.py imports: no torch, no .env
  MD=$(model_dir); echo "model copied from $MD/"
  for f in $MD/recycling.onnx $MD/classes.json; do if [ -f "$f" ]; then pi_scp "$f" "$TARGET:$R/models/"; else echo "skip (not trained yet): $f"; fi; done
  if ls voice/* >/dev/null 2>&1; then pi_scp voice/* "$TARGET:$R/voice/"; else echo "skip: voice/ is empty (python3 scripts/make_voice.py)"; fi
  pi_ssh "ls -l '$R' '$R/scripts'"
  echo "(Never copy .env to the dog: it contains the school key and the ssh settings.)"
}

step_readonly() { step_copy; remote all-readonly; }

step_audio() {  # [READ-ONLY] "audio" lists the sound devices; "audio --record" also records 5 s (snap your fingers twice)
  step_copy >/dev/null
  remote audio
  if [ "${1:-}" = "--record" ]; then remote audio-record; fi
}

step_camera() {
  hr "camera: detected? then one photo, then bring it back to test_photos/dog_cam/"
  remote camera
  remote camera-photo
  mkdir -p test_photos/dog_cam
  pi_scp "$TARGET:$R/dog_photos/*.jpg" test_photos/dog_cam/ && ls -l test_photos/dog_cam | tail -5
  echo "Look at the photo: is it sharp? Colours OK? Camera height OK sitting vs lying? (write it in the report)"
}

step_bench()     { step_copy >/dev/null; remote bench; }
step_hello_dry() { step_copy; remote hello-dry; }
step_hello_go()  { need_available; step_copy; remote hello-go; }
step_move_session() {  # [MOVES head and tail, never the legs] day one: ONE ssh session, ONE typed go, ONE sudo password (spec 11, AC-24)
  need_available
  step_copy >/dev/null
  remote day1-move
  end_of_turn
}

step_fetch() {
  hr "fetch: logs and photos from the dog -> ./logs/dog and ./test_photos/dog_cam"
  mkdir -p logs/dog test_photos/dog_cam
  pi_scp -r "$TARGET:$R/logs/." logs/dog/ 2>/dev/null || echo "no logs on the dog yet"
  pi_scp "$TARGET:$R/dog_photos/*.jpg" test_photos/dog_cam/ 2>/dev/null || echo "no photos on the dog yet"
  pi_scp -r "$TARGET:$R/dog_photos/sweep_*" test_photos/dog_cam/ 2>/dev/null || echo "no sweep folder on the dog yet"
}

step_app_copy() {  # [copies files] the application (never .env) + dog.conf from the allowed names; $1 = sim (default) or dog
  need_available
  local gesture="${1:-sim}"
  hr "app-copy: application to the dog ($R), dog.conf with CAMERA=dog GESTURE=$gesture"
  python3 scripts/make_dog_env.py --env .env --out dog.conf --camera dog --gesture "$gesture" || return 1
  pi_ssh "mkdir -p '$R/src/pidog_recycling' '$R/models' '$R/voice' '$R/logs'" || return 1
  pi_scp app.py labels.json dog.conf scripts/dog_parts.py "$TARGET:$R/" || return 1
  pi_scp src/pidog_recycling/*.py "$TARGET:$R/src/pidog_recycling/" || return 1
  MD=$(model_dir); echo "model copied from $MD/"
  for f in $MD/recycling.onnx $MD/classes.json; do if [ -f "$f" ]; then pi_scp "$f" "$TARGET:$R/models/"; else echo "MISSING: $f"; return 1; fi; done
  if ls voice/* >/dev/null 2>&1; then pi_scp voice/* "$TARGET:$R/voice/"; else echo "MISSING: voice/ (python3 scripts/make_voice.py)"; return 1; fi
  [ -f PIDOG_STATUS ] && pi_scp PIDOG_STATUS "$TARGET:$R/"
  echo "(.env was not copied. dog.conf holds only the allowed names, see scripts/make_dog_env.py.)"
}

step_app_once() {  # [uses the camera, NOTHING MOVES] one round on the dog: its camera, GESTURE=sim
  need_available
  hr "app-once: who holds the camera?"
  remote procs
  step_app_copy sim || return 1
  hr "app-once: check, then one round with the dog camera and GESTURE=sim (nothing moves)"
  pi_ssh -t "cd '$R' && set -a && . ./dog.conf && set +a && python3 app.py --check && python3 app.py --once"
}

step_school_net() {  # [READ-ONLY] can the dog reach the school AI server? (Student Guide: check from the laptop AND from the Pi). Prints only an HTTP code, no key is sent
  need_available
  hr "school-net: HTTP code of the school server seen from the dog (401 = reachable, no key sent; 000 = not reachable: tell the teacher)"
  [ -n "${SCHOOL_BASE_URL:-}" ] || { echo "SCHOOL_BASE_URL is empty in .env: nothing to test"; return 1; }
  pi_ssh "curl -s -o /dev/null -w 'HTTP %{http_code}\n' --max-time 8 '${SCHOOL_BASE_URL%/}/models' || echo 'HTTP 000'"
}

end_of_turn() {  # Student Guide, "Run it on the dog" step 5 (spec 11, AC-23)
  echo "END OF TURN: Ctrl+C done. Look at the dog: is it lying down, head and tail centred? If not, lay it down by hand (motors still)."
  echo "Then write in the README what you tested today."
}

step_app_run() {  # [MOVES the head and the tail, never the legs] the application with GESTURE=dog, after the owner has typed go
  need_available
  echo "The head and the tail will move. Are YOU standing next to the dog (ssh or VPN alone is not enough), dog on the floor placed by hand, Buddy stopped, nothing in the way of the head?"
  read -r -p "Type go to continue: " answer
  [ "$answer" = "go" ] || { echo "cancelled: nothing was sent"; return 1; }
  remote procs
  step_app_copy dog || return 1
  echo "Page: $PIDOG_BASE_URL (port 8101 or 8102 as in PORT). Esc in this window or the page button = back to the start position. Ctrl+C stops."
  pi_ssh -t "cd '$R' && set -a && . ./dog.conf && set +a && python3 app.py"
  end_of_turn
}

step_deploy() { step_app_copy sim; }   # old name

step_questions() {
  cat <<'TXT'
QUESTIONS TO ANSWER WHILE THE DOG IS AVAILABLE (write each answer in the report and in the Taiga task)
 1. ssh with the key works? remote folder present?                                  -> ./todo_wsl.sh check
 2. Is Buddy (or another program) running and holding camera / motors / audio?      -> ./todo_wsl.sh remote procs
 3. Python, OS, temperature, free disk; Docker absent (expected)?                  -> ./todo_wsl.sh remote info
 4. Are onnxruntime, numpy, OpenCV, Flask installed on the Pi?                      -> ./todo_wsl.sh remote packages
 5. Is there a microphone? What is the 'sound direction' sensor API (two snaps)?    -> ./todo_wsl.sh audio --record ; ./todo_wsl.sh remote api
 6. How do we read battery voltage, ultrasonic distance, head angles (log)?         -> ./todo_wsl.sh remote api
 7. Is the camera detected? Is the photo sharp, colours OK? Sitting vs lying height? -> ./todo_wsl.sh camera
 8. Does the real run work? Did you HEAR the barks (sudo needed for speak())?       -> ./todo_wsl.sh hello-go
 9. Does scripts/check_prereqs.py pass on the Pi without Docker?                    -> ./todo_wsl.sh remote prereqs
10. Where exactly will the bins stand? Are all inside yaw -35..35 from the dog?     -> measure at the demo place
11. Does the dog sit up at the start and lie down at the end (start position)?      -> test when the reset code exists
12. Teacher's 3D-printed bins: 3 bins blue/yellow/white; delivery date, size?  -> ask the teacher (colours and classes per bin = BINS in .env)
    (live demo: Thursday 2027-01-07; holidays 2026-12-19 to 2027-01-03; is the dog reachable then?)
13. Which kinds of waste in which colour? Not needed to go on: it is the line BINS in .env (default blue paper+cardboard, white glass, yellow plastic+metal)
14. Company contact (photos and list of demo objects): has the sorting company answered?  -> REMIND THE OWNER
15. Demo date: Thursday 2027-01-07 (week 4 of the guide) - confirmed by the owner 2026-12-05; teacher agrees?  -> ask
16. Specs sent to the teacher before Thursday 2026-12-10 (guide deadline)?                -> owner
17. Port 8101 (first student) or 8102 (second)? Who is the partner?                       -> ask the teacher
18. Voice: does the school TTS give WAV, MP3 or both? aplay / mpg123 on the dog?           -> ./scripts/monday.sh pc ; ./todo_wsl.sh remote versions
19. Is the school LLM reachable from the classroom (LLM_STATUS)? The external one from home? -> ./scripts/llm_status.sh check ; python3 scripts/check_llm.py
20. Size of the dog camera photo: 640x480 or 640x640? Sharp enough at 35 cm?               -> ./todo_wsl.sh camera ; ./scripts/monday.sh dog
21. Does the dog reach the internet (pip, external LLM)? Which Python packages are missing? -> ./todo_wsl.sh remote versions
TXT
}

step_help() {
  sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
}

main() {
  case "${1:-help}" in
    help) step_help ;;
    questions) step_questions ;;
    *) need_available
       case "$1" in
         check) step_check ;; copy) step_copy ;; readonly) step_readonly ;;
         audio) step_audio "${2:-}" ;; sound) step_copy >/dev/null; remote sound-direction ;; camera) step_camera ;; hello-dry) step_hello_dry ;;
         bench) step_bench ;; hello-go) step_hello_go ;; move-session) step_move_session ;; school-net) step_school_net ;; fetch) step_fetch ;; deploy) step_deploy ;;
         app-copy) step_app_copy "${2:-sim}" ;; app-once) step_app_once ;; app-run) step_app_run ;;
         remote) shift; remote "$@" ;;
         shell) pi_ssh -t "cd '$R' && exec bash -l" ;;
         *) step_help ;;
       esac ;;
  esac
}
# Everything printed (screen and log) goes through scripts/infra_guard.py --filter: values of .env become ${NAME}.
# Not for "shell", "hello-go" and "move-session" (they need an interactive prompt, e.g. the sudo password).
case "${1:-help}" in
  shell|hello-go|move-session) main "$@" 2>&1 | tee -a "$LOG" ;;
  *) main "$@" 2>&1 | python3 "$(dirname "$0")/scripts/infra_guard.py" --filter | tee -a "$LOG" ;;
esac
exit "${PIPESTATUS[0]}"
