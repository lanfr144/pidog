# Dog environment (TG-16 to TG-21, TG-159)

Status: read-only checks run on 2026-12-10 at 15:02 (`todo_wsl.sh check`, `copy`, `readonly`; owner at the PC). Done: TG-16, TG-19, TG-166.
TG-159 done on 2026-12-11 (head, tail and voice, no leg command). TG-17 and TG-18 were closed by the owner. All steps are read-only except where marked MOVES.

Rule: before any command to the dog, check `PIDOG_STATUS` (the dog can be reached; there is no common lock, the two students tell each other when they use it); no movement without the owner's explicit "go". The read-only tests of Monday are in `scripts/monday.sh` (`docs/monday.md`).
The Pi is a Raspberry Pi 5 with no Docker and no GPU: system Python + a venv with `--system-site-packages`, `onnxruntime` on the CPU.

| Task | Step | Command (on the Pi) | Result |
|---|---|---|---|
| TG-16 | nobody uses the dog | `ps aux \| grep -E "main.py\|app.py\|python3"`; Buddy state | 2026-12-10 15:02: no `main.py` or `app.py`, no Buddy or pidog service; only ports 22 and 111 listen (the Buddy page does not answer: HTTP 000, as expected when Buddy is not running). DONE |
| TG-17 | folder and venv | `mkdir -p ~/projects/lanfr144 && cd ~/projects/lanfr144 && python3 -m venv --system-site-packages .venv` | not run. The folder `projects/lanfr144` exists; the venv is optional so far: the system Python 3.13.5 already has every package (see TG-166) |
| TG-18 | extra packages | `. .venv/bin/activate && pip install -r requirements-dog.txt` | not run, for the same reason (nothing to install: 0 package missing) |
| TG-19 | imports, no movement | `python3 -c "import cv2, onnxruntime; print('ok')"`; `import pidog` and `picamera2` only through `scripts/check_prereqs.py` | 2026-12-10: `pidog` 1.3.13, `robot_hat` 2.5.2a1, `vilib` 0.3.18, `picamera2` 0.3.34, `onnxruntime` 1.24.4, `cv2` 4.10, numpy 2.2.4, Flask 3.1.1 and Pillow 11.1 all import without error; no movement. DONE |
| TG-20 | school server reachable | `curl -s -o /dev/null -w "%{http_code}\n" "$SCHOOL_BASE_URL/models"` (401 or 200 means reachable; no key sent) | DONE 2026-12-10: HTTP 401 from the dog (reachable, no key sent); internet HTTP 200 |
| TG-21 | record | paste the results into the table above and commit `TG-21 dog environment` | this table, committed with the measures below |
| TG-166 | prerequisites on the Pi | `python3 scripts/check_prereqs.py` (via `todo_wsl.sh remote prereqs`) | 2026-12-10 15:02: 22 OK, 9 warnings, 0 missing. The 9 warnings are settings not set on the dog (school key and address, ssh settings, `PIDOG_REMOTE_DIR`, `PIDOG_BASE_URL`): expected, `.env` stays on the PC. The script created `test_photos/`, `logs/` and `data/` in `projects/lanfr144`. DONE |
| TG-32 | availability flag on the Pi | `bash scripts/pidog_status.sh get` in the Pi folder | DONE 2026-12-10: flag placed on the Pi with the PC-side command below; `get` prints `available` |
| TG-159 | smoke test (MOVES) | `python3 scripts/dog_hello.py` (dry run), then `--go` only on the owner's "go", Buddy stopped, in a normal ssh session | DONE 2026-12-11: `dog_hello.py --go` with the new `dog_parts.py` (no `Pidog()`): the tail wags, the head goes up and back, the 3 barks are heard ("sound played" three times), head and tail end centred. `dog_head.py --pitch -15 --go` holds the head so that the camera looks horizontally (owner). The robot_hat library prints `[sudo] password` lines (see "Hardware fault"); they change nothing for the servos |

Known on 2026-12-04: the real run of `dog_hello.py --go` initialised the sensors (robot_hat, imu_sh3001, rgb_strip, dual_touch,
sound_direction, sound_effect, ultrasonic) but `speak()` stopped with "Play sound needs to be run with sudo": voice goes through `mpg123 -q`.

Re-run on 2026-12-10 at 15:02 (`todo_wsl.sh check`, `copy`, `readonly`), what is new or different:

| Item | Result |
|---|---|
| ssh and folder | ssh with the key works; remote folder `projects/lanfr144` exists; the Buddy page gives no answer (HTTP 000) because Buddy is not running |
| System | up 1 h 53; 52.1 C; `throttled=0x0` (no under-voltage); 18 % of 57 GB used; Docker absent |
| Camera | OV5647 detected (`rpicam` lists 640x480 at 59 fps up to 2592x1944); the message `vc_gencmd_read_response returned -1` is harmless |
| onnxruntime | works; the warning `GPU device discovery failed` (`/sys/class/drm`) is harmless: CPU only |
| Library calls | `Pidog.stop_and_lie(speed=85)` has a default speed above the limit of 60: always pass `speed` 60 or less |
| Versions PC and dog | `pidog` 1.4.0 on the PC (WSL) and 1.3.13 on the dog; `robot_hat` 2.5.8 and 2.5.2a1; `vilib` 0.4.0 (import fails under WSL without picamera2) and 0.3.18. The code that runs on the dog must only use what the dog has |
| Files on the dog | in `projects/lanfr144`: an old `zip.zip` (9 Dec) and old copies `scripts/dog_hello.py`, `scripts/dog_head.py`, identical to the ones in the root (`todo_pidog.sh` takes the root one first). To clean up by the owner |

To do on the PC while the dog is available (they write two files in our folder on the dog, or only read):

```bash
set -a; . ./.env; set +a; R="${PIDOG_REMOTE_DIR#"$HOME"/}"; R="${R#\~/}"
# TG-20: school server seen from the dog (the address goes in the command, nothing is stored on the dog; prints only the HTTP code)
ssh -i "$PIDOG_SSH_KEY" "$PIDOG_SSH_USER@$PIDOG_HOST" "curl -s -o /dev/null -w '%{http_code}\n' --max-time 10 '$SCHOOL_BASE_URL/models'"
# TG-32: place the flag on the Pi and read it
scp -i "$PIDOG_SSH_KEY" scripts/pidog_status.sh PIDOG_STATUS "$PIDOG_SSH_USER@$PIDOG_HOST:$R/scripts/" && \
ssh -i "$PIDOG_SSH_KEY" "$PIDOG_SSH_USER@$PIDOG_HOST" "cd '$R' && mv scripts/PIDOG_STATUS . && bash scripts/pidog_status.sh get"
```

## Buddy and the SunFounder examples (TG-58, read-only search of 2026-12-11)

Found in the home folder of the dog user: `pidog-open-day/main.py` (Buddy), `pidog/examples`, `vilib/examples`, `sunfounder-controller/examples`, `robot-hat/examples`. TG-58 done on 2026-12-15 (read-only): `main.py` has 2,498 lines, a Flask page with the camera stream, and the classes `DogController`, `CameraService`, `ColorBallTracker`, `TrackingController`, `OpenAIService`, `BuddyApp`. `grep` shows `self.dog = Pidog()` (line 919) and `do_action` for postures, tail and head tilts (lines 991 to 1097): **Buddy commands the legs, so TG-59 (run Buddy) and TG-60 (run an example) are NOT run** while the servo is burnt (Taiga: Needs Info + Blocked, to redo when the servo is replaced). The examples of `pidog/examples` do the same.

## Hardware fault (owner, 2026-12-10)

**Update 2026-12-29 (owner):** the servo is repaired (date not remembered, not verified). The rule does not change until the check of 2027-01-04 (TG-60) and a spec change: the legs still never move. The dog moves (head, tail) **only with the owner standing next to it**, never when he works alone by ssh or VPN. End of every turn: `Ctrl+C`, he checks by eye that the dog is lying down (Student Guide, "Run it on the dog" step 5), then writes in the README what he tested.

One servo motor of the dog is burnt: **the legs must not move** (no walking, no lying down by script). Only the head, the tail, the
voice (`mpg123`) and the camera are used. The burnt servo is on the **rear-left leg, the lower servo, the one closest to the foot**; it is **unplugged** (owner, 2026-12-10). Answers:
- `Pidog()` DOES send angles to the leg servos when it starts (`pidog.py` read on 2026-12-10: `Robot(pin_list=leg_pins, ... init_angles=lie pose)`), and `close()` calls `stop_and_lie()`: it is never used (fix31). `scripts/dog_parts.py` drives head (pins 4, 6, 5) and tail (pin 9) with `robot_hat.Robot`; `create_pidog()` refuses the real `Pidog()` unless `PIDOG_LEGS_OK=1`;
- `dog_hello.py` and `dog_head.py` are rewritten for head and tail only and end with head and tail centred; spec v2.8 and the TG-159 check say so. Run on the dog on 2026-12-11: they work (see TG-159). Camera horizontal: `--pitch -15`. Tail swing 25 degrees: seen by the owner, no change asked;
- incident 2026-12-10: the first `--go` ran the OLD copies of `dog_head.py` and `dog_hello.py` that were still on the dog (they create `Pidog()`): the leg servos received angles and the legs moved (owner, 2026-12-15; the burnt one was unplugged). Lesson: run `./todo_wsl.sh copy` after every patch that touches the dog scripts, and check `grep -c "legs not used" dog_head.py dog_hello.py` on the dog before any `--go`;
- `robot_hat` runs `sudo chmod` and `sudo chown` in the background (`filedb.py` lines 72 and 74, `config.py` lines 61 and 64, `utils.py` line 46 for the volume): a `[sudo] password` line appears and takes the keyboard. Type `sudo -v` (your own password, typed by you) before `dog_head.py --go` and never type while the prompt is shown;
- the demo only needs the head, the tail and the voice (spec 3): no leg movement is required.

Everything above can be run from the PC with `todo_wsl.sh` (steps `check`, `readonly`, `audio`, `camera`, `remote <step>`).

SunFounder pidog upstream commit used: cee4bff0874641143c1dad101a40ba88897a4c20 (2026-09-11)

Measured on 2026-12-07 and 2026-12-08 (read-only, `scripts/monday.sh dog`); the run of 2026-12-10 gave the same values:

| Item | Result |
|---|---|
| ssh | works with the key (passphrase: load it with `ssh-add`, see `docs/monday.md`); remote folder `projects/lanfr144` exists |
| Other programs | no Buddy or pidog service; only ports 22 and 111 listen, so 8101 is free |
| System | Raspberry Pi 5, Debian 13 (trixie), Python 3.13.5, 15 GB RAM, 45 GB free, 47 C, no under-voltage; Docker absent |
| Libraries | `pidog` 1.3.13, `robot_hat` 2.5.2a1, `vilib` 0.3.18, `picamera2` 0.3.34, `onnxruntime` 1.24.4, OpenCV 4.10, numpy 2.2.4, Flask 3.1.1, Pillow 11.1: nothing to install |
| Internet | reachable (HTTP 200) |
| Audio | `aplay`, `mpg123`, `arecord`, `ffplay`, `sox` present; playback and capture on card 2 (`googlevoicehat`); bark file `~/pidog/sounds/single_bark_1.mp3`; `Pidog.speak()` needs `sudo`, not used |
| Microphone | works: 2026-12-08 noise floor 27, two snaps 11000 to 16000 (2 bursts counted); the first tests were badly timed |
| Sound direction | class `SoundDirection` (`busy_pin=6`, `read()`, `isdetected()`, `close()`) |
| Battery, distance | `get_battery_voltage()` (robot_hat, Pidog), `read_distance()` |
| Camera | OV5647, modes 640x480 (59 fps), 1296x972, 1920x1080, 2592x1944; the default photo is 2592x1944 (639 KB); decision: 640x480 |
