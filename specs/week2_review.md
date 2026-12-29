# Weekly review - Week 2 (2026-12-10 to 2026-12-16)

Sprint 2 - Train and test. Checkpoint: model trained; chain runs on the PC with the mock dog (head drawn on the page).
STATUS: written on 2026-12-29 from the Git history (commit dates) and the Taiga export of 2026-12-28, then checked with the owner's answers of the same day. It is a late review:
nothing was written during the week. Nothing is "pass" that is not backed by a commit or a test.

## 1. Planned vs done

What Git shows for this week (4 days with commits: 2026-12-10, 12-11, 12-14, 12-15): the end of the sprint-1 work (dog environment, servo, Taiga backup,
spec v2.7 and v2.8), the first dog test of `dog_hello.py`, and `train.py`, `evaluate.py`, `check_onnx.py` (TG-62, 2026-12-15). Nothing else.

| Story (sprint 2) | Pts | Planned | Done in the week? | Evidence |
|---|---|---|---|---|
| #61 train a classifier and export to ONNX | 8 | yes | partly: scripts written (`train.py`, `check_onnx.py`, 12-15); **the first training run is dated 2026-12-27** (provisional validation 0.935, `models/old/classes.json`) | commit `TG-62 fix33`; Taiga comment of 2026-12-27 |
| #66 evaluate on photos never seen | 3 | yes | partly: `evaluate.py` written (12-15); no test photos from the dog camera yet | commit `TG-62 fix33` |
| #71 `classifier.py` | 3 | yes | no: first commit 2026-12-27 | `TG-73 fix43` |
| #76 choose the picture source | 5 | yes | no: first commit 2026-12-27 | `TG-73 fix43` |
| #81 `GESTURE=sim` | 3 | yes | no: first commit 2026-12-27 | `TG-73 fix43` |
| #85 head drawn on screen (mock dog) | 5 | yes | no: web page first committed 2026-12-27; Taiga tasks still open | `TG-73 fix43`, `TG-127` |
| #89 `app.py` joins the parts | 5 | yes | no: first commit 2026-12-27 | `TG-73 fix43` |
| #93 compare with the school vision model | 3 | yes | no in week 2: `llm_classify.py` is from 2026-12-17 | `TG-94 fix35` |

Points planned: 35. Points done at the end of the week (stories with every task closed): **0**. Even on 2026-12-28 no story of sprint 2 is complete in Taiga.
The owner confirms on 2026-12-29 that there is no other work of this week (no time): nothing uncommitted to add.

## 2. Tests on the PC and on the dog

| Part | PC | Dog | Remark |
|---|---|---|---|
| Unit tests | 89 tests at the week-1 review (2026-12-09); the count of 2026-12-16 is not recorded | not applicable | 257 on 2026-12-28, 268 on 2026-12-29 |
| Training and evaluation scripts | written 2026-12-15; the first training run is 2026-12-27 | not applicable | `check_onnx.py` reports 6 ms per photo on the Pi (measured 2026-12-17) |
| Chain on the PC with the mock dog | not yet (first run 2026-12-27) | not applicable | sprint-2 checkpoint reached **late** |
| Dog hardware smoke test (`dog_hello.py`: head, tail, voice) | not applicable | tested 2026-12-11 with head and tail only (`docs/environment-dog.md`) | the owner does not remember more details; in Taiga TG-159 is still "Needs Info" and its real run is planned on day one |
| Docker | `check` passes (34 OK), reports a removed package (2026-12-15) | not applicable | |

## 3. What changed in the spec this week

| File | Change | Why | Commit |
|---|---|---|---|
| specs/spec.md | v2.7 (2026-12-10): school LLM only on demo day (`DEMO=1`, AC-21) | the teacher's mail of 2026-12-10 | fix25 |
| specs/spec.md | v2.8 (2026-12-10): one leg servo burnt, legs never move, head and tail only | the owner's report | fix31 |

Both changes are also listed in the week-1 review. No other spec change until 2026-12-27.

## 4. Problems and risks

- The sprint is empty of application code: the chain (`classifier`, `decision`, `locator`, cameras, gestures, `pipeline`, log, page, `app.py`) was committed in one block on 2026-12-27.
  Process defect (template, section 3): behaviour was not committed week by week. Decision (owner's yes of 2026-12-29): from now on one commit per task with its `TG-<ref>`, Taiga closed the same day.
- Taiga: many tasks were closed in blocks (2026-12-10 for sprint 1, 2026-12-27 and 2026-12-28 for sprints 2 and 3) with a comment, not on the day of the work.
  The dates in Taiga are therefore the date of the update, not of the work; the commit dates are the reference.
- One leg servo is burnt (2026-12-10): no leg movement; Buddy and the SunFounder examples (TG-59, TG-60) are not run. The servo was repaired later (the owner does not remember the date).
- The owner had little time for the project in these weeks (owner's word, 2026-12-29).
- The teacher accepted spec v2.6 on 2026-12-10 (3.5/4).

## 5. Next week (sprint 3)

Put the chain on the dog: voice files, head gesture for each bin, dog camera, deployment (stories #105, #111, #115, #167). Checkpoint: runs on the dog (daily slot in the classroom).
