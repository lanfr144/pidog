# Weekly review - Week 1 (2026-12-03 to 2026-12-09)

Sprint 1 - Set up and collect. Checkpoint: spec approved.
STATUS: DRAFT written on 2026-12-05 from the files prepared that day. The owner completes it on 2026-12-09:
the "Done?" column below says what is written; nothing is "pass" until the owner has run it.

## 1. Planned vs done

| Story (TG-ref) | Files prepared (2026-12-05) | Still to do by the owner |
|---|---|---|
| #9 PC environment | `docs/environment-pc.md`, `requirements*.txt`, `.env.example`, `scripts/check_pidog.sh` | run `check_pidog.sh`, save the report in `docs/` |
| #15 workspace on the dog | `docs/environment-dog.md` (template), `requirements-dog.txt` | all [DOG] tasks (dog unavailable on 2026-12-05) |
| #22 Git and Taiga | `.gitignore`, `.gitattributes`, `docs/git-workflow.md`, `scripts/export_taiga.py` | remote, first export, tag 1.0.0 |
| #28 availability flag | `scripts/pidog_status.sh`, `src/pidog_recycling/config.py`, tests | place the flag on the Pi (TG-32) |
| #33 principles | `specs/principles.md` | teacher approval (TG-36) |
| #37 spec | `specs/spec.md` | teacher approval (TG-42) |
| #43 plan and tasks | `specs/plan.md`, `specs/tasks.md`, this review | complete this review on 2026-12-09 |
| #48 categories | `labels.json` (yaw angles are a first estimate) | 3 bins by default (spec v2); confirm the 3 categories and colours with the teacher |
| #52 photos | `docs/photo-protocol.md`, `scripts/split_dataset.py`, `scripts/check_no_people.py` | take the photos (TG-54), split (TG-55), check (TG-56) |
| #57 Buddy and example | none (needs the dog) | TG-58 to TG-60 |
| #160 Docker | `Dockerfile`, compose files, `scripts/check_prereqs.py`, README section | run the test of TG-164 (needs Docker) |

Points planned: 39 (stories of sprint 1). Points done: <owner, 2026-12-09>.

## 2. Tests on the PC and on the dog

| Part | PC | Dog | Remark |
|---|---|---|---|
| config.py, pidog_status.sh, split, export (unit tests) | pass in WSL (`python3 -m unittest discover -s tests -t .`, 83 tests OK on 2026-12-08) | not applicable | |
| check_prereqs.py | ran once, 0 missing | pass (Monday 2026-12-07, steps D1 to D7b of `scripts/monday.sh dog`) | Docker run still to do |
| Dog: SSH, camera, speaker, microphone, sound direction | not applicable | pass (2026-12-07/08; WAV chosen; photo size 640x480; two finger snaps heard by the microphone) | logs in `logs/`, not in Git |
| LLM: school and external (Claude) | `check_llm.py` pass (external models OK, route school) | not applicable | key refused earlier = wrong request format, fixed |
| check_no_people.py | negative case only (positive detection needs OpenCV 4.x) | not applicable | |
| Taiga export script | tested on a small data set; first real export still to run | not applicable | needs `TAIGA_TOKEN` in `.env` (or the token typed at the terminal) |

## 3. What changed in the spec this week

| File | Change | Why | Commit |
|---|---|---|---|
| spec.md | first version | sprint 1 checkpoint | `TG-<ref>` (owner) |

## 4. Problems and risks

- Dog unavailable: all [DOG] tasks of sprint 1 are blocked until the owner says it is available.
- The grading sheet now comes from the guide (`docs/teacher/`): 4 + 4 + 7 + 5 points. Deadline: specs sent to the teacher before Thursday 2026-12-10.
- Photos: waiting for the sorting company (example photos and the object list).

## 5. Next week (sprint 2)

See `plan.md`. Checkpoint: trained model and the simulation (mock dog, head drawn on the page) running on the PC.
