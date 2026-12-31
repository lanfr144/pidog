# PiDog Recycling Helper

A camera looks at one object. A classifier names the bin (default: blue = paper and cardboard, white = glass, yellow = PMC;
the categories and colours are settings, 3 to 11 labels) and a probability. If the probability reaches the limit of that bin, the dog turns its head to the bin, says its name
and wags its tail. If not, it tilts its head and says it is not sure. A web page shows the video, the decision and a log
where a human can give the right answer; corrected photos are exported for retraining. Objects only, never people.

PC version first (webcam in WSL or Docker, a mock dog whose head is drawn on the page), then the dog.

## Where things are

| Path | What |
|---|---|
| `specs/` | `principles.md`, `spec.md`, `plan.md`, `tasks.md` (generated), weekly reviews. Spec first, then plan, then code |
| `docs/` | **`manual-setup.md` (how to set it up) and `manual-use.md` (how to run it)**, environment (PC, dog), Git workflow, photo protocol, public datasets and their licences (`datasets.md`), Monday tests, Taiga export, bin photos |
| `src/pidog_recycling/` | the application (sprint 2 onward); `config.py` reads `.env`, `labels.json` and the flags `PIDOG_STATUS` and `LLM_STATUS` |
| `scripts/` | `pidog_status.sh`, `llm_status.sh`, `export_taiga.py`, `split_dataset.py`, `fetch_datasets.py` (RealWaste, TrashNet), `check_no_people.py`, `check_prereqs.py`, `check_llm.py`, `check_tts.py`, `monday.sh` (read-only tests, see `docs/monday.md`), `check_pidog.sh`, `dog_hello.py`, `dog_gesture.py`, `dog_sweep.py`, `make_voice.py`, `llm_classify.py`, `train.py`, `evaluate.py`, `check_onnx.py` (see `docs/dog-session.md`) |
| `tests/` | `python3 -m unittest discover -s tests -t .` |
| `labels.json` | catalogue of the labels (13), the presets, the colour names and the dataset classes of each label; the bins (a colour + one or several classes) are chosen in `.env` (`BINS`) |

## Start

```bash
cp .env.example .env            # fill in only what you need; .env is never committed
set -a; . ./.env; set +a        # every script reads its settings from the environment
bash scripts/check_pidog.sh | tee docs/check_pidog_report.txt     # read-only check of the PC set-up
python3 scripts/check_prereqs.py                                  # prerequisites (exit code 1 if something is missing)
python3 -m unittest discover -s tests -t .                        # tests
```

Docker (PC only; the dog has no Docker): see "Run with Docker" below.

## Run with Docker (PC only)

```bash
docker compose run --rm check                     # verify all prerequisites
docker compose up app                             # CAMERA=folder works without a camera (needs app.py, sprint 2)
docker compose -f docker-compose.yml -f docker-compose.webcam.yml up app   # with the webcam
```

Webcam in WSL (PowerShell as administrator, once per plug-in): `usbipd list`, `usbipd bind --busid <BUSID>`,
`usbipd attach --wsl --busid <BUSID>`; then in WSL `ls -l /dev/video0`. If it is missing, the WSL kernel has no
UVC/V4L2 drivers: use `CAMERA=folder` meanwhile.

## Training and evaluation (PC only, sprint 2)

The classes are the active classes of `.env` (`BINS`) plus `inconnu` (not sure). The public photos (`DATA_DIR/external/`, see `docs/datasets.md`)
are TRAINING photos only; 20 % of them are kept aside as a PROVISIONAL validation (`models/validation.csv`), which is not the test.
The test is made of own photos of the dog camera in `test_photos/<class>/` that the model never saw (spec section 12).

```bash
# once: PyTorch for the CPU in the project environment (about 200 MB; the Pi and the Docker image never get it)
uv pip install --python .venv313/bin/python torch torchvision --index-url https://download.pytorch.org/whl/cpu
uv pip install --python .venv313/bin/python onnx scikit-learn matplotlib

set -a; . ./.env; set +a
.venv313/bin/python scripts/train.py --dry-run                        # counts per class, nothing is trained
.venv313/bin/python scripts/train.py --epochs 1 --max-per-class 50    # smoke test, a few minutes
.venv313/bin/python scripts/train.py                                  # the real training -> models/recycling.onnx, models/classes.json
python3 scripts/check_onnx.py                                         # TG-64: onnxruntime only, no torch
python3 scripts/evaluate.py --csv models/validation.csv               # provisional validation -> docs/reports/evaluation_validation.md
python3 scripts/evaluate.py --folder test_photos                      # the real test, once the own photos exist (TG-68)
```

Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg. Two models, with and without the CRAB photos (use agreement: not in Git, the model `models/all/` stays on the PC and is not committed, see `docs/datasets.md`; zips in `data/crab/`):

```bash
python3 scripts/prepare_crab.py --dry-run                               # counts per class, writes nothing
python3 scripts/prepare_crab.py                                         # crops -> $DATA_DIR/crab_crops
.venv313/bin/python scripts/train.py --out models/old                   # public + own photos only
.venv313/bin/python scripts/train.py --out models/all --extra-dir "$DATA_DIR/crab_crops/train"
.venv313/bin/python scripts/compare_models.py --model old=models/old --model all=models/all \
    --public-csv models/validation.csv --crab-val "$DATA_DIR/crab_crops/val" --own data/raw   # -> docs/reports/model_comparison.md
```

With own photos of the dog camera (`data/raw/<class>/` -> `python3 scripts/split_dataset.py` -> `data/train/` and `test_photos/`):

```bash
.venv313/bin/python scripts/train.py --out models/own --own-repeat 5 --aug strong --workers 8      # own photos counted 5 times, public photos degraded like the dog camera
.venv313/bin/python scripts/calibrate.py --model-dir models/own --public-csv models/validation.csv --own test_photos --write   # temperature + suggested CONF_THRESHOLDS
.venv313/bin/python scripts/evaluate.py --model models/own/recycling.onnx --classes models/own/classes.json --folder test_photos
python3 scripts/export_dataset.py                                       # photos corrected in the page -> dataset_export/ (retraining)
```

`models/classes.json` records the training settings, the number of photos per class and the library versions (TG-65). Network:
MobileNetV3-Small pretrained on ImageNet, all layers fine-tuned, seed 42.

## Test report (status 2026-12-29)

What was tested, how, and what is still open. Figures come from `docs/reports/model_comparison.md` and `docs/reports/calibration.md`; the acceptance
criteria are in `docs/validation.md`. **Nothing here was measured on the dog moving: the dog is at the school until 2027-01-04.**

**Code (PC).** 268 unit tests (`PYTHONPATH=src python3 -m unittest discover -s tests -t .`) cover the decision rule, the limits per class, the whole chain in
simulation (`[SIM]` lines), the log and the corrections, the export, the Taiga tools, the checks for secrets and for people in photos, and the rule that the
legs never move (`tests/test_no_legs.py`). They run without the dog.

**Classifier.** MobileNetV3-Small, five classes plus `inconnu`, exported to ONNX (6 ms per photo on the Pi, measured). Training data: RealWaste and TrashNet
(public) and own photos; the test set is split **by object** (all photos of one object are on the same side) and the model never sees it.

| Test | Photos | Accuracy | Not sure | Accuracy of the sure answers |
|---|---|---|---|---|
| Public validation (provisional, clean photos, limit 0.80) | 1456 | 0.840 | 0.392 | 0.980 |
| Own photos with the dog camera (limit 0.80) | 46 | 0.217 | 0.674 | 0.667 |

**What this says, honestly.**
- The model is good on clean public photos and **weak on the dog camera**: the public photos (landfill, white background) do not look like the camera of the dog.
  With 46 photos of few objects, the second figure is a warning, not a precise measure.
- With the limit at 0.80 the dog says "not sure" for two photos out of three. Lowering the limit answers more often but puts more objects in the wrong bin
  (measured on the 46 photos with the first model: about 17 % wrong bins at limit 0.40). Calibration (temperature T = 0.78, expected calibration error 0.040 to
  0.008) was fitted on public and own photos together, so its suggested limits (about 0.40) are **not adopted**: the dog photos need a higher limit.
- A second model trained with CRAB photos (use agreement, `docs/datasets.md`) does better on plastic and metal crops from the company, not on the dog camera
  (0.239 on the 46 photos), and is **not** the model of the demo: the demo runs `models/recycling.onnx`, trained without those photos.

**Not tested yet (dog).** Head angles per bin (`BIN_YAWS` are not calibrated and the sign of the yaw is not confirmed by eye), the whole gesture (turn, say, wag, tilt),
`DogCamera` with picamera2, the finger snaps, the 5-minute rehearsal (planned 2027-01-06). Each is a line "not tested" in `docs/validation.md`.

**Next.** Photos taken with a phone at the height of the dog (`docs/photo-protocol.md`), a second model trained with them, calibration on own photos only
(`scripts/calibrate.py --on own`), the limits per class chosen with the owner (AC-13), then this report is updated with the new figures. Day one with the dog:
`docs/day-one.md`.

## Other algorithms, the school LLM and the presentation

- `python3 scripts/compare_algos.py` compares the project's model with classic features + SVM (and frozen CNN + SVM when torch is installed) on the same held-out photos; the report `docs/reports/algo_comparison.md` holds numbers only. First signal (public TrashNet photos only, 515 photos): model 0.924, classic features + SVM 0.682; the run on all photos and on the dog photos is still to do (`./scripts/monday.sh algos`).
- `./scripts/monday.sh llm` asks the school server to sort the same photos (school-fast, school-general); the series of `school-general` is still to redo.
- `docs/presentation/` holds the markdown files for the 5-minute demo slides; `docs/guide_checklist.md` compares the repository with the Student Guide.

## Run the application

```bash
set -a; . ./.env; set +a
python3 app.py --check        # builds everything, prints the settings (camera, gesture, bins, limits), starts nothing
python3 app.py                # page on http://localhost:$PORT (8101): picture, decision + percentage, head drawn, log, reset button
python3 app.py --once         # one round on the console
```

One round = frame -> locate the object on the plain background -> centre it by head yaw (at most 5 moves) -> photo -> head home ->
classify (`models/recycling.onnx`) -> decision (limit per class) -> head to the bin, voice, tail (or tilt and "not sure") -> log
(`logs/log.jsonl` + `logs/photos/`, kept out of Git). No object: nothing moves, nothing is logged. `Esc` (page or ssh terminal) or the
button = back to the start position. "Clear the log and start again" moves the log to `logs/archive/` and restarts the folder walk. `CAMERA=folder` walks `test_photos/` (needs photos), `webcam` the PC webcam, `dog` the dog camera.
`GESTURE=sim` prints `[SIM]` lines and draws the head; `GESTURE=dog` (Pi only, `PIDOG_STATUS=available`, owner present, Buddy stopped) drives
head and tail through `scripts/dog_parts.py`: **the legs never move**. Settings: spec section 6 (`MODEL_DIR`, `LOG_DIR`, `CENTRE_PX_PER_DEG`,
`CENTRE_TOLERANCE_PX`, `TILT_ROLL`). On the dog: `./todo_wsl.sh app-copy` (application and `dog.conf`, never `.env`), `app-once` (dog camera, nothing moves), `app-run` (head and tail, after you type `go`); order of the first day: `docs/day-one.md`. Not done yet: the vertical centring (pitch sign not verified), finger-snap reset.

## Rules in one minute

- Commits: `TG-<ref> short text` (ref = Taiga number). Version tags `X.Y.Z` (1.0.0 environment, 1.1.0 spec, 1.2.0 model, 1.3.0 on the dog, 2.0.0 demo).
- All text files use LF, no CR (`.gitattributes`). Develop in WSL, in the Linux file system (not `/mnt/c`).
- No secret in Git. Everything configurable is in `.env`.
- The dog: ask the owner first; it moves only with the owner standing next to it (never by ssh or VPN alone); at the end of a turn `Ctrl+C` and the owner checks that the dog is lying down; `scripts/pidog_status.sh get`; no movement without an explicit "go". Speed <= 60, yaw -35..35, pitch -20..20; the legs never move (one leg servo is burnt): head and tail only, through `scripts/dog_parts.py`, never `Pidog()`.
