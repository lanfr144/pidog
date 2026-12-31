# Validation matrix (spec section 13)

Status 2026-12-29. One line per acceptance criterion: what proves it on the PC, and what is still open on the dog.
"PC OK" = the named test passes (`PYTHONPATH=src python3 -m unittest discover -s tests -t .`, 268 tests). "Dog" stays **not tested**
until the dog is back at the school (2027-01-04) and the owner gives the "go": nothing in this file is claimed for the dog before that.
Taiga: TG-122, TG-123.

| Id | PC | Evidence on the PC | Dog (live) |
|---|---|---|---|
| AC-01 decision by limit | OK | `tests/test_chain.py` (decision), `tests/test_config.py` | not tested (tilt roll 16 degrees was measured alone) |
| AC-02 limit per class | OK | `tests/test_config.py` | `check_prereqs.py` on the Pi: to run |
| AC-03 sure: head, voice, tail, back | OK in simulation | `tests/test_chain.py`, `[SIM]` lines, page | **not tested**: yaw angles per bin not calibrated |
| AC-04 not sure: tilt and say it | OK in simulation | `tests/test_chain.py` | **not tested** (whole gesture) |
| AC-05 no object: nothing happens | OK | `tests/test_chain.py` (empty background) | not tested |
| AC-06 safety limits | OK | `tests/test_config.py`, `tests/test_dog_head.py` | read the limits in the start line: to do |
| AC-07 reset, no leg command | OK | `tests/test_chain.py`, `tests/test_no_legs.py` | **not tested**; finger snaps not built (Esc and button are) |
| AC-08 log with photo | OK | `tests/test_chain.py` | photo from `DogCamera` (picamera2): **not tested** |
| AC-09 correction saved under the right class | OK | `tests/test_chain.py`; `train.py` reads `data/corrections/` since fix49 | not applicable |
| AC-10 export for retraining | OK | `tests/test_calibration.py` (export, archive, twice) | not applicable |
| AC-11 `PIDOG_STATUS` | OK | `tests/test_status_script.py`, `tests/test_config.py` | not applicable |
| AC-12 robot arm | OK | `tests/test_chain.py` (fake server) | no arm |
| AC-13 evaluation and report | **partial** | `scripts/evaluate.py` (`tests/test_classifier_tools.py`); public validation 0.84, 46 dog photos 0.22 (`docs/reports/model_comparison.md`) | same model file, 6 ms on the Pi |
| AC-14 no people in photos | OK | `tests/test_check_no_people.py` | to run on the phone photos before they enter `data/` |
| AC-15 no secret in Git | OK | `check_secrets.py`, `check_env_sync.py`, their tests | to run before every commit |
| AC-16 5-minute demo rehearsal | **open** | script in `docs/demo.md`; rehearsal planned 2027-01-06 | not rehearsed |
| AC-17 centring by head | OK in simulation | `tests/test_chain.py` | **not tested**: sign of the yaw (positive = scene to the right) not confirmed by eye |
| AC-18 bins and classes configurable | OK | `tests/test_config.py` | active labels in the start line: to read |
| AC-19 `PIDOG_STATUS` and `LLM_STATUS` | OK | `tests/test_config.py`, `tests/test_check_llm.py` | not applicable |
| AC-20 public datasets | OK | `tests/test_fetch_datasets.py`; real download done | not applicable |
| AC-21 demo day, school LLM only | OK | `tests/test_check_prereqs_demo.py` | `DEMO=1` check on the Pi before the demo: to do |
| AC-23 end of turn: dog lying down, owner next to it | OK for the reminders | `tests/test_make_dog_env.py` (text of the reminders in `todo_wsl.sh` and `todo_pidog.sh`) | the look of the owner at the end of a turn: **not done yet** (dog at school) |
| AC-24 day one in two commands (`monday.sh day1`, `todo_wsl.sh move-session`) | OK with stub dog scripts | `tests/test_day1_move.py` | the real run next to the dog: **not done yet** |
| AC-22 dog.conf and deployment | OK | `tests/test_make_dog_env.py` (allowed names, no secret, `.env` never copied, `go` before the real gesture) | `app-once` (nothing moves) then `app-run`: **not run yet**, `DogCamera` untested on the Pi |

## What is not proved yet

1. **AC-13**: no final test set. The spec asks for photos the model never saw, taken with the dog camera; there are 46 so far, and none of
   the owner's phone photos yet. The numeric targets of `plan.md` (AC-13: "fixed in the plan after the first model") are **not written**:
   the owner has to decide them once the second model exists (proposal in the report: share of wrong bins among the sure answers, share of
   "not sure", accuracy per class).
2. **AC-03, AC-04, AC-07, AC-08, AC-17**: all depend on the dog and the owner's "go" (calibration days 2027-01-04 to 2027-01-06).
3. **AC-16**: the rehearsal.

Weekly reviews: week 1 is written (`specs/week1_review.md`); weeks 2 and 3 are missing (TG-70, TG-120) and need the owner's
account of what was checked with the teacher, so they are not invented here.
