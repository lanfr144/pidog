# Plan

Status: DRAFT 2026-12-05 - Taiga: story #43. This plan follows `spec.md`; if they disagree, the spec is right and this file is fixed.

## 1. Architecture (layers)

```
camera -> locator -> classifier -> decision -> actuator -> log/web
```

| Layer | Module (`src/pidog_recycling/`) | Job | Variants |
|---|---|---|---|
| settings | `config.py` (done) | `.env` + `PIDOG_STATUS` -> `Settings` | - |
| camera | `camera.py` | `grab() -> image` | webcam, folder of photos, dog camera |
| locator | `locator.py` | largest object on a plain background, its offset from the centre | later: a detector |
| classifier | `classifier.py` | image -> probability per label (ONNX Runtime, CPU) | school server (experiment only) |
| decision | `decision.py` | spec section 7 (limit per bin, `ask` or `residual`) | - |
| actuator | `actuators/` (`screen.py`, `dog.py`, `arm_http.py`) | `act(decision)`, `reset()` | the 3 modes of spec section 3 |
| log | `logstore.py` | `log.jsonl` + photos, correction, export | - |
| web | `web.py` (Flask) | page, video, log table, reset button | - |
| entry | `app.py` | wires the layers from `Settings` | - |

Rules: a layer only knows the interface of the next one; only `actuators/dog.py` imports `pidog` / `robot_hat`; the
PC never imports them (they read `/proc/device-tree`, Pi only).

Layout asked by the Student Guide (first prompt of the AI assistant), adapted: `app.py` (glue code and web page, setting `PORT`),
`camera.py` (`CAMERA=dog|webcam|folder`), `classifier.py` (photo in, label and probability out), `gesture.py`
(`GESTURE=dog|sim`, later the arm), `specs/`, `data/` (training photos, one folder per category), `test_photos/`,
`models/recycling.onnx`, `requirements.txt`, `.env.example`. Here the modules live in `src/pidog_recycling/` and
`app.py` is at the repository root; `actuators/` in the table is what the guide calls `gesture.py` (one file or a small package).

## 2. Technical choices

| Topic | Choice | Why / alternative |
|---|---|---|
| Language | Python 3.12 (system `/usr/bin/python3`) | same on PC and Pi; no conda |
| Web | Flask | small, didactic |
| Images | OpenCV (headless 4.x) | camera, crop, plain-background locator |
| Classifier | small pre-trained CNN fine-tuned on the PC, exported to ONNX | CPU only on the Pi; alternative: classic features + SVM if data is too small |
| Docker | PC only (`python:3.12-slim`) | the Pi has no Docker; one command checks prerequisites |
| Packages | `requirements.txt` = what the Pi lacks (flask, requests); `requirements-pc.txt` adds numpy, OpenCV, onnxruntime, Pillow, openai (PC and Docker) | the Pi already has OpenCV, onnxruntime, picamera2, pidog from the system; `pip install -r requirements.txt` in the Pi venv must not replace them |
| Voice | MP3 files + `mpg123 -q` | `speak()` needs `sudo` |
| Taiga | exported to `docs/taiga/` + `specs/tasks.md` by `scripts/export_taiga.py` | specs and tasks stay in Git |

## 3. Sprints and checkpoints

| Sprint | Dates | Stories / points | Checkpoint |
|---|---|---|---|
| 1 Set up and collect | 2026-12-03 to 2026-12-09 | 11 / 39 | spec approved; environment checked; photo protocol ready |
| 2 Train and test | 2026-12-10 to 2026-12-16 | 8 / 35 | model trained; chain runs on the PC with the on-screen head turn |
| 3 Put it on the dog | 2026-12-17 to 2026-12-30 | 11 / 54 | runs on the dog (daily slot in the classroom; school closed 12-19 to 01-03, no dog) |
| 4 Finish and show | 2026-12-31 to 2027-01-06 | 5 / 13 | ready for the 5-minute demo (only 2027-01-04 to 01-06 are working days) |
| Demo | Thursday 2027-01-07 (week 4 of the guide; owner, 2026-12-05) | | |

Guide checkpoints (one per week): week 1 Thu 2026-12-03, week 2 Thu 2026-12-10, week 3 Thu 2026-12-17, no session on 2026-12-24 and 2026-12-31, week 4 Thu 2027-01-07.
**Deadline from the guide:** `specs/` (principles, spec, plan, tasks) sent to the teacher after week 1, before the start of the second session (Thursday 2026-12-10), and approved before any application code is generated.

Versions (tags): 1.0.0 environment, 1.1.0 spec, 1.2.0 model, 1.3.0 on the dog, 2.0.0 demo.

## 4. Test plan (PC first, then the dog)

| Part | PC test | Dog test |
|---|---|---|
| config and flag | unit tests | `check_prereqs.py` on the Pi (read-only) |
| camera | webcam / folder | dog camera photo (read-only) |
| classifier | test set, confusion matrix | same model file, timing on the Pi |
| decision | unit tests for spec 5.1, 5.2, 5.10 | - |
| actuator | screen drawing | head turn with owner "go", then tail, voice |
| reset | `Esc`, button | snaps (if possible), `Esc`, button; dog ends lying down |
| log and correction | corrected photo appears under its label | same |

Acceptance criteria AC-01 to AC-16 (spec section 13) are the checklist of these tests; the weekly review ticks them.

A task is done when its PC test passes; a story is done when its dog test passes or the dog was unavailable and this is written in the weekly review.

### Existing simulation tooling (`src/pidog_app/`)

Before the specs existed, a first WSL simulator of the PiDog API was written: `MockPidog`, `MockVilib`, the factory `create_pidog()` / `get_vilib()` / `is_raspberry_pi()`, a capability table, named behaviours and the list of valid actions (including `tilting_head_left`), with `examples/demo_wsl.py` and `scripts/inspect_pidog.py`. It contains no recycling logic. It is kept as environment tooling and reused: `GESTURE=sim` and `actuators/dog.py` obtain their dog object from `create_pidog()`, so the same code runs on the PC (mock) and on the Pi (real library). It was committed before the specification was approved; it is not part of the graded application and every new behaviour is written against the spec, not against this code. Its old `.env` names are replaced by the names of spec section 6.

## 5. Demo script (5 minutes)

The guide asks for: items the dog has never seen, 1 minute on how the classifier was trained and what to improve, and the comparison of the two students' accuracies.

1. Start: dog lying down, page open on the PC (30 s).
2. Items never seen, chosen by the teacher: the dog turns, says the bin, wags (1 min 30).
3. An unclear item: the dog tilts its head and says it is not sure; correct it in the page (45 s).
4. Press reset (snaps or `Esc`); the dog lies down (15 s).
5. How it was trained (1 min): data, split by object, precision/recall per bin, limit per bin, what I would improve.
6. Comparison with the other student's accuracy and with the school model (45 s).
7. Questions: the teacher picks any part of the code; every line that moves a motor can be explained.
8. Fallback if the dog or the network fails: the PC simulation with the same objects, and a recorded video.

## 6. Risks

| Risk | Answer |
|---|---|
| School closed 2026-12-19 to 2027-01-03 (no dog) | daily dog slots until 2026-12-18, first dog tests the day after the specs are approved; during the closure only PC work (retraining, evaluation); calibration 2027-01-04 to 2027-01-06 |
| Webcam not visible in WSL | `check_prereqs.py`; `CAMERA=folder` |
| Finger snaps cannot be detected | `Esc` and web button |
| Too few clean photos, especially Residual | collection starts now; sorting company photos as extra |
| Model too slow on the Pi | measure early; smaller model |
| Network at the demo | hotspot; recorded video |
| Sprint 3 overloaded (54 points) | move tasks to sprint 4 (13 points) |

## 7. Definition of done

Spec updated if behaviour changed; tests pass on the PC; dog test done or recorded as unavailable; commit `TG-<ref> ...`; Taiga task closed; weekly review updated.
