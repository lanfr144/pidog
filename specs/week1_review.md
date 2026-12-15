# Weekly review - Week 1 (2026-12-03 to 2026-12-09)

Sprint 1 - Set up and collect. Checkpoint: spec approved.
STATUS: DRAFT written on 2026-12-05 from the files prepared that day. The owner completes it on 2026-12-09:
the "Done?" column below says what is written; nothing is "pass" until the owner has run it.

## 1. Planned vs done

How to fill it: the last column is for the owner. Put an `x` between the brackets (`[x]`) only when every task of the story is ticked in `specs/tasks.md` and its check has been run; otherwise leave `[ ]` and write in "Remaining" what is missing. Points done = the sum of the points of the stories with `[x]`.

| Story | Pts | Tasks closed in Taiga (export 2026-12-11) | Remaining before the story is complete | Done? |
|---|---|---|---|---|
| #9 PC environment | 2 | TG-10, 11, 12, 13, 14 | none | [x] |
| #15 workspace on the dog | 3 | TG-16 to TG-21, TG-159 | none: the smoke test ran on 2026-12-11 with head and tail only (see `docs/environment-dog.md`) | [x] |
| #22 Git and Taiga | 5 | TG-23, 24, 25, 26, 191 | none: TG-27 closed with fix32 (`TG-<ref>` commit rule, `CLAUDE.md`) | [x] |
| #28 availability flag | 2 | TG-29, 30, 31, 32 | none | [x] |
| #33 principles | 2 | TG-34, 35 | none: TG-36 closed with fix32 (`docs/approvals.md`) | [x] |
| #37 spec | 5 | TG-38, 39, 40, 41, 42 | none: v2.6 accepted by the teacher on 2026-12-10 (3.5/4); v2.7 and v2.8 follow | [x] |
| #43 plan and tasks | 3 | TG-44, 45, 46 | none: TG-47 this review | [x] |
| #48 categories | 2 | TG-49, 50, 51 | none | [x] |
| #52 photos | 8 | TG-53, 55 | TG-54 own photos of real waste, at least 10 objects per class (the owner has no waste at hand yet); TG-56 check for people on those photos | [ ] |
| #57 Buddy and example | 2 | TG-58 | TG-58 done (2026-12-15); TG-59 (run Buddy once) and TG-60 (one example) are not run: Buddy and the examples create `Pidog()` and move the legs, a leg servo is burnt (Needs Info + Blocked) | [ ] |
| #160 Docker | 5 | TG-161, 162, 163, 164, 165, 166 | none: `check` passes (34 OK) and reports a removed package (`requests`, exit code 1, 2026-12-15) | [x] |

Points planned: 39 (stories of sprint 1). Points done: 29 of 39 on 2026-12-15 (#9 = 2, #15 = 3, #22 = 5, #28 = 2, #33 = 2, #37 = 5, #43 = 3, #48 = 2, #160 = 5). Not done: #52 (8 points: own photos of real waste, the owner has no waste at hand yet) and #57 (2 points: TG-59 and TG-60 need the legs, a leg servo is burnt). Tasks counted from the Taiga export of 2026-12-11 (commit `c40101b`) and the owner's closings of 2026-12-15.

## 2. Tests on the PC and on the dog

Results of 2026-12-07 and 2026-12-08 (logs stay on the PC, never in Git: they hold the school key and addresses).

| Part | PC | Dog | Remark |
|---|---|---|---|
| Unit tests (config, bins, split, fetch, export, LLM check, photos, deployment) | 89 tests OK on Python 3.13 (`.venv313`, WSL); 88 OK on the system Python 3.12 | not applicable | the 3 tests that import `pytest` need `requirements-dev.txt` |
| Prerequisites (`check_prereqs.py`) | ran, 0 missing; lists the 3 bins and the 5 classes | pass (Monday 2026-12-07, `scripts/monday.sh dog`, steps D1 to D7b) | Docker run still to do (needs the school PC) |
| Dog: SSH, camera, speaker, microphone, sound direction | not applicable | pass (2026-12-07/08): WAV chosen (the school TTS refused MP3); photo size 640x480; the microphone hears two finger snaps | measures in `docs/environment-dog.md` |
| LLM: school server and external (Claude API) | `check_llm.py` pass: external models OK, route `school`; the school server is reachable from the school only | not applicable | the first "key refused" was a wrong request format (fixed); the key is in `.env`, never in Git |
| Public photos | TrashNet (2,527) and RealWaste (4,752) downloaded; 5,482 photos copied to `labelled/`, 0 empty file: paper 1,094, cardboard 864, glass 921, plastic 1,403, metal 1,200 | not applicable | 1,797 other photos kept for the class `inconnu` (sprint 2) |
| Own photos with the dog camera | script `scripts/dog_photos.sh` tested (dry run and real run) | 1 glass object so far | at least 10 different objects per class still to take at school |
| Git and security checks | `check_env_sync.py`: 35 names in sync, no password; `check_secrets.py`: nothing found; history rewritten (private addresses removed) and pushed, tag 1.0.0 | not applicable | the old GitHub token must be revoked |
| `check_no_people.py` | negative case only (positive detection needs OpenCV 4.x); run on the 3 first dog photos: 0 flagged | not applicable | use `/usr/bin/python3` (has `cv2`) |
| Taiga export script | tested on a small data set; first real export still to run | not applicable | needs `TAIGA_TOKEN` in `.env` (or the token typed at the terminal) |

## 3. What changed in the spec this week

| File | Change | Why | Commit |
|---|---|---|---|
| spec.md | v2.1 to v2.4: dog measures, snaps through the microphone, 3 bins, external LLM as a fallback | teacher's review, Monday tests | change log of spec.md, section 16 |
| spec.md | v2.5: port 8101 (first student) | the guide gives 8101 | `61906df` |
| spec.md | v2.6: a bin has a colour and one or several classes (`BINS`); cardboard goes with paper if there is no cardboard bin; unknown object = "not sure" | the teacher prints 3 bins; the assignment is a setting | `29bdcdc`, `389c8fa` |
| spec.md | v2.8: one leg servo is burnt, legs never move; head and tail only; real `Pidog()` refused; tilt by head roll | owner's report of 2026-12-10 | fix31 |
| spec.md | v2.7: demo day uses only the school LLM server (`DEMO=1`, AC-21); external LLM accepted for tests only; open point 11 closed | the teacher's mail of 2026-12-10 (v2.6 accepted, 3.5/4) | fix25 |

## 4. Problems and risks

- The dog and the school LLM server were reachable on 2026-12-10 and 2026-12-11. One leg servo of the dog is burnt (unplugged): the legs never move, only head, tail and voice are used (spec v2.8). Risk: the first `--go` on 2026-12-10 ran old scripts that create `Pidog()` and sent angles to the legs; fixed by copying the new scripts and by the guard in `create_pidog()`.
- The grading sheet now comes from the guide (`docs/teacher/`): 4 + 4 + 7 + 5 points. Deadline: specs sent to the teacher before Thursday 2026-12-10.
- Photos: public photos are ready (5,482 labelled); the own photos taken on 2026-12-11 were test shots without real waste and are deleted; own photos (at least 10 objects per class) and the example photos from the sorting company (meeting Thursday 2026-12-17, 16:00) are still to come.
- Answered by the teacher on 2026-12-10: the external LLM is accepted for tests only; on demo day only the internal servers are allowed. Still open: his agreement on the demo date (Thursday 2027-01-07).

## 5. Next week (sprint 2)

See `plan.md`. Checkpoint: trained model and the simulation (mock dog, head drawn on the page) running on the PC.
