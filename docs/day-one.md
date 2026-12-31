# Day one with the dog (target: Monday 2027-01-04; demo Thursday 2027-01-07) - TG-119, TG-110, TG-172

Everything that needs the dog, in the order to do it. The owner is at the dog for steps D to G; steps A to C only read or copy.
Each command is run from the repo with the guard of `CLAUDE.md` (`pwd | grep ... || echo "Pas dans pidog"`), key loaded once per terminal
(`eval "$(ssh-agent -s)" && ssh-add ~/.ssh/pidog_ed25519`, passphrase typed by the owner), `echo available > PIDOG_STATUS` only when the
owner uses the dog. **The owner stands next to the dog whenever it can move: never by ssh or VPN alone, even if the flag says `available`.** **The legs never move. Speed at most 60. Buddy stopped. One program at a time on camera and motors.**
Stop at once: `Ctrl+C` in the terminal (head and tail go back to the centre), then tell the assistant what happened. Never continue after a buzzing servo.

| Step | What | Command | Moves? | Result to write down |
|---|---|---|---|---|
| A0 | **TG-60: check the repaired servo** (the servo is reported repaired by the owner on 2026-12-29, not verified; owner next to the dog, dog on the floor, Buddy stopped). A SunFounder example moves the legs, which the project forbids (spec v2.8): the owner decides on the day whether he lifts that rule for this one check and tells the assistant; then the spec is changed first (a commit before any code). Until then, no leg movement: only the head and tail steps below | owner decision | legs only if the rule is lifted | which servo, what happened; TG-60 comment |
| 2 commands | **The shortcut for steps A to G**: `./scripts/monday.sh day1` (read-only), then `./todo_wsl.sh move-session` (one session, one `go`; voice, head sweep, yaw of each bin, tilt, one gesture per bin; prints `BIN_YAWS` and `TILT_ROLL`). The detailed steps below stay for a step that fails | head and tail | the two lines printed at the end and `calibration_day1_<date>.txt` |
| A | ssh, who holds camera and motors, versions, speed of the model | `./todo_wsl.sh check`, `./todo_wsl.sh remote procs`, `./todo_wsl.sh remote versions`, `./todo_wsl.sh bench` | no | Buddy asleep? `aplay` present? Flask and onnxruntime present? ms per photo |
| B | copy the application (no `.env`), one round with the dog camera, gesture simulated | `./todo_wsl.sh copy`, then `./todo_wsl.sh app-once` | no | Does `DogCamera` give a picture? decision and percentage printed? **If the camera fails here, stop and send the error: the fallback is the proven `rpicam-still` of `dog_parts.take_photo`.** |
| C | the five voice files on the speaker | on the dog: `python3 dog_say.py --go --volume 100` | no | which sentences are heard |
| D1 | camera field of view and **sign of the yaw**: one object alone on a plain background, head sweep, photos back | on the dog: `python3 dog_sweep.py --go`; on the PC `./todo_wsl.sh fetch` | head | pixels per degree (`CENTRE_PX_PER_DEG`, 13.3 measured on 12-17); positive yaw moves the scene right or left? |
| D2 | the yaw of each bin where the bins really stand: change `--yaw` until the head points at the bin | on the dog: `python3 dog_gesture.py --yaw -19 --voice voice/blue.wav --no-wag --go` (then white, yellow) | head | `BIN_YAWS=blue=..,white=..,yellow=..` into `.env` on the PC |
| D3 | tilt of "not sure" | on the dog: `python3 dog_gesture.py --roll 16 --voice voice/unsure.wav --no-wag --go` | head | `TILT_ROLL` (16 measured) |
| E | **test photos with the dog camera** (the real test set): 10 new objects per class, never used for training, head at `--pitch -15` like the application | head held by `python3 dog_head.py --pitch -15 --go` on the dog; on the PC `./scripts/dog_photos.sh <class> <object> 4`; then `scripts/split_dataset.py` | head | photos in `test_photos/` by object |
| F | on the PC: evaluate, calibrate on the dog photos, choose the limits | `scripts/evaluate.py --folder test_photos`, `scripts/calibrate.py --on own ...` | no | accuracy per class, confusions, `CONF_THRESHOLDS` into `.env`, targets into `plan.md` (AC-13) |
| G | the application, owner's "go" typed | `./todo_wsl.sh app-run`, page on the dog's address, port 8101 | head, tail | 8 objects never seen: head to the right bin, voice, tail; "not sure"; correction in the page; `Esc` = reset |
| H | rehearsal of `docs/demo.md` (twice), with `DEMO=1` and `scripts/check_prereqs.py` | on the PC and the dog | head, tail | time, what went wrong, fixes |
| I | **end of every turn** (Student Guide, step 5) | `Ctrl+C`; look at the dog: lying down, head and tail centred; if not, lay it down by hand, motors still; one line in the README of what was tested | no | lying down? what was tested |
## Order of the days
- **Mon 01-04**: A, B, C, D1 to D3, E (photos), then F in the evening on the PC.
- **Tue 01-05**: G with the new limits and yaws; correct what fails; second round of photos if the model is weak.
- **Wed 01-06**: H twice, freeze the code (tag), last `check_secrets.py` and tests, README report with the real numbers.
- **Thu 01-07**: demo. Fallback: PC simulation (`CAMERA=folder GESTURE=sim`) and a video of a good pass.

## If something fails
| Symptom | First look |
|---|---|
| ssh refused | `./scripts/ssh_debug.sh` (nothing real printed) |
| no picture, "camera busy" | `remote procs`: Buddy or another `app.py`; stop it; one program at a time |
| picture is black or uniform | lens covered or too dark: take a photo in daylight with `./todo_wsl.sh camera` |
| head turns to the wrong side | the sign of the yaw (D1); correct `BIN_YAWS`, never the code, and write it in the report |
| voice silent | `dog_say.py --go --volume 100`, then `aplay -l` on the dog |
| application refuses to start | the message names the setting (`ConfigError`): fix `.env`, run `app-copy` again |
