#!/usr/bin/env bash
# todo_pidog.sh - commands to run ON THE PIDOG (the Raspberry Pi), from the project folder.
# Normally started from the PC by todo_wsl.sh:   ssh -t ... "cd $R && bash todo_pidog.sh <step>"
# Or by hand after:  ssh -i "$PIDOG_SSH_KEY" "$PIDOG_SSH_USER@$PIDOG_HOST"   then   cd ~/projects/lanfr144
#
# Rules (project rules):
#   - Only when the dog is available (PIDOG_STATUS = available on the PC) and the owner is present.
#   - Steps marked [READ-ONLY] change nothing and move nothing.
#   - Steps marked [MOVES] move the dog: owner present, dog on the floor, free space, hand ready.
#   - Speed never above 60; head yaw -35..35, pitch -20..20; legs never commanded (one servo burnt): head and tail only, head and tail centred at the end.
#   - No password in a command or a file. sudo asks for the password in the terminal: type it by hand.
#   - Nothing is installed here: if something is missing, write it in the report and ask the teacher.
# If you get "\r: command not found", the file has Windows line endings:  sed -i 's/\r$//' todo_pidog.sh
set -u
cd "$(dirname "$0")"
PY=/usr/bin/python3

hr()   { printf '\n=== %s ===\n' "$*"; }
have() { command -v "$1" >/dev/null 2>&1; }

step_info() {   # [READ-ONLY]
  hr "info: system"
  cat /proc/device-tree/model 2>/dev/null | tr -d '\0'; echo
  . /etc/os-release 2>/dev/null && echo "OS: $PRETTY_NAME"; uname -srm
  uptime; date; echo "user: $(id)"
  $PY --version; echo "python3 in PATH: $(command -v python3)"
  df -h / | tail -1; free -h | sed -n 1,2p
  if have vcgencmd; then vcgencmd measure_temp; vcgencmd get_throttled; fi
  echo "Docker on the Pi (must be absent): $(command -v docker || echo 'not installed (expected)')"
}

step_procs() {  # [READ-ONLY] who could be using the dog right now?
  hr "procs: programs that may hold the camera, motors or audio"
  ps aux | grep -E 'main\.py|app\.py|buddy|pidog|vilib|picamera|rpicam|libcamera' | grep -v grep || echo "none found"
  if have systemctl; then systemctl list-units --type=service --state=running 2>/dev/null | grep -i -E 'buddy|pidog' || echo "no buddy/pidog service running"; fi
  if have ss; then echo "--- listening ports (web pages of other programs?) ---"; ss -ltn 2>/dev/null | sed -n 1,12p; fi
}

step_packages() {  # [READ-ONLY]
  hr "packages for $PY"
  $PY -m pip list 2>/dev/null | grep -i -E 'robot|vilib|pidog|picamera|onnx|numpy|opencv|flask|pillow|smbus|lgpio|pygame|requests' || echo "pip list gave nothing"
  dpkg -l 2>/dev/null | grep -E 'python3-(smbus|lgpio|picamera2|numpy|opencv|flask)|mpg123|libzbar' | awk '{print $2, $3}' || true
  for m in onnxruntime cv2 numpy flask PIL; do
    $PY -c "import $m, sys; print('OK  ', '$m', getattr($m, '__version__', ''))" 2>&1 | tail -1
  done
  echo "(onnxruntime missing = to ask the teacher / network allowed? Do not install on your own.)"
}

step_versions() {  # [READ-ONLY] versions of the players and libraries (decides wav / mp3 and the Python set-up)
  hr "versions: audio players and libraries"
  for t in aplay mpg123 arecord ffplay sox; do
    if have "$t"; then echo "$t: $(command -v $t) -> $("$t" --version 2>&1 | head -1)"; else echo "$t: missing"; fi
  done
  for m in pidog robot_hat vilib picamera2 onnxruntime cv2 numpy flask PIL; do
    $PY - "$m" <<'PY'
import importlib, importlib.metadata as md, sys
m = sys.argv[1]
dist = {"cv2": "opencv-python", "PIL": "pillow", "robot_hat": "robot-hat", "flask": "Flask"}.get(m, m)
try:
    importlib.import_module(m)
    try: v = md.version(dist)
    except Exception: v = getattr(sys.modules.get(m), "__version__", "?")
    print(f"{m}: OK {v}")
except Exception as e:
    print(f"{m}: not importable ({type(e).__name__}: {str(e)[:70]})")
PY
  done
  echo "--- apt packages (audio, camera) ---"
  dpkg -l 2>/dev/null | awk '/alsa-utils|mpg123|libcamera|rpicam|python3-picamera2|libasound2/ {print $2, $3}' | head -12
  echo "--- network: can the dog reach the school LLM or the internet? (information only) ---"
  have curl && echo "internet (HTTP code, 000 = no): $(curl -s -o /dev/null -m 5 -w '%{http_code}' https://pypi.org || echo 000)" || echo "curl missing"
  echo "(Paste this output: it decides VOICE_AUDIO_FORMAT and what can be installed. Nothing is installed here.)"
}

step_audio() {  # [READ-ONLY]
  hr "audio: microphone / speaker"
  echo "--- /proc/asound/cards ---"; cat /proc/asound/cards 2>&1 || true
  echo "--- arecord -l (capture = microphone) ---"; arecord -l 2>&1 || true
  echo "--- aplay -l (playback) ---"; aplay -l 2>&1 || true
  echo "--- tools (command -v aplay mpg123) ---"; for t in mpg123 aplay arecord; do echo "$t: $(command -v $t || echo missing)"; done
  echo "--- bark sound files ---"; find "$HOME" -maxdepth 4 -name 'single_bark_1*' 2>/dev/null | head -3
}

step_audio_record() {  # [READ-ONLY, uses the microphone for 5 s] snap your fingers twice
  hr "audio-record: 5 seconds, snap your fingers twice, 1 s apart, about 30 cm from the dog"
  for c in 3 2 1; do echo "recording starts in $c ..."; sleep 1; done
  echo ">>> SNAP NOW (twice) <<<"
  f=$(mktemp /tmp/mic_test.XXXXXX.wav)
  if arecord -f S16_LE -r 16000 -c 1 -d 5 "$f" 2>&1; then
    $PY - "$f" <<'PY'
import sys, wave, array, statistics
w = wave.open(sys.argv[1]); a = array.array("h", w.readframes(w.getnframes())); n = 1600   # blocks of 100 ms at 16 kHz
blocks = [max(map(abs, a[i:i + n])) for i in range(0, len(a) - n + 1, n)] or [0]
floor = statistics.median(blocks); limit = max(3 * floor, floor + 300)
bursts, quiet = 0, 3
for b in blocks:
    if b > limit and quiet >= 3: bursts += 1
    quiet = 0 if b > limit else quiet + 1
top = sorted(sorted(enumerate(blocks), key=lambda x: -x[1])[:4])
print("samples:", len(a), "peak:", max(blocks), "(32767 = full scale)")
print("noise floor (median of the 100 ms blocks):", floor)
print("loudest blocks (time, peak):", ", ".join(f"{i / 10:.1f}s {p}" for i, p in top))
print(f"bursts above {limit:.0f}: {bursts}   (two snaps = 2; 0 or 1 = the microphone is too weak or too far)")
PY
  else
    echo "recording failed: no microphone, or the device is busy"
  fi
  rm -f "$f"
}

step_sound_direction() {  # [READ-ONLY] the sound-direction sensor of the dog; no motor, no sound
  hr "sound-direction: 10 s, snap your fingers twice, 1 s apart, about 30 cm from the dog"
  $PY - <<'PY'
import inspect, time
try:
    from pidog.sound_direction import SoundDirection
except Exception as e:
    print("import failed:", e); raise SystemExit(0)
for name in ("__init__", "read", "isdetected"):
    try: print(inspect.getsource(getattr(SoundDirection, name)).rstrip())
    except Exception as e: print(name, "source not readable:", e)
sd = None
try:
    sd = SoundDirection()
    if sd.isdetected():
        print("(an old detection was waiting: cleared, direction =", sd.read(), ")")
    for c in (3, 2, 1):
        print(f"listening starts in {c} ...", flush=True); time.sleep(1)
    print(">>> SNAP NOW (twice, 1 s apart) <<<", flush=True)
    t0, n = time.time(), 0
    while time.time() - t0 < 10:
        if sd.isdetected():
            n += 1; print(f"{time.time() - t0:4.1f}s detected, direction = {sd.read()}", flush=True)
        time.sleep(0.05)
    print("detections:", n, "(a few lines per snap are normal; 0 = nothing heard)")
except PermissionError as e:
    print("permission denied:", e, "-> may need sudo or the gpio/spi group")
except Exception as e:
    print("error:", type(e).__name__, e)
finally:
    try: sd and sd.close()
    except Exception: pass
PY
}

step_api() {  # [READ-ONLY] discover the library API without starting the hardware
  hr "api: where are the libraries and what do they offer?"
  for m in pidog robot_hat vilib; do
    $PY - "$m" <<'PY'
import importlib.util, sys, os
m = sys.argv[1]
s = importlib.util.find_spec(m)
print(m, "->", os.path.dirname(s.origin) if s and s.origin else "NOT FOUND")
PY
  done
  P=$($PY -c 'import importlib.util,os; s=importlib.util.find_spec("pidog"); print(os.path.dirname(s.origin) if s else "")' 2>/dev/null)
  H=$($PY -c 'import importlib.util,os; s=importlib.util.find_spec("robot_hat"); print(os.path.dirname(s.origin) if s else "")' 2>/dev/null)
  if [ -n "$P" ]; then
    echo "--- pidog: sound direction sensor (two finger snaps?) ---"; grep -n -E '^class |    def ' "$P/sound_direction.py" 2>/dev/null | head -20
    echo "--- pidog: who needs sudo for sound? ---"; grep -rn 'needs to be run with sudo' "$P" "$H" 2>/dev/null | head -3
    echo "--- pidog: public methods of Pidog (head, tail, actions) ---"; grep -n -E '^    def [a-z]' "$P/pidog.py" 2>/dev/null | head -50
  fi
  if [ -n "$H" ]; then
    echo "--- robot_hat: battery / voltage ---"; grep -rn -i -E 'def .*(battery|voltage)' "$H" 2>/dev/null | head -5
  fi
  echo "(Paste this output in the report: it decides how snaps, battery and log information are read.)"
}

step_camera() {  # [READ-ONLY] camera present? (does not take a photo)
  hr "camera: is it detected?"
  ls -l /dev/video* 2>/dev/null || echo "no /dev/video*"
  have vcgencmd && vcgencmd get_camera
  if have rpicam-hello; then rpicam-hello --list-cameras 2>&1 | head -12
  elif have libcamera-hello; then libcamera-hello --list-cameras 2>&1 | head -12
  else echo "neither rpicam-hello nor libcamera-hello found"; fi
}

step_camera_photo() {  # [READ-ONLY, uses the camera, no movement] one photo of what the dog sees now
  hr "camera-photo: one picture (objects only, never people)"
  mkdir -p dog_photos
  out="dog_photos/dog_cam_$(date +%Y%m%d_%H%M%S).jpg"
  if have rpicam-still; then rpicam-still --nopreview --width 640 --height 480 -t 1500 -o "$out" 2>&1 | tail -3
  elif have libcamera-still; then libcamera-still --nopreview --width 640 --height 480 -t 1500 -o "$out" 2>&1 | tail -3
  else echo "no rpicam-still/libcamera-still"; fi
  ls -l "$out" 2>/dev/null && echo "PHOTO=$out"
}

step_prereqs() {  # [READ-ONLY]
  hr "prereqs: scripts/check_prereqs.py (no Docker here)"
  if [ -f scripts/check_prereqs.py ]; then
    : "${CAMERA:=dog}"; : "${GESTURE:=dog}"; : "${PORT:=8101}"; : "${CONF_THRESHOLD:=0.80}"   # test defaults, not secrets
    export CAMERA GESTURE PORT CONF_THRESHOLD
    $PY scripts/check_prereqs.py
  else echo "scripts/check_prereqs.py not copied yet (todo_wsl.sh copy)"; fi
}

step_bench() {  # [READ-ONLY, no movement] CPU time of the classifier on the Pi (TG-75)
  hr "bench: time of models/recycling.onnx on this Pi (30 runs, no movement)"
  if [ -f scripts/check_onnx.py ] && [ -f models/recycling.onnx ]; then $PY scripts/check_onnx.py --repeat 30
  else echo "copy first: ./todo_wsl.sh copy (needs models/recycling.onnx from scripts/train.py)"; fi
}

step_hello_dry() {  # [READ-ONLY] simulation only
  hr "hello-dry: simulation of dog_hello.py (nothing moves)"
  f=./dog_hello.py; [ -f "$f" ] || f=scripts/dog_hello.py
  $PY "$f"
}

step_hello_go() {  # [MOVES]
  hr "hello-go: REAL movement of head and tail (tail x6, 3 barks); the legs are not commanded"
  echo "Are you standing next to the dog (ssh or VPN alone is not enough)? Dog on the floor, free space, hand ready? Type 'go' to continue:"
  read -r a; [ "$a" = "go" ] || { echo "cancelled"; return 1; }
  f=./dog_hello.py; [ -f "$f" ] || f=scripts/dog_hello.py
  # No sudo: the bark is played with mpg123, and the script never creates Pidog() (legs). If the servos say
  # "Permission denied" (I2C), stop and tell the project owner instead of adding sudo by guess.
  "$PY" "$f" --go
  echo "Questions: did you HEAR the barks? Did the tail wag? Did head and tail go back to the centre? (write the answers in the report)"
}

step_all_readonly() { step_info; step_procs; step_packages; step_versions; step_audio; step_api; step_camera; step_prereqs; }

step_later() {
  hr "later: tests that need code not written yet (sprints 2-3). Skeleton only."
  cat <<'TXT'
When the scripts exist, add the commands here (each one: dry run first, then --go):
  - centring test        : $PY centre_test.py        (task: centring story, DOG task "first centring")
  - reset test           : $PY reset_test.py         (Esc in the ssh session, then web button, then two snaps)
  - bin angle calibration: $PY calibrate_bins.py     (yaw per bin, within -35..35)
  - app on the dog       : CAMERA=dog GESTURE=dog $PY app.py   (then open $PIDOG_BASE_URL from the PC)
  - log check            : ls logs/ ; tail -n 3 logs/*.jsonl
TXT
}

usage() {
  cat <<'TXT'
usage: bash todo_pidog.sh <step>
 [READ-ONLY] info procs packages versions audio audio-record sound-direction api camera camera-photo prereqs bench hello-dry all-readonly later
 [MOVES]     hello-go
TXT
}

case "${1:-help}" in
  info) step_info ;; procs) step_procs ;; packages) step_packages ;; versions) step_versions ;; audio) step_audio ;;
  audio-record) step_audio_record ;; sound-direction) step_sound_direction ;; api) step_api ;; camera) step_camera ;; camera-photo) step_camera_photo ;;
  prereqs) step_prereqs ;; bench) step_bench ;; hello-dry) step_hello_dry ;; hello-go) step_hello_go ;;
  all-readonly) step_all_readonly ;; later) step_later ;;
  *) usage ;;
esac
