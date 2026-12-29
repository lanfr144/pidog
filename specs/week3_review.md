# Weekly review - Week 3 (2026-12-17 to 2026-12-23)

Sprint 3 - Put it on the dog (2026-12-17 to 2026-12-30). Checkpoint: runs on the dog (daily slot in the classroom; school closed from 2026-12-19, no dog).
STATUS: written on 2026-12-29 from the Git history and from the Taiga comments that cite the session of 2026-12-17, then checked with the owner's answers of the same day.
It is a late review. Nothing is "pass" that is not backed by a commit, a test or a Taiga comment.

## 1. Planned vs done

Git shows one working day in this week: 2026-12-17 (8 commits, dog session with the owner present). No commit from 2026-12-18 to 2026-12-26 (the school is closed
from 2026-12-19 and the dog stays at school).

| Story (sprint 3) | Pts | Done in the week? | Evidence |
|---|---|---|---|
| #111 voice files with the school TTS | 3 | **yes** (TG-112, 113, 114): one WAV per bin + "not sure" + none, repaired header, played on the dog speaker (2026-12-17, owner present); volume setting | `TG-112`, `TG-114 fix36/37/38` |
| #105 the dog turns its head, says the bin, wags | 8 | partly: blue bin head turn + voice + tail done by the owner on 2026-12-17, legs still; white and yellow gestures also run, **yaw values not recorded**; TG-108 and TG-110 (yaws per bin) open | Taiga comment on TG-109 |
| #115 deploy to `~/projects/lanfr144` on the Pi | 3 | partly: project copied to the Pi (TG-117, 2026-12-17); running the whole application there is not done | `TG-112 fix34` (copy kit) |
| #167 centring of the object | 8 | no in the week; the centring code is from 2026-12-27 | `TG-73 fix43` |
| #97, #101, #121, #125, #130, #174, #182 | 41 | no | first code 2026-12-27 or later |
| outside the sprint: school LLM comparison (#93, sprint 2) | 3 | partly: `llm_classify.py` (fix35, fix39); school-fast 0.915 on 59 of 60 photos; school-general answers empty (token limit), series to redo | Taiga comment on TG-95 |
| outside the sprint: photos | | `sort_photos.py` (fix40) files photos named by object; own photos of real waste are still too few | `TG-54 fix40` |

Points planned: 54. Points done (stories with every task closed) at the end of the week: **3** (#111). Measures of 2026-12-17 (recorded in the Taiga comments of 2026-12-27):
ONNX 6 ms per photo on the Pi, head yaw 13.3 px per degree (horizontal field of view about 48 degrees), free space on the Pi 45 GB of 57.

## 2. Tests on the PC and on the dog

| Part | PC | Dog | Remark |
|---|---|---|---|
| Voice files | WAV checked (valid headers) | played on the dog speaker, volume 100 % | the school TTS refuses MP3, WAV chosen |
| Gestures (head, tail) for the bins | `dog_gesture.py`, `dog_sweep.py` | blue bin: pass; white and yellow: run, yaws not recorded | the Student Guide leaves the yaw of each bin to the student ("choose one yaw angle for each bin, and calibrate it where your bins stand"): to measure on day one (`docs/day-one.md`, D1 and D2) |
| Dog camera | sweep measured | photo 640x480 | `DogCamera` (picamera2) not tested in the application |
| School LLM | series run | not applicable | one series redone later |
| Whole application on the dog | not yet | not tested | later: `docs/day-one.md` |

## 3. What changed in the spec this week

No change (specs/spec.md unchanged from 2026-12-10 to 2026-12-26). The code of 2026-12-17 only adds tools (`dog_gesture.py`, `dog_sweep.py`, `dog_say.py`,
`make_voice.py`, `llm_classify.py`, `sort_photos.py`), which the spec already described. The owner does not remember any behaviour change; none is recorded in Git.

## 4. Problems and risks

- The week has one working day with the dog; the school is closed from 2026-12-19 to 2027-01-03, so the sprint-3 checkpoint ("runs on the dog") is **not reached**:
  the application chain is only tested on the PC with the simulation.
- The yaw directions and the angles per bin are not recorded: the head turn is tested for the blue bin only. Decision: measure them on day one (`docs/day-one.md`, step C-D).
- A leg servo was burnt (2026-12-10) and has been repaired (the owner's word of 2026-12-29, date not remembered, not verified on the dog; the owner checks it on 2027-01-04, TG-60): the legs still never move until the owner lifts that rule.
- The owner had little time for the project in these weeks (owner's word, 2026-12-29).
- Bins in the picture: the owner's plan is that the three bins (blue, yellow, white) may appear in the picture with the object; the dog would first recognise their colours before any object, and if that is too complicated the bins are taken out of view and only the object is recognised. **Not in the spec**: today the yaw of each bin is a setting (`BIN_YAWS`) calibrated by hand and the locator looks for one object on a plain background. Decision to take on day one, with a spec change before any code.
- Taiga dates: tasks of this sprint were closed on 2026-12-27 and 2026-12-28 with comments citing 2026-12-17; the commit dates are the reference.

## 5. Next week (the last weeks)

Reach the sprint-3 checkpoint when the dog is back (2027-01-04): `app-once`, then `app-run` with the owner present; record the yaw per bin; second model with the phone photos;
5-minute rehearsal planned 2027-01-06; demo 2027-01-07.
