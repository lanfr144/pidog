# Demo guide (Thursday 2027-01-07, 5 minutes) - TG-150

Follows `specs/plan.md` section 5 and the Student Guide: items never seen, 1 minute on the training, the comparison of the two accuracies.
Rule of the day: `DEMO=1` (only the school LLM; `python3 scripts/check_prereqs.py` must say so), `PIDOG_STATUS=available`, Buddy stopped,
the dog put in place by hand (the legs do not move), objects on a plain background, never people.

## Before (Wednesday evening and the morning)
1. `git status` clean, `python3 -m unittest discover -s tests -t .` OK, `python3 scripts/check_secrets.py` OK.
2. `set -a; . ./.env; set +a; python3 app.py --check`: bins, yaws, limits as expected, `DEMO=1`.
3. Dog: no program holds the camera or the motors; photo taken; one full pass with the owner's "go" and a known object.
4. Objects for the demo: at least 8 never photographed (2 per kind), a plain sheet as background, one unclear item for the "not sure" case.
   The teacher may bring his own items: they are not in `data/` and not in `test_photos/`.
5. Fallback ready: `CAMERA=folder GESTURE=sim` on the PC with the same objects, and a video of a successful pass.

## During
| Time | What | What I say |
|---|---|---|
| 0:00 | Page open, dog in place | one sentence: camera, classifier, head to the bin, voice, tail |
| 0:30 | Teacher's items, one by one | the dog says the bin; I read the label and the percentage on the page |
| 2:00 | An unclear item | below the limit the dog tilts its head and says it is not sure; I correct it in the page, the photo goes to `data/corrections/` |
| 2:45 | `Esc` or the reset button | head and tail back to the centre |
| 3:00 | Training (1 min) | public photos plus own photos, split by object, MobileNetV3-Small to ONNX, the limit per class, accuracy per class and the main confusions (numbers from the final report), what I would improve (more own photos from the dog camera, other angles) |
| 4:00 | Comparison | my accuracy next to the other student's and to `school-general` (`docs/reports/llm_experiment*.md`) |
| 4:30 | Questions | any file; see the map below |

## CRAB (use agreement, `docs/datasets.md`)
- Say it once at the start of the training minute: "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."
- Show no CRAB image (no crop, no contact sheet) unless CRAB agreed by e-mail; the numbers of the comparison may be shown.
- The dog may run a model trained with the CRAB photos (decision 2026-12-31, spec 12): it comes from `models/dog/`, never from Git, and never leaves the school. `models/recycling.onnx` (in Git) is trained without them. Say which one runs when the teacher asks.

## After the demo
- `Ctrl+C`; look at the dog: it is lying down, head and tail centred (lay it down by hand if not); the owner is next to it the whole time.

## Honest limits (also in the README)
- The legs never move: the dog is put in place by hand; only head, tail and voice work.
- One object at a time on a plain background, about 35 cm; no object, nothing happens.
- The classifier learned from public photos and some own photos; it says "not sure" often on objects that look unlike its photos.
- The yaw angle of each bin is calibrated on the day, for the bins as they stand.

## Where the code is (for the questions)
| Question | File |
|---|---|
| How is everything joined? | `app.py` (`build()`, `--check`, `--once`), `src/pidog_recycling/pipeline.py` (`run_once`: frame, locate, centre, classify, decide, act, log) |
| Camera: dog, webcam, folder | `src/pidog_recycling/camera.py` (`make_camera`, setting `CAMERA`) |
| Where is the object, how is it centred | `locator.py`, `pipeline.py` (at most 5 head moves) |
| Picture in, class and probability out | `classifier.py` (ONNX Runtime, softmax, temperature), `imageprep.py` (resize 256, centre crop 224) |
| Sure or not sure | `decision.py` (limit per class from `CONF_THRESHOLDS`), `config.py` |
| **Which line moves a motor** | `scripts/dog_parts.py` (`HeadTail.head_to`, `wag`, `centre`: clamp of yaw, pitch and speed, `robot_hat.Robot`), called only by `DogActuator` in `gesture.py`; `tests/test_no_legs.py` proves no leg command exists |
| Limits and safety | `config.py` (speed at most 60, yaw -35..35, pitch -20..20; `.env` can only lower them) |
| Log and correction | `logstore.py`, `web.py` (`/api/correct`), `scripts/export_dataset.py` |
| Training and evaluation | `scripts/train.py`, `scripts/evaluate.py`, `scripts/calibrate.py` |
