# User manual (how to run the PiDog Recycling Helper)

A camera looks at one waste object; the classifier names a class and a probability; if the probability reaches the limit, the dog turns its head to the bin,
says its name and wags its tail; otherwise it tilts its head and says it is not sure. A web page shows the video, the decision and a log where a human can give
the right answer. **Objects only, never people.** The legs of the dog never move. Setup: `docs/manual-setup.md`.

## 1. Quick start on the PC (no dog needed)

```bash
cd ~/pidog && set -a; . ./.env; set +a
python3 app.py --check        # builds everything, prints the settings (camera, gesture, bins, limits), starts nothing
python3 app.py --once         # one round, printed on the console
python3 app.py                # the page on http://localhost:8101 (the port of this project)
```

`CAMERA=folder` walks the photos of `test_photos/`, `CAMERA=webcam` uses the PC webcam, `CAMERA=dog` the dog camera. `GESTURE=sim` prints lines like
`[SIM] head yaw=-19, wag_tail, say "blue bin"` and draws the head on the page. Nothing moves.

## 2. The page

| Part | What it does |
|---|---|
| Video | the picture the application sees |
| Decision | the class, the probability, the bin; "not sure" when the probability is below the limit of that class |
| Head | the position of the head drawn on the page (the real head on the dog) |
| Log | one line per decision with the photo, the date, the AI answer and a drop-down to correct it |
| Correction | choose the right class: the photo is saved under `data/corrections/<class>/` and is used by the next training (`rien` = nothing to learn) |
| Reset | button or `Esc`: the head goes back to the start position |
| Clear the log | moves the log to `logs/archive/` (nothing is deleted) and restarts the folder walk |

One round: frame, locate the object on a plain background, centre it with the head yaw (at most 5 moves), photo, head home, classify, decide, gesture, log.
No object in the picture: nothing moves and nothing is logged.

## 3. What the dog does

| Case | Head | Voice | Tail |
|---|---|---|---|
| sure (p ≥ limit of the class) | turns to the bin (yaw of `BIN_YAWS`) | says the bin | wags |
| not sure | tilts (roll `TILT_ROLL`) | says "not sure" | still |
| nothing in the picture | still | silent | still |

Cardboard goes in the paper bin when there is no cardboard bin; a class that is in no bin is "not sure".

## 4. With the dog

Only with the owner **standing next to the dog** (never by ssh or VPN alone), the dog on the floor, Buddy stopped, the flag `PIDOG_STATUS=available`, and the owner's explicit "go". Order of the first day:
`docs/day-one.md`. Short version:

```bash
./todo_wsl.sh app-copy       # copies the application (never .env) and dog.conf
./todo_wsl.sh app-once       # one round with the dog camera, the gesture is only printed
./todo_wsl.sh app-run        # head and tail move after you type go; the page is on the dog, port 8101
```

Stop at once with `Ctrl+C` or `Esc`. Never continue after a buzzing servo. One program at a time on the camera and the motors.

**End of every turn** (Student Guide): press `Ctrl+C`, then **look at the dog**: it must be lying down, head and tail centred. The legs never move, so it stays as you placed it; if it is not lying down, lay it down by hand with the motors still. Then write in the README what you tested. The servo that was burnt is reported repaired (2026-12-29, not verified); it is checked on 2027-01-04 (TG-60) and the legs still do not move.
The bins are three printed bins (blue, white, yellow). The head angle of each bin is measured where the bins stand (day one, step D2) and written to `BIN_YAWS`.
If the bins are in the picture they may disturb the locator; if that is too much, take the bins out of view and keep only the object (to decide on day one).

## 5. Better answers over time

1. Correct the wrong answers in the page (section 2).
2. Add photos (`docs/photo-protocol.md`), then `python3 scripts/train.py`, `python3 scripts/evaluate.py --folder test_photos`.
3. Calibrate and choose the limits (`scripts/calibrate.py`), write `CONF_THRESHOLDS` in `.env`.
4. Export the corrected photos for retraining: `python3 scripts/export_dataset.py`.

## 6. Demo day (Thursday 2027-01-07)

`DEMO=1` (only the school servers, never the external LLM), `python3 scripts/check_prereqs.py`, then the script of `docs/demo.md` (5 minutes, with the honest limits).
Say once: "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg." Show no CRAB image.
Fallback: the PC simulation (`CAMERA=folder GESTURE=sim`) and a video of a good pass.

## 7. If something fails

| Symptom | First look |
|---|---|
| the application refuses to start | the message names the setting (`ConfigError`): fix `.env`, run `app-copy` again |
| no picture, "camera busy" | another program holds the camera (Buddy, another `app.py`): stop it |
| picture black or uniform | lens covered or too dark: photo in daylight with `./todo_wsl.sh camera` |
| head turns to the wrong side | the sign of the yaw: correct `BIN_YAWS` (never the code) and note it |
| voice silent | `python3 dog_say.py --go --volume 100`, then `aplay -l` on the dog |
| ssh refused | `./scripts/ssh_debug.sh` (prints nothing private) |
| "not sure" too often | limit too high for the dog camera: calibrate on own photos, lower the limit of that class |
| wrong bin too often | limit too low, or the model has not seen photos like the camera: add photos and retrain |
