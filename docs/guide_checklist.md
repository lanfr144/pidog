# Student Guide checklist: what is done and what is not (status 2026-12-31)

Built by reading the whole Student Guide (`docs/teacher/student_guide.md`, kept out of Git by `.gitignore`) against the repository. Status:
**done** = in Git and tested on the PC; **partly** = some of it; **not done** = nothing yet. Nothing is marked "done on the dog" unless it ran on the dog.

## 1. What the application does
| Guide | Status | Evidence / what is missing |
|---|---|---|
| A camera shows a piece of rubbish | partly | `CAMERA=folder\|webcam` done; `CAMERA=dog` (`DogCamera`, picamera2) never run: day one step B |
| The classifier names the class and how sure it is | done | `classifier.py`, ONNX, 6 ms on the Pi |
| Sure enough: head to the bin, says its name, wags its tail | partly | simulation done (`[SIM]` lines); on the dog only single parts were tried (12-11, 12-17); `BIN_YAWS` not calibrated: day one D2 |
| Not sure: the dog tilts its head and says so | partly | simulation done; `TILT_ROLL=16` measured; the whole gesture not run on the dog |
| Web page: video, decision, log, correction saved in the training data | done (PC) | `web.py`, `tests/test_chain.py`; on the dog not run |
| 3 to 6 categories matching the school's bins; objects only, never people | done | 5 classes + `inconnu`, 3 bins; `check_no_people.py` |

## 2. Layers and layout
| Guide | Status | Evidence |
|---|---|---|
| Camera / classifier / gesture, each real and simulated, one setting | done | `camera.py`, `classifier.py`, `gesture.py`, `app.py` (in `src/pidog_recycling/`; the guide's flat layout is equivalent) |
| `specs/`, `data/`, `test_photos/`, `models/`, `requirements.txt`, `.env.example` | done | repository root |

## 3. Spec-driven process (4 points)
| Guide | Status | Evidence / what is missing |
|---|---|---|
| principles, spec, plan, tasks exist and agree | done | `specs/` (spec v2.17) |
| Sent to the teacher after week 1, approved before the code | done | spec v2.6 accepted 3.5/4 (teacher's mail of 2026-12-10) |
| The spec changed before the code did | done | spec commit before each code commit since v2.15 (check the history before the demo) |
| Every task has a check and a commit | partly | the application chain was committed in one block on 2026-12-27 (`specs/week2_review.md`); one commit per task with `TG-<ref>` from now on |
| The weekly pass or fail review is written | partly | week 1 done; weeks 2 and 3 written late on 2026-12-29 (the owner reads them); **week 4 (TG-154) not written** |

## 4. Data and classifier (4 points)
| Guide | Status | Evidence / what is missing |
|---|---|---|
| Enough varied photos of your own | **not done** | 46 dog-camera photos of few objects; phone photos at the dog's height to take (target 50 per class, 10 objects per class, `docs/photo-protocol.md`); the second set of about 2000 photos is from another company: its terms first |
| A separate test set the model never saw (about a fifth, split by object) | done | `split_dataset.py`, `test_photos/` |
| Accuracy per category and the main confusions reported and explained | partly | `docs/reports/model_comparison.md`, README table (two rows); to redo with the second model and the own photos |
| Compare classifiers (plan: "classic features + SVM" as an alternative) | partly | `scripts/compare_algos.py` written and run on TrashNet only; the full run on all photos and on the dog photos is `./scripts/monday.sh algos` on the PC |
| First turn on the dog: photos with its own camera | done (few) | 46 photos on 2026-12-17 |

## 5. Run it on the dog (steps 1 to 5 of the guide)
| Step | Status | Evidence / what is missing |
|---|---|---|
| 1 nobody uses the dog; Buddy asleep | not done | `./todo_wsl.sh remote procs` in `monday.sh day1` |
| 2 copy the project to the Pi | partly | scripts and model copied (`todo_wsl.sh copy`); the application: `app-copy`, never run |
| 3 first time: venv with `--system-site-packages` and `pip install -r requirements.txt` on the Pi | **not done** | the guide says to do it once; our `app-copy` copies the code, the venv step is not in `todo_wsl.sh`: to check on day one (`docs/day-one.md` step B) |
| 4 start `CAMERA=dog GESTURE=dog PORT=8101 python app.py` | not done | `todo_wsl.sh app-run` after `move-session` |
| 5 Ctrl+C, the dog is lying down, README says what was tested | done in the tools | reminders and AC-23; real check to do |

## 6. How to move the dog; the school AI server
| Guide | Status | Evidence / what is missing |
|---|---|---|
| Head yaw -35..35, pitch -20..20, speed at most 60; one yaw per bin calibrated | partly | limits enforced and tested; calibration: `todo_wsl.sh move-session` |
| Voice: files made with `school-tts` on the laptop; check the format | done | WAV files, `check_tts.py`; played on the dog on 2026-12-17 |
| All model calls go to the school server; check access from the laptop **and from the Pi** | partly | laptop: `scripts/monday.sh llm` (P5); the Pi: `monday.sh day1` now tests it |
| Experiment for the report: ask `school-general` or `school-fast` to classify your test photos | partly | `school-fast` on 59 public photos (0.915); `school-general` series to redo (the first run answered 16 of 60); the series on the dog photos not done: `./scripts/monday.sh llm` |
| `max_tokens` at least 2000 for `school-general` | done | `llm_classify.py` |
| Never an API key in a prompt, a chat or Git | done | `check_secrets.py`; the old `ghp_` token was revoked on 2026-12-29 |

## 7. Demo and understanding (5 points) and the application (7 points)
| Guide | Status | Evidence / what is missing |
|---|---|---|
| In simulation on the laptop | done | `CAMERA=folder GESTURE=sim`, `docs/manual-use.md` |
| **Live on the dog** | **not done** | the biggest gap (7 points): day one, then rehearsal |
| A 5-minute demo on items the dog has never seen | partly | `docs/demo.md`, `docs/presentation/`; at least 8 unseen objects to choose; rehearsal twice (2027-01-06) |
| 1 minute on training and improvements; comparison of the two accuracies | partly | `docs/presentation/slides.md`; the method with the other student is **not agreed** (same test photos for both models) |
| Explain any line the teacher picks; every line that moves a motor | partly | `docs/demo.md` map; the owner must read `dog_parts.py`, `gesture.py` before the demo |
| README: run the project, what does not work, what to improve | done | README, `docs/manual-setup.md`, `docs/manual-use.md`; update with the real numbers after day one |

## 8. Order of the work (what gives the most points first)
1. **Day one on the dog (2027-01-04)**: `./scripts/monday.sh day1` then `./todo_wsl.sh move-session` (application, 7 points).
2. **Own photos** (phone, then the dog camera) and the second model; then `./scripts/monday.sh algos` and `./scripts/monday.sh llm` (data and classifier, 4 points).
3. **Agree the comparison method with the other student**, and write the week 4 review (demo, 5 points; process, 4 points).
4. Rehearse twice (2027-01-06), freeze the code, update README and `docs/presentation/facts.md` with the real numbers.
