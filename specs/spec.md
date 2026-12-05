# Specification - PiDog Recycling Helper

Status: DRAFT 2026-12-05 - waiting for teacher approval (TG-42). Taiga: story #37 and the stories it points to.
Words: MUST = required, SHOULD = wanted, MAY = optional. Examples use the 4 bins of the project.

## 1. Purpose

A camera looks at one object placed in front of the dog (Student Guide: 3 to 6 categories; this project has 4). A classifier gives the bin and a probability. If the
probability reaches the limit of that bin, the dog turns its head to the bin, says the bin name and wags its tail.
If not, it tilts its head and says it is not sure. A web page shows the video, the decision and the log, and lets a
human give the right answer. Objects only, never people.

## 2. Vocabulary

| Word | Meaning |
|---|---|
| bin | one of the 4 real or printed bins: `bleu` (Paper), `vert` (Glass), `jaune` (PMC), `noir` (Residual) |
| label | the id of a bin (`bleu`, `vert`, `jaune`, `noir`); `inconnu` = not sure; `aucun` = no object |
| probability | the classifier's score for a label, 0..1, shown as a percentage |
| limit (threshold) | the minimum probability for a bin; one per bin, in `.env` |
| start position | the dog lying down, head straight (the dog MAY sit during an exercise so the camera is higher) |
| reset | go back to the start position |
| actuator | what carries out a decision: screen simulation, dog, or robot arm (web call) |
| a named pipe | `.lgd-nfy*` file that `lgpio` creates in the current folder (French: un fichier pipe nommé) |

## 3. Modes

| Mode | Camera | Actuator | When |
|---|---|---|---|
| PC simulation (default) | webcam (WSL or Docker) or a folder of photos | screen: the head turn is drawn on the page | `PIDOG_STATUS` is `unavailable`, or the code runs on a PC |
| Dog | the dog camera | the dog | the code runs ON the Pi and `PIDOG_STATUS` is `available` |
| Arm (extension) | any | web call to a robot arm | `GESTURE=arm` and `ARM_URL` set (the guide names `dog` and `sim`; the arm is the "later" case) |

Environment variables `CAMERA` and `GESTURE` override the defaults. `GESTURE=dog` is refused unless the code runs on
the Pi and the flag is `available` (implemented in `src/pidog_recycling/config.py`, tested).

## 4. Categories and bins

| Label | Category | Bin colour | Yaw (first estimate) | Limit variable |
|---|---|---|---|---|
| `bleu` | Paper | blue | -27 deg | `CONF_THRESHOLD_BLEU` |
| `vert` | Glass | green | -9 deg | `CONF_THRESHOLD_VERT` |
| `jaune` | PMC | yellow | +9 deg | `CONF_THRESHOLD_JAUNE` |
| `noir` | Residual | black | +27 deg | `CONF_THRESHOLD_NOIR` |

- The bins stand in front of the dog, inside the head rotation range (yaw -35..35): the dog turns its head only.
- Order from left to right as seen from the dog: blue, green, yellow, black. Yaw values are a first estimate for
  bins about 35 cm away and 12 cm apart; they MUST be calibrated on the real set-up (task #110).
- Bins are 3D-printed by the teacher (number and colours to confirm) or replaced by the 4-page A4 printout.
  The blue bin is 14.5 cm high with the lid closed; photos are in `docs/bins/`. Bin photos are never training data.
- "Residual" is a real category of objects. It is not "not sure" and not "no object".
- No physical bin means no label: a category without a bin is not trained.

## 5. Behaviour (scenarios)

### 5.1 Sure decision
Given the dog is at the start position and an object is on the plain background,
When the object is centred and the classifier gives label L with probability p and p >= limit(L),
Then the dog turns its head to the yaw of L, says the bin name (e.g. "Bac jaune, PMC"), wags its tail, and returns the head to the start position; the page shows L and p as a percentage. In simulation the console prints one line such as `[SIM] head yaw=-27, wag_tail, say "Bac bleu, Papier"` and the page draws the head.

### 5.2 Not sure
Given an object is centred and the best label L has p < limit(L),
When the decision is taken,
Then the dog tilts its head (`tilting_head_left`, as Buddy does) and says it is not sure, nothing is pointed at, the page shows the best label and p, and the log entry has decision `inconnu`.
(With `UNSURE_POLICY=residual` the doubt goes to the black bin instead; default `ask`.)

### 5.3 No object
Given the background is empty,
When no object is found,
Then nothing moves, the page shows "no object", and nothing is logged as an object.

### 5.4 Centring before the photo
Given an object is in view but not in the middle of the image,
When the locator finds the largest object on the plain background,
Then the head moves (within yaw -35..35 and pitch -20..20) until the object is in the middle (tolerance configurable), then the photo for the classifier is taken, then the head returns to the start position, then classification, decision and gesture follow.
If the object is not centred after 5 attempts, the dog says it cannot see the object well and the log entry has decision `inconnu`.
(On the PC the head turn is drawn and the image is cropped/shifted instead.)

### 5.5 Reset to the start position
Given any state,
When the owner snaps fingers twice, or presses `Esc`, or presses the web button,
Then the same function `reset_position()` runs: current gesture stops, head straight, dog lying down.
Fallback if finger snaps cannot be detected: `Esc` and the web button are enough for the demo.

### 5.6 Log
Given any decision (including `inconnu`),
When it is taken,
Then one line is added to `logs/log.jsonl` and the photo is saved in `logs/photos/` (fields in section 8). The page lists the entries, newest first, with photo, date, dog, AI answer and percentage, and the decision.

### 5.7 Correction by a human
Given a log entry,
When a person picks the right answer in the page (`jaune`, `vert`, `bleu`, `noir`, or "not a waste"),
Then `human_label` and `corrected_at` are written, and the photo is also saved under that category in `data/corrections/<label>/` for retraining.

### 5.8 Export for retraining
Given corrected entries exist,
When `scripts/export_dataset.py` is run (sprint 4),
Then `dataset_export/<label>/<id>.jpg` and `manifest.csv` are produced, only from entries that have a `human_label`.

### 5.9 Availability flag
Given `PIDOG_STATUS` is missing or `unavailable`,
When the application starts,
Then it runs in PC simulation and sends nothing to the dog.

### 5.10 Limits per bin
Given `CONF_THRESHOLD_VERT=0.95` and `CONF_THRESHOLD=0.80`,
When the classifier says `vert` with 0.90 and `jaune` with 0.85 in two runs,
Then the first is `inconnu` (0.90 < 0.95) and the second is a sure `jaune` (0.85 >= 0.80).

### 5.11 Robot arm by a web call
Given `GESTURE=arm` and `ARM_URL` set,
When a sure decision is taken,
Then the application sends one `POST $ARM_URL/sort` (section 10) and waits for the HTTP code; on error or after 10 s it behaves like "not sure" and sends nothing more.

## 6. Configuration (`.env`)

Every setting is an environment variable (names in `.env.example`). Order of priority: environment variable, then the default chosen from `PIDOG_STATUS`.

| Variable | Values | Default |
|---|---|---|
| `CAMERA` | `webcam`, `folder`, `dog` | `dog` on the Pi when available, else `webcam` (or `folder` if there is no `/dev/video0`) |
| `GESTURE` | `sim`, `dog`, `arm` | `dog` on the Pi when available, else `sim` |
| `PORT` | number | 8101 |
| `CONF_THRESHOLD` | 0..1 | 0.80 (starting value, tuned on validation photos) |
| `CONF_THRESHOLD_BLEU/VERT/JAUNE/NOIR` | 0..1 or empty | empty = `CONF_THRESHOLD` |
| `UNSURE_POLICY` | `ask`, `residual` | `ask` |
| `ARM_URL` | URL | empty |
| `SCHOOL_BASE_URL`, `SCHOOL_API_KEY` | URL, key (secret) | server `http://${SCHOOL_BASE_URL}:4000` |
| `PIDOG_HOST`, `PIDOG_SSH_USER`, `PIDOG_SSH_KEY`, `PIDOG_BASE_URL`, `PIDOG_REMOTE_DIR` | SSH by key | see `.env.example` |

A wrong value stops the application at start with a clear message (`ConfigError`); it never silently uses another value.

## 7. Decision rule

1. The classifier returns a probability for each label.
2. Let L be the label with the highest probability p.
3. If p >= limit(L): sure decision for L. Otherwise: `inconnu`.
4. The limit of each bin is chosen on a validation set (not the test set), by the aim of that bin: strict for Glass and Paper (an intruder spoils the whole bin: high precision), softer for PMC (do not lose recyclables: high recall), the black bin is the default bin (it should not pollute the others).
5. Probabilities are calibrated (temperature scaling on the validation set) so the percentage shown is meaningful.

## 8. Log format

`logs/log.jsonl`, one JSON object per line, UTF-8, LF:

```json
{"id":"20261205-101500-0001","time":"2026-12-05T10:15:00+01:00","image":"photos/20261205-101500-0001.jpg",
 "dog":"pidog-bts","mode":"sim","predicted":"jaune","probs":{"bleu":0.02,"vert":0.03,"jaune":0.93,"noir":0.02},
 "threshold":0.80,"decision":"jaune","human_label":null,"corrected_at":null}
```

`decision` is a label or `inconnu`. `human_label` stays `null` until a person corrects the entry, then it is `bleu`, `vert`, `jaune`, `noir`, or `rien` (not a waste). Photos never contain people.

## 9. Web page

One page: live video (or the photo from the folder), the last decision with its percentage, the head position drawn on the page in simulation, the reset button, and the log table with a drop-down for the right answer per entry. The page does not ask for a password; it listens on the PC or the Pi inside the school network only.

## 10. Actuator interface (readiness for a robot arm)

One interface, three implementations (`screen`, `dog`, `arm_http`):

```
act(decision)   # decision = {id, bin, confidence} for a sure decision, or {id, bin: "inconnu"}
reset()         # back to the start position / safe state
```

The robot arm is calibrated: it knows how to pick the object and where each bin is. The application only says
"put this object in bin X". Order sent by `arm_http` (and usable by hand with curl):

```bash
curl -X POST "$ARM_URL/sort" -H 'Content-Type: application/json' \
  -d '{"object_id":"20261205-101500-0001","bin":"jaune","confidence":0.93}'
```

Expected answer: HTTP 200 when the order is accepted; any other code or a timeout counts as failure (scenario 5.11).

## 11. Dog appendix

| Item | Rule |
|---|---|
| Speed | never above 60 (`clamp_speed`) |
| Head yaw / pitch | -35..35 / -20..20 |
| Tilt for "not sure" | library action `tilting_head_left` (as Buddy); no free roll angle |
| Start / end | lying down; the dog MAY sit during an exercise; ends lying down (`close()` of the library) |
| Gestures | head turn, tilt, tail wag only; no walking |
| Voice | MP3 files made once on the laptop with the school model `school-tts` (voice such as `male-french`; check the real file format), played with `mpg123 -q` (MP3 only; no key and no `sudo` on the Pi); the library `speak()` needs `sudo` and is not used |
| Stop | `reset_position()` always wins over a running gesture; Ctrl+C closes the dog cleanly |
| Collision | the code refuses to start if Buddy (`main.py`) or another app is running |
| Use | only with `PIDOG_STATUS=available`; any movement needs the owner's explicit "go" |

## 12. Classifier and evaluation

- Model trained on the PC (PyTorch), exported to ONNX, run with ONNX Runtime on the CPU (the dog has no GPU).
- Data: own photos (4 labels, about 50 per label, more for Residual), split by object into train (`data/train/`) and the test set the model never saw (`test_photos/`, about a fifth of the photos; `CAMERA=folder` walks it, sub-folders included) with `scripts/split_dataset.py`; photos from the sorting company are extra training data only.
- Metrics per label (one against the others) on the test set, plus overall: precision, recall, specificity, F1, accuracy, the confusion matrix, and the share of "not sure" answers (coverage).

| Metric | Role | Avoids |
|---|---|---|
| Precision | no pollution (purity of the bin) | a wrong object in this bin |
| Specificity | no pollution (rejecting intruders) | letting an intruder through |
| Recall | no loss (recyclables captured) | a recyclable thrown in black |
| F1 | balance purity / capture | trade-off between the two |
| Accuracy | fewest errors overall | the sum of both errors |

- Targets are set in the plan once the first model exists (sprint 2) and written in the report; they are not guessed here.
- Experiment for the report (suggested by the guide): ask `school-general` or `school-fast` to classify the test photos and compare its accuracy with the local model. At the end of the project the two students compare their accuracies and explain the difference.
- Pi: Raspberry Pi 5 (hostname AIHound), with `onnxruntime`, OpenCV, `picamera2` and `pidog` from the system; no PyTorch, no scikit-learn.

## 13. Not in scope

Walking, recognising people, several objects at once, learning on the dog, sorting by material beyond the 4 bins, any cloud service other than the school server.

## 14. Open points

1. Black bin = Residual: to confirm with the teacher.
2. List of demo objects and example photos: waiting for the sorting company.
3. Number and colours of the 3D-printed bins; delivery date.
4. Can finger snaps be detected (sensor `sound_direction` or microphone)? Results of the audio checks expected on Monday 2026-12-07. Fallback: `Esc` and web button.
5. Real yaw angles: measure on the dog.
6. Dog available during the school holidays (2026-12-19 to 2027-01-03)?
7. Demo date: the owner said Thursday 2027-01-14; the guide's table puts week 4 on Thursday 2027-01-07. To confirm with the teacher.
8. Port: the guide gives 8101 to the first student and 8102 to the second; `PORT` in `.env` holds the one the teacher assigns.
