# Dog environment (TG-16 to TG-21, TG-159)

Status: TEMPLATE - nothing here has been run on the dog by the authoring assistant. The owner (or `todo_wsl.sh remote <step>`)
fills the "Result" column when the dog is `available`. All steps are read-only except where marked MOVES.

Rule: before any command to the dog, check `PIDOG_STATUS` (the dog can be reached; there is no common lock, the two students tell each other when they use it); no movement without the owner's explicit "go". The read-only tests of Monday are in `scripts/monday.sh` (`docs/monday.md`).
The Pi is a Raspberry Pi 5 with no Docker and no GPU: system Python + a venv with `--system-site-packages`, `onnxruntime` on the CPU.

| Task | Step | Command (on the Pi) | Result |
|---|---|---|---|
| TG-16 | nobody uses the dog | `ps aux \| grep -E "main.py\|app.py\|python3"`; Buddy state | |
| TG-17 | folder and venv | `mkdir -p ~/projects/lanfr144 && cd ~/projects/lanfr144 && python3 -m venv --system-site-packages .venv` | |
| TG-18 | extra packages | `. .venv/bin/activate && pip install -r requirements-dog.txt` | |
| TG-19 | imports, no movement | `python3 -c "import cv2, onnxruntime; print('ok')"`; `import pidog` and `picamera2` only through `scripts/check_prereqs.py` | |
| TG-20 | school server reachable | `curl -s -o /dev/null -w "%{http_code}\n" "$SCHOOL_BASE_URL/models"` (401 or 200 means reachable; no key sent) | |
| TG-21 | record | paste the results into the table above and commit `TG-21 dog environment` | |
| TG-159 | smoke test (MOVES) | `python3 scripts/dog_hello.py` (dry run), then `--go` only on the owner's "go", Buddy stopped, in a normal ssh session | |

Known on 2026-12-04: the real run of `dog_hello.py --go` initialised the sensors (robot_hat, imu_sh3001, rgb_strip, dual_touch,
sound_direction, sound_effect, ultrasonic) but `speak()` stopped with "Play sound needs to be run with sudo": voice goes through `mpg123 -q`.

Everything above can be run from the PC with `todo_wsl.sh` (steps `check`, `readonly`, `audio`, `camera`, `remote <step>`).

SunFounder pidog upstream commit used: cee4bff0874641143c1dad101a40ba88897a4c20 (2026-09-11)

Measured on 2026-12-07 (read-only, `scripts/monday.sh dog`):

| Item | Result |
|---|---|
| ssh | works with the key (passphrase: load it with `ssh-add`, see `docs/monday.md`); remote folder `projects/lanfr144` exists |
| Other programs | no Buddy or pidog service; only ports 22 and 111 listen, so 8101 is free |
| System | Raspberry Pi 5, Debian 13 (trixie), Python 3.13.5, 15 GB RAM, 45 GB free, 47 C, no under-voltage; Docker absent |
| Libraries | `pidog` 1.3.13, `robot_hat` 2.5.2a1, `vilib` 0.3.18, `picamera2` 0.3.34, `onnxruntime` 1.24.4, OpenCV 4.10, numpy 2.2.4, Flask 3.1.1, Pillow 11.1: nothing to install |
| Internet | reachable (HTTP 200) |
| Audio | `aplay`, `mpg123`, `arecord`, `ffplay`, `sox` present; playback and capture on card 2 (`googlevoicehat`); bark file `~/pidog/sounds/single_bark_1.mp3`; `Pidog.speak()` needs `sudo`, not used |
| Microphone | recording works; snaps not yet heard (peak 196, then 947; silence is below 500): repeat with `todo_wsl.sh audio --record` and `todo_wsl.sh sound` |
| Sound direction | class `SoundDirection` (`busy_pin=6`, `read()`, `isdetected()`, `close()`) |
| Battery, distance | `get_battery_voltage()` (robot_hat, Pidog), `read_distance()` |
| Camera | OV5647, modes 640x480 (59 fps), 1296x972, 1920x1080, 2592x1944; the default photo is 2592x1944 (639 KB); decision: 640x480 |

Measured on 2026-12-07 (read-only, `scripts/monday.sh dog`):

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
