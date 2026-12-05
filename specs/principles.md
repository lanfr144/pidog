# Principles

Status: DRAFT 2026-12-05 - waiting for teacher approval (TG-36). Taiga: story #33.

These rules come before any code. When a rule and a convenient shortcut disagree, the rule wins. If a rule is
wrong, change this file first (with a commit `TG-<ref> ...`), then the spec, then the code.

## The rules

1. **Spec first.** `spec.md`, `plan.md`, `tasks.md` are written and approved before the code. Order of change: spec, plan and tasks, code.
2. **Simple, robust, didactic.** The smallest design that works and that a classmate can read in one sitting. No clever code without a comment saying why.
3. **PC first, then the dog.** Everything is built and tested on the PC (webcam in WSL or Docker, head turn shown on screen). Every part is then tested on the dog.
4. **Safety before function.** Speed <= 60, head yaw -35..35, head pitch -20..20, always finish lying down, a reset to the start position that always works (two finger snaps, `Esc`, web button), and one stop path for any error.
5. **The dog is shared.** Nothing is sent to the dog unless the flag `PIDOG_STATUS` says `available`. Even then, read-only checks come first and any movement needs the owner's explicit "go".
6. **Objects only, never people.** Photos contain objects on a plain background. No faces, no hands holding things if avoidable, no readable personal information. Photos are checked before they enter the dataset.
7. **Honest uncertainty.** A prediction is shown with its probability. Below the limit of its bin the dog says it is not sure; it never pretends.
8. **A human can correct.** Every decision is logged with its photo. A person gives the right answer in the web page, and the corrected photos can be exported for retraining.
9. **Layers with small interfaces.** camera -> locator -> classifier -> decision -> actuator -> log. Only the actuator knows if it is a screen, the dog or a robot arm (reachable by a web call). Swapping one layer must not change another.
10. **Everything configurable is in `.env`.** Limits per bin, camera, gesture, port, URLs. No password, key or token in Git or in a script; SSH by key.
11. **Never test on training data.** The test photos are never used for training, and one physical object is never on both sides.
12. **Traceable.** Every commit is `TG-<ref> text`; Taiga holds the stories and tasks and is exported to Git; versions are tags `X.Y.Z`.
13. **Reproducible.** The PC version runs in Docker; prerequisites are checked by one script (`check_prereqs.py`); text files are LF so they behave the same everywhere.

## Check against the grading sheet (task 35)

| Points | Criterion | Principles that serve it | Where it is specified |
|---|---|---|---|
| 4 | Spec-driven process | 1, 12 | this file, `spec.md`, `plan.md`, `tasks.md`, weekly reviews |
| 4 | Data and classifier | 6, 7, 11 | `docs/photo-protocol.md`, spec 7 and 12 |
| 4 | The application works | 3, 8, 13 | spec 5 (scenarios), 8 (log), 9 (web page) |
| 3 | Layers and readiness for a robot arm | 9, 10 | spec 10 (actuator interface, web call) |
| 2 | Safety and rules | 4, 5, 6 | spec 11 (dog appendix), principles 4 to 6 |
| 3 | Demo and understanding | 2, 3 | `plan.md` (demo script), report |

Review result: every criterion has at least one principle and one place in the spec. Open: the exact wording of the
Student Guide criteria must be compared with this table by the owner (the guide itself is not in this repository).
