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

## 4. Problems and risks

- The dog and the school LLM server are reachable at school only: the own photos and the Docker test are done there.
- The grading sheet now comes from the guide (`docs/teacher/`): 4 + 4 + 7 + 5 points. Deadline: specs sent to the teacher before Thursday 2026-12-10.
- Photos: public photos are ready; own photos (at least 10 objects per class) and the example photos from the sorting company (meeting Thursday 2026-12-17, 16:00) are still to come.
- Open points for the teacher: acceptance of the external LLM as a fallback only, and the demo date (Thursday 2027-01-07).

## 5. Next week (sprint 2)

See `plan.md`. Checkpoint: trained model and the simulation (mock dog, head drawn on the page) running on the PC.
