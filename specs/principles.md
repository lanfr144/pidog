# Principles

Status: DRAFT 2026-12-05 - waiting for teacher approval (TG-36). Taiga: story #33.

These rules come before any code. When a rule and a convenient shortcut disagree, the rule wins. If a rule is
wrong, change this file first (with a commit `TG-<ref> ...`), then the spec, then the code.

## The rules

1. **Spec first.** `spec.md`, `plan.md`, `tasks.md` are written and approved before the code. Order of change: spec, plan and tasks, code.
2. **Simple, robust, didactic.** The smallest design that works and that a classmate can read in one sitting. No clever code without a comment saying why.
3. **PC first, then the dog.** Everything is built and tested on the PC (webcam in WSL or Docker, a mock dog whose head is drawn on the page). Every part is then tested on the dog.
4. **Safety before function.** Speed <= 60, head yaw -35..35, head pitch -20..20, always finish lying down (the legs never move: the owner checks it by eye at the end of every turn and is always next to the dog when it moves), a reset to the start position that always works (two finger snaps, `Esc`, web button), and one stop path for any error.
5. **The dog is shared.** Nothing is sent to the dog unless the flag `PIDOG_STATUS` says `available` (the dog can be reached; the two students tell each other when they use it, there is no common lock). Even then, read-only checks come first and any movement needs the owner's explicit "go".
6. **Objects only, never people.** Photos contain objects on a plain background. No faces, no hands holding things if avoidable, no readable personal information. Photos are checked before they enter the dataset.
7. **Honest uncertainty.** A prediction is shown with its probability. Below the limit of its bin the dog says it is not sure; it never pretends.
8. **A human can correct.** Every decision is logged with its photo. A person gives the right answer in the web page, and the corrected photos can be exported for retraining.
9. **Layers with small interfaces.** camera -> locator -> classifier -> decision -> actuator -> log. Only the actuator knows if it is the dog (real or mock) or a robot arm (reachable by a web call). Swapping one layer must not change another.
10. **Everything configurable is in `.env`.** Limits per bin, camera, gesture, port, URLs. No password, key or token in Git or in a script; SSH by key.
11. **Never test on training data.** The test photos are never used for training, and one physical object is never on both sides.
12. **Traceable.** Every commit is `TG-<ref> text`; Taiga holds the stories and tasks and is exported to Git; versions are tags `X.Y.Z`.
13. **Reproducible.** The PC version runs in Docker; prerequisites are checked by one script (`check_prereqs.py`); text files are LF so they behave the same everywhere.
14. **Understand what runs.** I must be able to explain every line that moves a motor. Never above speed 60. Read before running.
15. **Own folder, own repository, one task at a time.** Work in `~/projects/lanfr144`; never edit the other student's files or `pidog-open-day`. The AI assistant gets `specs/` and the "How to move the dog" code as context, one task at a time, and its check is run after each task. No key in a prompt, a chat or Git.

## Check against the grading sheet (task 35)

Source: the Student Guide of the teacher, grading sheet (20 points), saved in `docs/teacher/student_guide.md`.

| Points | Criterion (full marks when) | Principles that serve it | Where it is specified |
|---|---|---|---|
| 4 | **Spec-driven process**: principles, spec, plan and tasks exist and agree with each other and with the code; the spec changed before the code; every task has a check and a commit; the weekly pass/fail review is written | 1, 12 | this file, `spec.md`, `plan.md`, `tasks.md` (a check per task), `weekly_review_template.md`, `git-workflow.md` |
| 4 | **Data and classifier**: 3 to 6 sensible categories, enough varied own photos, a separate test set, accuracy per category and main confusions reported and explained | 6, 7, 11 | `docs/photo-protocol.md`, spec 4, 7 and 12 |
| 7 | **The application works**: in simulation on the laptop and live on the dog, a recognised item gives head turn, voice and tail; below the limit the dog shows it is not sure; the web page shows decision and log; a wrong answer can be corrected | 3, 4, 5, 8, 9, 10 | spec 5 (scenarios), 8 (log), 9 (web page), 10 and 11 (actuators, dog) |
| 5 | **Demo and understanding**: clear 5-minute demo on items never seen; any part of the code explained; a README that lets someone else run the project and lists honestly what does not work | 2, 13, 14, 15 | `plan.md` (demo script), README, report |

Safety (speed, limits, clean stop) and the layers / robot-arm readiness are not graded separately: they are part of
"The application works" and of the live demo, and they stay in the principles because a crash of the dog costs more than a point.
Review result: every criterion has at least one principle and one place in the spec. The deadline is in the guide:
the `specs/` files are sent to the teacher after week 1, before the second session (Thursday 2026-12-10).
