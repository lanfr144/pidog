# Specification - PiDog Recycling Helper

Status: v2.20 2026-01-02. v2.20: `monday.sh algos` uses the project's virtual environment (torch, scikit-learn) when it exists; no VPN needed for it. Before: v2.19 2026-12-31. v2.19: the signed CRAB agreement was read (clauses unchanged from the draft). Before: v2.18 2026-12-31. v2.18: a model trained with the CRAB photos may run on the dog and in the demo, never leaves the school (owner, 2026-12-31; clause 1 of the agreement: models only within the Research Project); it lives in `models/dog/`, ignored by Git, never in `models/recycling.onnx` (tracked). Before: v2.17 2026-12-31. v2.17: leg servo reported repaired AND working (owner, 2026-12-31; not verified; the legs still never move until the owner lifts the rule); CRAB agreement reported signed; a second set of photos from another company is announced; one session script for day one (AC-24); candidates compared on the same photos (section 12); the page shows "-" before the first round (section 9). Before: v2.16 2026-12-29. v2.16: the owner reports the burnt leg servo repaired (not verified; check on 2027-01-04, TG-60); the legs still never move; the dog moves only with the owner standing next to it (not through ssh or VPN alone); at the end of every turn the owner checks by eye that the dog is lying down (Student Guide, "Run it on the dog" step 5) (sections 5.12, 11, AC-23). Before: v2.8 2026-12-10. v2.8: one leg servo of the dog is burnt (owner, 2026-12-10): the legs never move, the dog is put in place by hand, head and tail only (sections 3, 5, 14, AC-04, AC-07). Before: v2.7 2026-12-10. v2.6 was accepted by the teacher on 2026-12-10 (mail: the five points of his first review are fixed, the printed bins blue, yellow and white are taken, grading 3.5/4); v2.7 adds the demo-day rule for the LLM (setting `DEMO`, AC-21) (TG-42). Taiga: story #37 and the stories it points to.
Words: MUST = required, SHOULD = wanted, MAY = optional. Examples use the 3 default bins of the project (`paper_cardboard`, `glass`, `pmc`). Changes since v1 are listed in section 16.

## 1. Purpose

A camera looks at one object placed in front of the dog (Student Guide: 3 to 6 categories; this project has 3 bins by default, and the list of categories is a setting: 3 to 11 in simulation, 3 to 6 on the dog). A classifier gives the bin and a probability. If the
probability reaches the limit of that bin, the dog turns its head to the bin, says the bin name and wags its tail.
If not, it tilts its head and says it is not sure. A web page shows the video, the decision and the log, and lets a
human give the right answer. Objects only, never people.

## 2. Vocabulary

| Word | Meaning |
|---|---|
| bin | one of the real or printed bins in front of the dog (3 by default); each has a category and a colour |
| label (class) | the id of a kind of waste (`paper`, `cardboard`, `glass`, `plastic`, `metal` by default; the full catalogue is `labels.json`); `inconnu` = not sure (a decision, logged). A bin (colour) holds one or several classes; the colour is a setting (`BINS`), not part of the class |
| `aucun` | state of the locator when the background is empty: it is NOT a label and NOT a decision, nothing is logged for it |
| probability | the classifier's score for a label, 0..1, shown as a percentage |
| limit (threshold) | the minimum probability for a bin; one per bin, in `.env` |
| start position | the dog placed by hand (lying down or sitting), head straight; the legs never move (one leg servo is burnt) |
| reset | go back to the start position |
| actuator | what carries out a decision: the dog (the real dog, or a mock dog in simulation) or the robot arm (web call) |
| a named pipe | `.lgd-nfy*` file that `lgpio` creates in the current folder (French: un fichier pipe nommé) |

## 3. Modes

| Mode | Camera | Actuator | When |
|---|---|---|---|
| PC simulation (default) | webcam (WSL or Docker) or a folder of photos | the same dog actuator on a mock dog: it prints one `[SIM]` line per action and the page draws the head from the state of the mock dog | `PIDOG_STATUS` is `unavailable`, or the code runs on a PC |
| Dog | the dog camera | the dog | the code runs ON the Pi and `PIDOG_STATUS` is `available` |
| Arm (extension) | any | web call to a robot arm | `GESTURE=arm` and `ARM_URL` set (the guide names `dog` and `sim`; the arm is the "later" case) |

`PIDOG_STATUS` says only whether the dog can be reached now; it is not a lock (section 5.9). Environment variables `CAMERA` and `GESTURE` override the defaults. `GESTURE=dog` is refused unless the code runs on
the Pi and the flag is `available` (implemented in `src/pidog_recycling/config.py`, tested).

## 4. Categories and bins

The bins and the classes are settings, not code: `BINS` in `.env` (`BINS=blue=paper+cardboard,white=glass,yellow=plastic+metal`), `BIN_YAWS`, `CONF_THRESHOLDS`; the catalogue of the classes is `labels.json`. A **bin** has a colour and one or several **classes** (kinds of waste). The classifier learns the **classes** (finer than the bins); the dog says and points at the **bin** of the recognised class. Default: 3 bins, left to right as seen from the dog.

| Bin (colour) | Classes in this bin | Spoken name | Yaw (computed, 12 cm bins at 35 cm) |
|---|---|---|---|
| blue | `paper`, `cardboard` | "Bac bleu, Papier et Carton" | -19 deg |
| white | `glass` | "Bac blanc, Verre" | 0 deg |
| yellow | `plastic`, `metal` | "Bac jaune, Plastique et Métal" | +19 deg |

- Number of bins: 3 to 11 in simulation; at most 6 on the dog (Student Guide: 3 to 6 categories), otherwise the application refuses to start. The old way (`LABELS`, `BIN_COLORS`: one bin per class, presets `bins3`, `bins4`, `realwaste9`, `full10`) still works when `BINS` is empty and `LABELS` is set; the two ways cannot be mixed.
- Colours: written in `BINS`; two bins cannot have the same colour; a class is in one bin only. The teacher prints 3 bins, blue, yellow and white (2026-12-08); which kinds of waste go in which colour is decided in `BINS` (teacher's answer: change the line, nothing else).
- **Cardboard rule:** if there is no cardboard class in `BINS`, cardboard goes with paper (`fold_into` in `labels.json`, both for the training photos and at decision time); the same for paper without a paper class.
- **Unknown objects:** a recognised class that is in no bin (food, textile, vegetation, other waste...) gives "not sure" (section 5.2), never a guess. In training, the public photos of those classes (1,797 photos) are the class `inconnu`, so the model can recognise "not one of mine".
- The bins stand in front of the dog, inside the head rotation range (yaw -35..35): the dog turns its head only. Yaw is computed from the number of bins: centred on the dog, about 19 degrees between two bins (12 cm bins at 35 cm), closer with many bins so that the outer bins stay inside the limit; `BIN_YAWS` replaces the computed values and MUST be used after the calibration on the real set-up (task #110).
- Bins are 3D-printed by the teacher (number and colours to confirm) or replaced by the A3 printout (all bins at real size, `docs/bins/`). The blue bin is 14.5 cm high with the lid closed; photos are in `docs/bins/`. Bin photos are never training data.
- "Residual" (if active) is a real category of objects. It is not "not sure" and not "no object".
- A class in no bin is not a bin class: its photos train only the class `inconnu` ("not sure") and test it.

## 5. Behaviour (scenarios)

### 5.1 Sure decision
Given the dog is at the start position and an object is on the plain background,
When the object is centred and the classifier gives class C with probability p and p >= limit(C), and C is in a bin B,
Then the dog turns its head to the yaw of B, says the bin name (e.g. "Bac jaune, PMC"), wags its tail, and returns the head to the start position; the page shows L and p as a percentage. In simulation the console prints one line such as `[SIM] head yaw=-19, wag_tail, say "Bac bleu, Papier-carton"` and the page draws the head.

### 5.2 Not sure
Given an object is centred and the best label L has p < limit(L),
When the decision is taken,
Then the dog tilts its head (a roll of the head servo, angle to calibrate on the dog; the library action `tilting_head_left` also moves the legs and is not used) and says it is not sure, nothing is pointed at, the page shows the best label and p, and the log entry has decision `inconnu`.
(With `UNSURE_POLICY=residual` the doubt goes to the black bin instead; default `ask`.)

### 5.3 No object
Given the background is empty,
When no object is found,
Then nothing moves, the page shows "no object", no sound is made and **nothing is logged**: no log line, no photo saved. `aucun` is only the state shown on the page; it is never a decision and never written in `logs/log.jsonl`.

### 5.4 Centring before the photo
Given an object is in view but not in the middle of the image,
When the locator finds the largest object on the plain background,
Then the head moves (within yaw -35..35 and pitch -20..20) until the object is in the middle (tolerance configurable), then the photo for the classifier is taken, then the head returns to the start position, then classification, decision and gesture follow.
If the object is not centred after 5 attempts, the dog says it cannot see the object well and the log entry has decision `inconnu`.
The centring is done by head movement only, in simulation too: the mock dog receives the same head commands, the page draws its head, and the camera image is not cropped or shifted. The head limits are those of section 11 (acceptance criterion AC-17).

### 5.5 Reset to the start position
Given any state,
When the owner snaps fingers twice, or presses `Esc`, or presses the web button,
Then the same function `reset_position()` runs: current gesture stops, head straight, tail centred (the legs are not commanded).
Fallback if finger snaps cannot be detected: `Esc` and the web button are enough for the demo.

### 5.6 Log
Given any decision (including `inconnu`),
When it is taken,
Then one line is added to `logs/log.jsonl` and the photo is saved in `logs/photos/` (fields in section 8). The page lists the entries, newest first, with photo, date, dog, AI answer and percentage, and the decision.

### 5.7 Correction by a human
Given a log entry,
When a person picks the right answer in the page (one of the active labels, or "not a waste"),
Then `human_label` and `corrected_at` are written, and the photo is also saved under that category in `data/corrections/<label>/` for retraining. `scripts/train.py` reads `data/corrections/<class>/` as own training photos (option `--corrections-dir`, counted like the others by `--own-repeat`); "not a waste" (`rien`) is not a class and is left out. Corrected photos are training data only: a physical object that is in `test_photos/` must not be corrected into the training data (section 12, rule "never test on training data").

### 5.8 Export for retraining
Given corrected entries exist,
When `scripts/export_dataset.py` is run (sprint 4),
Then `dataset_export/<label>/<id>.jpg` and `manifest.csv` are produced, only from entries that have a `human_label`.

### 5.9 Availability flags
Given the file `PIDOG_STATUS` is missing or `unavailable`,
When the application starts,
Then it runs in PC simulation and sends nothing to the dog.

`PIDOG_STATUS` (`available` / `unavailable`) says whether the dog can be reached from the PC now. It is not a lock between the two students: they tell each other when they use the dog. It stays useful to avoid errors "dog not found" in development and tests. Any movement still needs the owner's explicit "go".

Given the file `LLM_STATUS` is `available` (written by `scripts/check_llm.py` or `scripts/llm_status.sh`),
When the application needs an LLM (experiment of section 12, voice files),
Then it uses the school server; if the flag is missing or `unavailable` (the school server sits behind the school firewall) it uses the external server of `EXTERNAL_LLM_*` (the Claude API, or an OpenAI-compatible one, chosen from the address) when a key is set, and nothing otherwise. `LLM_PROVIDER=school` or `external` forces one of them and never falls back silently.

### 5.10 Limits per class
Given `CONF_THRESHOLDS=glass=0.95` and `CONF_THRESHOLD=0.80`,
When the classifier says `glass` with 0.90 and `plastic` with 0.85 in two runs,
Then the first is `inconnu` (0.90 < 0.95) and the second is a sure `plastic`, so the yellow bin (0.85 >= 0.80).

### 5.11 Robot arm by a web call
Given `GESTURE=arm` and `ARM_URL` set,
When a sure decision is taken,
Then the application sends one `POST $ARM_URL/sort` (section 10) and waits for the HTTP code; on error or after 10 s it behaves like "not sure" and sends nothing more.

### 5.12 Application on the dog
Given the application works on the PC and the dog is reachable (`PIDOG_STATUS=available`),
When `./todo_wsl.sh app-copy` is run,
Then `app.py`, `labels.json`, `src/pidog_recycling/`, `scripts/dog_parts.py`, `models/`, `voice/` and the flag file are copied to the dog, and a file `dog.conf` made by `scripts/make_dog_env.py` from a list of allowed names only (bins, yaws, limits, centring, tilt, speed and head limits, voice format, port; never a key, a token, an address, a path of the PC). `.env` is never copied. `dog.conf` always has `CAMERA=dog` and `GESTURE=sim` unless the owner asks for `dog`.
When `./todo_wsl.sh app-once` is run, one round runs on the dog with its camera and `GESTURE=sim` (a photo is taken, nothing moves).
When `./todo_wsl.sh app-run` is run, the owner must type `go` (dog on the floor, Buddy stopped, owner standing next to the dog: ssh or VPN alone is not enough) before the application starts with `GESTURE=dog`.

## 6. Configuration (`.env`)

Every setting is an environment variable (names in `.env.example`). Order of priority: environment variable, then the default chosen from `PIDOG_STATUS`.

| Variable | Values | Default |
|---|---|---|
| `CAMERA` | `webcam`, `folder`, `dog` | `dog` on the Pi when available, else `webcam` (or `folder` if there is no `/dev/video0`) |
| `GESTURE` | `sim`, `dog`, `arm` | `dog` on the Pi when available, else `sim` |
| `PORT` | number | 8101 |
| `CONF_THRESHOLD` | 0..1 | 0.80 (starting value, tuned on validation photos) |
| `BINS` | `colour=class+class,colour=class...` (bins separated by a comma, classes of a bin by a plus: safe when the shell reads `.env`), 3 to 11 bins (at most 6 on the dog), each class in one bin, no duplicate colour | `blue=paper+cardboard,white=glass,yellow=plastic+metal` |
| `LABELS`, `BIN_COLORS` | the old way, one bin per class (preset or list of class ids, `class=colour` pairs); empty when `BINS` is used | empty |
| `BIN_YAWS` | `colour=degrees` pairs (`class=degrees` with `LABELS`), within `PIDOG_HEAD_YAW_LIMIT` | empty = computed from the number of bins |
| `CONF_THRESHOLDS` | `class=limit` pairs, 0..1 | empty = `CONF_THRESHOLD` for every class |
| `MODEL_DIR`, `LOG_DIR` | folder of `recycling.onnx` + `classes.json`; folder of `log.jsonl`, `photos/` and `corrections/` (spec 5.6, 5.7, 8) | `models`, `logs` |
| `CENTRE_PX_PER_DEG`, `CENTRE_TOLERANCE_PX`, `TILT_ROLL` | image pixels per degree of head yaw (measured on the dog 2026-12-17: 13.3, camera 640 px wide); tolerance of the centring in pixels; head roll of "not sure" in degrees (chosen 16, limit 20) | `13.3`, `40`, `16` |
| `DATA_DIR` | root folder of the data tree (datasets, voice test files), outside the Git folder | `~/pidog_data` |
| `UNSURE_POLICY` | `ask`, `residual` | `ask` |
| `ARM_URL` | URL | empty |
| `SCHOOL_BASE_URL` | URL of the school AI server, with `/v1` (OpenAI-compatible); real value only in `.env` | empty |
| `SCHOOL_API_KEY` | secret; typed in `.env`, never in Git, never printed, never copied to the dog | empty |
| `AI_MODEL_FAST`, `AI_MODEL_GENERAL`, `AI_MODEL_TTS` | school model names | `school-fast`, `school-general`, `school-tts` |
| `AI_TTS_VOICE`, `VOICE_AUDIO_FORMAT` | voice name, `wav` or `mp3` (decided by the Monday test) | `male-french`, `wav` |
| `LLM_PROVIDER` | `auto`, `school`, `external` | `auto` |
| `DEMO` | `0` or `1`. `1` = demo day: only the school LLM server; the application and `scripts/check_prereqs.py` refuse to run unless `LLM_PROVIDER=school` and `EXTERNAL_LLM_API_KEY` is empty (rule of the teacher, 2026-12-10) | `0` |
| `EXTERNAL_LLM_BASE_URL`, `EXTERNAL_LLM_API_KEY`, `EXTERNAL_LLM_MODEL_FAST`, `EXTERNAL_LLM_MODEL_GENERAL` | the Claude API (`https://api.anthropic.com/v1`, models `claude-haiku-5-5` and `claude-sonnet-5-5`) or any OpenAI-compatible server such as Mistral; the key is the second secret | Claude address and models, key empty |
| `PIDOG_MAX_SPEED`, `PIDOG_HEAD_YAW_LIMIT`, `PIDOG_HEAD_PITCH_LIMIT` | numbers; can only lower the hard limits 60, 35 and 20 | 60, 35, 20 |
| `TAIGA_URL`, `TAIGA_PROJECT`, `TAIGA_TOKEN` | export only; real address and token only in `.env` (the token can be typed at the terminal) | empty, 20, empty |
| `PIDOG_HOST`, `PIDOG_SSH_USER`, `PIDOG_SSH_KEY`, `PIDOG_BASE_URL`, `PIDOG_REMOTE_DIR` | address and account of the dog, SSH by key (path of the private key, never a password); real values only in `.env` | see `.env.example` |

Flag files (not in `.env`, listed in `.gitignore`): `PIDOG_STATUS` and `LLM_STATUS`. `.env` and `.env.example` always have the same names (`scripts/check_env_sync.py`); there is no password variable at all. Real addresses, accounts and keys live in `.env` only: `.env.example` has empty values, and `scripts/check_secrets.py` fails if a value of your `.env` appears in a tracked file or in the history. The Taiga export replaces such values by `${NAME}`.

A wrong value stops the application at start with a clear message (`ConfigError`); it never silently uses another value.

## 7. Decision rule

1. The classifier returns a probability for each label.
2. Let L be the label with the highest probability p.
3. If p >= limit(L): sure decision for L. Otherwise: `inconnu`.
4. The limit of each bin is chosen on a validation set (not the test set), by the aim of that bin: strict for Glass and Paper (an intruder spoils the whole bin: high precision), softer for PMC (do not lose recyclables: high recall), the residual bin, when it is active, is the default bin (it should not pollute the others).
5. Probabilities are calibrated (temperature scaling on the validation set) so the percentage shown is meaningful.

## 8. Log format

`logs/log.jsonl`, one JSON object per line, UTF-8, LF:

```json
{"id":"20261205-101500-0001","time":"2026-12-05T10:15:00+01:00","image":"photos/20261205-101500-0001.jpg",
 "dog":"pidog-bts","mode":"sim","predicted":"pmc","probs":{"paper_cardboard":0.02,"glass":0.05,"pmc":0.93},
 "threshold":0.80,"decision":"pmc","human_label":null,"corrected_at":null}
```

`decision` is an active label or `inconnu`; `aucun` never appears (no object means no log entry, section 5.3). `human_label` stays `null` until a person corrects the entry, then it is one of the active labels or `rien` (not a waste). The keys of `probs` are the active labels. Photos never contain people.

## 9. Web page

One page: live video (or the photo from the folder), the last decision with its percentage, the head position drawn on the page (from the state of the mock dog in simulation), the reset button, a button "Clear the log and start again" (the log and its photos are moved to `logs/archive/<time>/`, nothing is deleted; the folder camera goes back to its first photo), and the log table with a drop-down for the right answer per entry. Before the first round the decision area shows "-" (not "no object", which is for a photo without object). The page does not ask for a password; it listens on the PC or the Pi inside the school network only.

## 10. Actuator interface (readiness for a robot arm)

One interface, two implementations (`dog`, `arm_http`). Simulation is the `dog` implementation driving a mock dog: it takes the same calls, prints one `[SIM]` line per action and keeps the head position that the page draws. There is no separate screen actuator, so the PC and the dog run the same decision code:

```
act(decision)   # decision = {id, bin, confidence} for a sure decision, or {id, bin: "inconnu"}
reset()         # back to the start position / safe state
```

The robot arm is calibrated: it knows how to pick the object and where each bin is. The application only says
"put this object in bin X". Order sent by `arm_http` (and usable by hand with curl):

```bash
curl -X POST "$ARM_URL/sort" -H 'Content-Type: application/json' \
  -d '{"object_id":"20261205-101500-0001","bin":"pmc","confidence":0.93}'
```

Expected answer: HTTP 200 when the order is accepted; any other code or a timeout counts as failure (scenario 5.11).

## 11. Dog appendix

| Item | Rule |
|---|---|
| Speed | never above 60 (`clamp_speed`) |
| Head yaw / pitch | -35..35 / -20..20 |
| Tilt for "not sure" | roll of the head servo through `scripts/dog_parts.py` (angle to calibrate); the library action `tilting_head_left` is not used |
| Start / end | placed by hand (lying down); the legs never move; the program ends with head and tail centred. End of a turn (Student Guide): `Ctrl+C`, then the owner checks by eye that the dog is lying down (the legs never move, so the dog stays as he placed it; if it is not, he lays it down by hand, motors still) and writes in the README what he tested |
| Gestures | head turn (also for centring, section 5.4), tilt, tail wag only; no walking |
| Voice | files made once on the laptop with the school model `school-tts` (voice such as `male-french`), one per active label; the school TTS answered WAV and refused MP3 in the teacher's test, so the format is `VOICE_AUDIO_FORMAT=wav` or `mp3`, decided by the Monday test (`scripts/check_tts.py` on the PC; `aplay` and `mpg123` on the Pi, `command -v`); played with `aplay -q` (WAV) or `mpg123 -q` (MP3), no key and no `sudo` on the Pi; the library `speak()` needs `sudo` and is not used |
| Stop | `reset_position()` always wins over a running gesture; Ctrl+C closes the dog cleanly; `Pidog()`, `close()` and `stop_and_lie()` command the legs (and lie down at speed 85, above our limit of 60): they are not used on the real dog; head and tail are driven with `robot_hat.Robot` (`scripts/dog_parts.py`) and the real `Pidog()` is refused by `create_pidog()` unless `PIDOG_LEGS_OK=1` (servo replaced, owner agrees) |
| Number of bins | at most 6 bins on the dog |
| Camera | OV5647 (5 Mpixel, fixed focus), read with `picamera2`; the photo is asked at **640 x 480** (native mode, 4:3, whole field of view) and resized or centre-cropped to the model input; the default 2592 x 1944 photo (640 KB) is too big and too slow; about 35 cm from the object, objects only, never people |
| Software on the dog (measured 2026-12-07) | Raspberry Pi 5, 15 GB RAM, Debian 13, Python 3.13.5, `pidog` 1.3.13, `robot_hat`, `vilib`, `picamera2`, `onnxruntime` 1.24.4, OpenCV 4.10, numpy, Flask and Pillow already installed; no Docker; internet reachable; no other program holds camera, motors or sound; port 8101 is free |
| Sound | `aplay` and `mpg123` present; capture card `googlevoicehat` (microphone present); finger snaps are detected from the microphone (`arecord`, 16 kHz, blocks of 100 ms): measured noise floor 27, snaps 5000 to 16000, so a threshold of about 10 times the floor finds two bursts; the `SoundDirection` sensor (`isdetected()`, `read()` = angle 0-359) also hears the snaps (two detections 0.8 s apart, angles 295 and 310) but gave one detection with no snap, so it is a second source, optional; the barks of the dog itself MUST NOT count (no listening while the dog speaks) |
| Collision | the code refuses to start if Buddy (`main.py`) or another app is running |
| Use | only with `PIDOG_STATUS=available` (the dog can be reached; the two students agree by talking, there is no common lock); any movement needs the owner's explicit "go" **and the owner standing next to the dog**: the dog is never moved while the owner works alone by ssh or VPN, even if the flag says `available`. Reading (`check`, `readonly`, `app-once` with `GESTURE=sim`) is allowed from a distance |
| Leg servo | reported repaired by the owner on 2026-12-29 and "repaired and working" on 2026-12-31 (date not remembered, not verified): the legs still never move; the check is TG-60 on 2027-01-04 and a lifted rule would need a spec change first |

## 12. Classifier and evaluation

- Model trained on the PC (PyTorch), exported to ONNX, run with ONNX Runtime on the CPU (the dog has no GPU).
- Data: own photos taken with the dog camera (about 50 per label), split by object into train (`data/train/`) and the test set the model never saw (`test_photos/`, about a fifth of the photos; `CAMERA=folder` walks it, sub-folders included) with `scripts/split_dataset.py`. Public datasets are extra training data only, never test data: RealWaste (4752 photos, 9 classes, CC BY 4.0, https://doi.org/10.24432/C5SS4G) and TrashNet (2527 photos, 6 classes, MIT, https://github.com/garythung/trashnet), downloaded by `scripts/fetch_datasets.py` into `$DATA_DIR/external/<source>/<class>/` with `manifest.csv` (source class, file, label of the active set, licence) and a licence file per source; photos from the sorting company are also extra training data. File prefixes tell the origin: `tn-` TrashNet, `rw-` RealWaste, `crab-` sorting company, `own-` dog camera. Photos taken with a phone are own photos too, marked `ph-` in the object name: `scripts/import_phone_photos.py` reads `<folder>/<class>/<object>/*.jpg`, turns each picture upright, removes its metadata (location, camera, date), reduces it to at most 800 pixels on the long side and copies it to `data/raw/<class>/<class>_ph-<object>_<nnn>.jpg` (dry run unless `--go`, never overwrites, a class that is not in `labels.json` stops everything); the test set stays made of dog-camera photos. Photos that belong to no bin class train the class `inconnu` and test the "not sure" answer. The licences are in `docs/datasets.md` and cited in the report; the datasets are not committed to Git (size, rights): the script is the only way to get them.
- Data under a use agreement (CRAB Traceability Systems, Data Use Agreement - Research, signed copy read on 2026-12-31: signed by CRAB and by the student ("read and approved"); programme, project title ("PiDog Recycling Helper") and term until 30.09.2027 are filled in; the clauses are those of the draft of 2026-12-17; the owner is the only person who may access the data): the images, their labels, the class names and any model trained on them are used for this project only. They are never committed to Git, never uploaded to a public repository, dataset platform or AI service, and never shown (no image in the README, the report, the slides or the demo) unless CRAB agrees in writing (an e-mail is enough for single images). A model trained on them (`models/all/`) stays outside Git (`.gitignore`: `models/all/` and `models/dog/`). **Decision of the owner, 2026-12-31:** such a model may run on the dog and in the demo (agreement, clause 1: models may be used within the Research Project) but never leaves the school (dog and owner's PC only: not on GitHub or any dataset platform, not on another device or account, not sent to an AI service, not given to anyone). It is copied to the dog from `models/dog/` (`recycling.onnx` and `classes.json`); `todo_wsl.sh` copies `models/dog/` instead of `models/` when both files are there. `models/recycling.onnx` is tracked in Git and therefore is always trained **without** the CRAB photos. The photos, the crops and the zips are never on the dog. At the end of the term the weights in `models/dog/`, `models/all/` and on the dog are deleted with the data (clause 6 names the data; the weights are included to be safe). The README, the report and every presentation carry the sentence "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."; CRAB receives a copy of the final work; at the end of the term (30.09.2027 at the latest, or when CRAB asks) every copy of the data, backups included, is deleted and the deletion is confirmed to CRAB by e-mail. A picture that shows a person or a readable name is not used, CRAB is told and the picture is deleted. Details and the list of places where the data may be: `docs/datasets.md`. The owner announces about 2000 more photos from **another company** (2026-12-31): they are not covered by this agreement; until that company's own terms are written down they are handled exactly like the CRAB data (not in Git, not shared, not uploaded to an AI service, not shown), and this paragraph is completed with its name and terms before the first use.
- Candidates (`monday.sh algos` runs the comparison with the project's virtual environment `.venv313` when it exists, because the frozen CNN needs torch and torchvision, and scikit-learn must be installed there; the split is about 80 % training / 20 % check, the check list being `models/validation.csv`, and the own test photos of `test_photos/` are the third list; no VPN is needed): the project's model is the fine-tuned MobileNetV3-Small; `scripts/compare_algos.py` evaluates it against classic features (colour, HOG) + SVM and a frozen CNN + SVM on the same photos (public validation and the own test photos), and writes `docs/reports/algo_comparison.md` (numbers only). Another candidate goes on the dog only if it is better on the own test photos and can run with onnxruntime, OpenCV and numpy (the Pi has no scikit-learn).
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
- Pi: Raspberry Pi 5, with `onnxruntime`, OpenCV, `picamera2` and `pidog` from the system; no PyTorch, no scikit-learn.

## 13. Acceptance criteria

A story is accepted when its criteria below are met on the PC and, for the dog column, on the dog (or the dog was unavailable and this is written in the weekly review). Each criterion is checked by a test, a script or a visible result; the Taiga story repeats it under "Acceptance criteria".

| Id | Criterion (measurable) | Scenario | PC check | Dog check |
|---|---|---|---|---|
| AC-01 | With `p >= limit(L)` the decision is L; with `p < limit(L)` it is `inconnu`; the page shows the label and p as a percentage | 5.1, 5.2 | unit tests on the decision function | same code, dog tilts head |
| AC-02 | Each class can have its own limit (`CONF_THRESHOLDS`); an empty limit falls back to `CONF_THRESHOLD`; a value outside 0..1 stops the start with `ConfigError` | 5.10 | unit tests (`test_config`) | `check_prereqs.py` on the Pi |
| AC-03 | A sure decision turns the head to the yaw of the bin (default 3 bins: -19, 0, +19; computed from the number of bins), says the bin name, wags the tail and returns to the start position within 10 s | 5.1 | console line `[SIM]` and head drawn on the page | owner "go", head, voice, tail |
| AC-04 | Not sure: head tilt (roll of the head) and "not sure" said; nothing pointed at; log decision `inconnu` | 5.2 | unit test and `[SIM]` line | owner "go" |
| AC-05 | No object (`aucun`): no gesture, no sound, and no log entry and no photo saved | 5.3 | test with an empty-background photo: `log.jsonl` unchanged | same |
| AC-06 | Safety limits: speed <= 60, yaw -35..35, pitch -20..20; `.env` can only lower them (above gives `ConfigError`); a pose beyond a limit is refused, not clipped silently | 11 | unit tests `test_safety_limits_can_only_be_lowered` | read the limits in the start log line |
| AC-07 | `Esc` or the reset button brings the head back to the start position; head and tail end centred, also after Ctrl+C; no leg command is ever sent | 5.5, 11 | simulation test and `tests/test_no_legs.py` | owner "go", head and tail centre |
| AC-08 | Each decision adds one line to `logs/log.jsonl` with photo, date, dog decision, label and p; the page shows the log with the photo | 5.6, 8 | unit test on the format, page check | same, photo from the dog camera |
| AC-09 | A human answer writes `human_label` and `corrected_at` in the log and saves the photo under `data/corrections/<label>/` | 5.7 | unit test and page check | same |
| AC-10 | `scripts/export_dataset.py` (sprint 4) writes `dataset_export/<label>/<id>.jpg` and `manifest.csv` from entries with a `human_label` only; running it twice gives the same result | 5.8 | unit test on a temporary folder | not applicable |
| AC-11 | `PIDOG_STATUS` missing or `unavailable` gives PC simulation and zero commands to the dog; `GESTURE=dog` is refused unless on the Pi with `available` | 5.9 | unit tests `test_config` and `test_status_script` | not applicable |
| AC-12 | With `GESTURE=arm`, one `POST $ARM_URL/sort` per sure decision; on HTTP error or after 10 s it behaves as "not sure"; the same call works with `curl` | 5.11, 10 | test against a small local server | not applicable (no arm yet) |
| AC-13 | Classifier on the test set (photos the model never saw): precision, recall, specificity, F1 per label, accuracy, confusion matrix and share of "not sure" are written in the report; the numeric targets are fixed in `plan.md` after the first model (sprint 2) and not changed afterwards without a note | 12 | `evaluate.py` (TG-67) | same model file, timing on the Pi |
| AC-14 | No people: photos with a face or a person are refused by the checker and never enter `data/` | 12 | `scripts/check_no_people.py` | not applicable |
| AC-15 | No password, key or token in Git (school key, external LLM key, Taiga token); `.env` and `.env.example` have the same names | 6 | `check_secrets.py` and `check_env_sync.py` | not applicable |
| AC-16 | The demo of Thursday 2027-01-07 runs from a clean checkout in 5 minutes following `plan.md` section 5, on the PC at least, on the dog if available | all | rehearsal on Jan 6 | rehearsal with the dog |
| AC-17 | Centring by head movement: an object off-centre is brought to the middle (tolerance from `.env`) in at most 5 head moves, every move inside yaw -35..35 and pitch -20..20; if it fails, the dog says so and the log entry is `inconnu`; in simulation the mock dog receives the same moves and the page draws them (no image shifting) | 5.4, 11 | unit test with a fake locator; `[SIM]` lines | owner "go", head moves, photo taken after centring |
| AC-18 | Bins and classes are configurable: `BINS` (colour + one or several classes, 3 to 11 bins, at most 6 with `GESTURE=dog`, no duplicate colour, a class in one bin only), yaws computed from the number of bins and inside the limit, `CONF_THRESHOLDS` only for active classes, a class without bin folds (cardboard with paper) or is "not sure"; a wrong value gives `ConfigError` | 4, 6 | unit tests `test_config` | read the active labels in the start log line |
| AC-19 | Flags: `PIDOG_STATUS` and `LLM_STATUS` are separate; the LLM route is school when `LLM_STATUS=available`, else external when a key is set, else none; `LLM_PROVIDER=school` or `external` never falls back; keys are never printed | 5.9 | unit tests `test_config`, `test_check_llm` | not applicable |
| AC-20 | `scripts/fetch_datasets.py` fills `$DATA_DIR/external/` with the 4752 RealWaste and 2527 TrashNet photos (prefixes `rw-`, `tn-`), writes `manifest.csv` and the licence files, can be run again without downloading twice, and `--remap` follows a change of `LABELS` | 12 | unit tests with small fake zips; counts printed | not applicable |
| AC-21 | Demo day uses only the school LLM server: with `DEMO=1` the application and `check_prereqs.py` refuse to run unless `LLM_PROVIDER=school` and `EXTERNAL_LLM_API_KEY` is empty; `DEMO` other than 0 or 1 gives `ConfigError` | 6, 15 | unit tests `test_config` (demo day) and `test_check_prereqs_demo` | `check_prereqs.py` shows `DEMO=1 school LLM only` OK before the demo |
| AC-22 | `scripts/make_dog_env.py` writes `dog.conf` with allowed names only, quoted for the shell; a value that looks like an address or a URL stops it; `GESTURE` is `sim` or `dog`; `todo_wsl.sh` never copies `.env` and asks for `go` before `GESTURE=dog` | 5.12 | `tests/test_make_dog_env.py` | `app-once` (nothing moves), then `app-run` with the owner |
| AC-23 | End of a turn on the dog: after `Ctrl+C` head and tail are centred, no leg command was sent, and the owner, standing next to the dog, sees that it is lying down; `todo_wsl.sh app-run` and `hello-go` print this reminder; the README line says what was tested | 11 | text of the reminders (`tests/test_make_dog_env.py`) | owner's look, README line |
| AC-24 | Day one in two commands: `scripts/monday.sh day1` (read-only: PC checks, dog checks, speed of the model, copy, one round with the dog camera, gesture simulated; nothing moves) and `todo_wsl.sh move-session` (one ssh session on the dog, ONE typed `go`, one sudo password: voice, head sweep, yaw of each bin, tilt of "not sure", one gesture per bin; head and tail only; every movement call has `--go`; the result prints `BIN_YAWS` and `TILT_ROLL`) | 11 | `tests/test_day1_move.py` (dog scripts replaced by stubs) | owner next to the dog |

Rules: a criterion that cannot be checked is rewritten until it can; a changed behaviour changes its criterion in the same commit; the weekly review lists which criteria passed, failed or were not checked.

## 14. Not in scope

Walking, recognising people, several objects at once, learning on the dog, sorting by material beyond the active bins, any cloud service other than the school server and the external LLM of `EXTERNAL_LLM_*` (only photos of objects are sent to it, never people, and only for the LLM experiment and tests, not for the demo decision).

## 15. Open points

1. The teacher's 3 printed bins are blue, yellow and white (2026-12-08). Which kinds of waste go in which colour is a setting (`BINS`), so no answer is needed to continue; the default is blue = paper and cardboard, white = glass, yellow = plastic and metal (PMC). A bin may hold several classes.
2. List of demo objects and example photos: waiting for the sorting company (meeting 2026-12-17 15:00-16:30, online). TrashNet and RealWaste already give training photos; the company photos are a bonus and a check on local objects.
3. Delivery date of the 3D-printed bins.
4. Finger snaps: **yes, with the microphone** (2026-12-08: noise floor 27, two bursts of 11000 to 16000 in 5 s; the first test of 2026-12-07 was only badly timed). The `SoundDirection` sensor also works (2026-12-08: two detections 0.8 s apart with angles 295 and 310, plus one stray detection at the start): optional, the microphone is the main source. Still to do: the detector in the code (two bursts 0.3 to 2 s apart, ignored while the dog speaks) and a test against the barks. Fallback: `Esc` and web button.
5. Real yaw angles: measure on the dog and write them in `BIN_YAWS`.
6. Dog access: the dog is in the classroom and the owner can have a time slot every school day (owner, 2026-12-05); the school is closed from 2026-12-19 to 2027-01-03, so no dog work then. The teacher agreed.
7. Demo date: Thursday 2027-01-07 (week 4 of the guide), decided by the owner on 2026-12-05; the teacher's agreement is still to be noted.
8. Port: the guide gives 8101 to the first student and 8102 to the second; the owner is the first student, so `PORT=8101` (confirmed by the owner on 2026-12-08; a test value of 8081 in `.env` was a mistake). `PORT` must be 1 to 65535, else `ConfigError`.
9. Voice file format: decided on 2026-12-07: **WAV** (the school TTS refuses MP3; `aplay` is on the dog). `VOICE_AUDIO_FORMAT=wav`. Still to check: one WAV played on the dog speaker, with the owner's "go".
11. External LLM: **accepted by the teacher on 2026-12-10 for tests only**; no external LLM on demo day, the project must run on the internal (school) servers. The external LLM (Claude API) stays a fallback while the school server is unreachable (flag `LLM_STATUS`), receives photos of objects only, never people. For the demo `DEMO=1` is set: `LLM_PROVIDER=school` and no external key (section 6, AC-21). Closed.
10. Is the school LLM reachable from the classroom? (`scripts/llm_status.sh check`).

## 16. Change log

| Date | Change |
|---|---|
| 2026-12-05 | v1 sent for approval (4 bins) |
| 2026-12-06 | v2 after the teacher's review: 3 bins by default and a configurable list of 3 to 11 labels with configurable colours (sections 1, 2, 4, 6, 8, AC-18); no object means nothing logged (5.3, 8, AC-05); centring by head movement with its own criterion (5.4, 11, AC-17); one simulation path, the dog actuator on a mock dog (3, 10); voice format WAV or MP3 decided by the Monday test (6, 11); `PIDOG_STATUS` is "dog reachable", no common lock, and `LLM_STATUS` with an external LLM fallback (5.9, 6, AC-19); public datasets RealWaste and TrashNet with licences (12, AC-20) |
| 2026-12-07 | v2.1 measures on the dog: photo size 640 x 480, software already installed, WAV decided, microphone present (sections 11, 15) |
| 2026-12-08 | v2.2 finger snaps are detected with the microphone (measured); the direction sensor hears them too and is optional (sections 11, 15) |
| 2026-12-08 | v2.3 the teacher's 3 bins are blue, yellow, white: default colours blue, white (glass), yellow instead of green (sections 4, 15) |
| 2026-12-08 | v2.4 the external LLM can be the Claude API (own request format, chosen from the address) or an OpenAI-compatible server (section 6) |
| 2026-12-08 | v2.5 `PORT`, `PIDOG_MAX_SPEED`, `CAMERA=dog` and the LLM route are validated more strictly (school route needs its key; dog camera needs the dog available); lie-down speed before `close()`; open points 8 and 11 (port 8101, external LLM acceptance) |
| 2026-12-08 | v2.6 a bin has a colour and one or several classes (`BINS`); the classifier learns the classes; no cardboard bin: cardboard goes with paper; a class in no bin is "not sure"; `inconnu` is trained with the other public photos (sections 4, 5, 6, 12, AC-18) |
| 2026-12-10 | v2.7 the teacher accepted v2.6 (3.5/4) and the external LLM for tests only; demo day uses the school servers only: setting `DEMO`, AC-21, open point 11 closed (sections 6, 15) |
| 2026-12-10 | v2.8 one leg servo is burnt: the legs never move; the dog is placed by hand; head and tail only through `robot_hat.Robot` (`scripts/dog_parts.py`); the real `Pidog()` is refused (`PIDOG_LEGS_OK`); tilt for "not sure" by the head roll servo; AC-04 and AC-07 reworded (sections 3, 5, 14) |
| 2026-12-27 | v2.9 application chain written (sprint 2/3): settings `MODEL_DIR`, `LOG_DIR`, `CENTRE_PX_PER_DEG`, `CENTRE_TOLERANCE_PX`, `TILT_ROLL` (section 6); the head yaw of centring follows the measured direction: a positive yaw moves the scene to the right in the image, so an object right of the centre needs a negative step (to confirm by eye on the dog); only the yaw is centred, the sign of the pitch servo is not verified |
| 2026-12-27 | v2.10 page: button to clear the log and start again from the first photo (section 9); photos without an object are shown as "no object" and never logged |
| 2026-12-27 | v2.11 probabilities calibrated by temperature scaling (`temperature` in `classes.json`, `scripts/calibrate.py`), limits per class proposed from the own photos (section 7 rules 4 and 5); `scripts/export_dataset.py` (AC-10) also reads the logs moved by the page button; `train.py --own-repeat` and `--aug strong` for the own photos of the dog camera (section 12) |
| 2026-12-27 | v2.12 the photos corrected in the page are read by `train.py` (`--corrections-dir`, default `data/corrections`), as the Student Guide asks (a corrected photo is saved in the training data under the right category) (5.7) |
| 2026-12-28 | v2.13 deployment of the application to the dog: `scripts/make_dog_env.py` (`dog.conf`, allowed names only), `todo_wsl.sh app-copy`, `app-once`, `app-run` (`go` typed by the owner), AC-22 (5.12, 13) |
| 2026-12-29 | v2.14 own photos taken with a phone: `scripts/import_phone_photos.py` (folders `<class>/<object>/`, upright, no metadata, at most 800 px, prefix `ph-`), section 12 |
| 2026-12-29 | v2.15 data under the CRAB use agreement: not in Git, no model trained on it in Git or on the dog, no image shown, acknowledgement sentence, copy of the final work, deletion at the end of the term (section 12) |
| 2026-12-29 | v2.16 leg servo reported repaired (not verified, TG-60 on 2027-01-04), legs still never move; the dog moves only with the owner next to it; end-of-turn check "the dog is lying down" from the Student Guide (AC-23; sections 5.12, 11) |
| 2026-12-31 | v2.17 servo reported repaired and working (legs still never move), CRAB agreement reported signed, a second company's photos announced (same handling until its terms are written), AC-24 session script of day one, candidates compared on the same photos (section 12), the page shows "-" before the first round (sections 9, 11, 12, 13) |
| 2026-12-31 | v2.18 a CRAB-trained model may run on the dog and in the demo and never leaves the school (`models/dog/`, ignored by Git; `models/recycling.onnx` stays without CRAB) (section 12) |
| 2026-12-31 | v2.19 signed CRAB agreement read (clauses as in the draft) (section 12) |
| 2027-01-02 | v2.20 `monday.sh algos` uses the project's virtual environment (torch, scikit-learn) when it exists; 80 % / 20 % split and the test photos stated (section 12) |
