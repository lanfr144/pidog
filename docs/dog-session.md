# Dog session before the break (2026-12-17): everything that needs the dog

The dog is not available for 18 days (until about 2027-01-04; demo 2027-01-07). This list is what can be done on the dog today with
head, tail, voice and camera only (the legs never move, one servo is burnt). Order matters. Write each result in `docs/environment-dog.md`
and in the Taiga task. Every command is run from the repo (`pwd | grep ...` guard of CLAUDE.md), key loaded with
`eval "$(ssh-agent -s)" && ssh-add ~/.ssh/pidog_ed25519`. On the dog: in a normal ssh session (`./todo_wsl.sh shell`), Buddy stopped,
`sudo -v` typed first (robot_hat asks for a password in the background, see environment-dog.md).

| # | What | Command | Taiga |
|---|---|---|---|
| 1 | Copy the new files (scripts, model, voice) | `./todo_wsl.sh copy` | TG-117 |
| 2 | Voice files from the school TTS (at school, on the PC) | `python3 scripts/make_voice.py` then `./todo_wsl.sh copy` | TG-112, 113 |
| 3 | The 5 sentences on the speaker (nothing moves) | on the dog, from the project folder: `python3 dog_say.py` (dry run) then `python3 dog_say.py --go` | TG-114 |
| 4 | Time of the classifier on the Pi | `./todo_wsl.sh bench` (needs `models/recycling.onnx`) | TG-75 |
| 5 | Free space and storage place on the Pi | `./todo_wsl.sh remote info` | TG-134 |
| 6 | Camera field of view: object in front, sweep of the head | on the dog: `python3 dog_sweep.py --go`, then `./todo_wsl.sh fetch` | TG-172 |
| 7 | Turn the head to each bin, say its name, wag the tail | on the dog: `python3 dog_gesture.py --yaw -19 --voice voice/blue.wav --go` (then `0` white, `19` yellow) | TG-109 |
| 8 | Real yaw of each bin at the real place: change `--yaw` until the head points to the printed bin, write the values in `BIN_YAWS` of `.env` | `python3 dog_gesture.py --yaw <value> --no-wag --go` | TG-110 |
| 9 | Head tilt for "not sure": try `--roll 8`, `12`, `16` (limit 20), keep the value that looks like a tilt | `python3 dog_gesture.py --roll <value> --voice voice/unsure.wav --no-wag --go` | spec 5.2 |
| 10 | Camera pose: compare colours of the dog photo with the laptop | `./todo_wsl.sh camera` | TG-99, 100 |

Not possible now (code not written yet, or needs the legs): GESTURE=dog with the application (TG-109 as a program, TG-119), centring
(TG-173), reset with two snaps (TG-181), Buddy and the SunFounder examples (TG-59, 60). Photos of real waste: after the break (laptop
webcam or phone photos can be taken during the break and kept apart from the dog photos).

## School LLM session (the school LLM is not available during the break either)

Do these while the school server answers (`./scripts/llm_status.sh check` says `available`); on demo day only the school server is allowed (`DEMO=1`).

| # | What | Command | Taiga |
|---|---|---|---|
| 1 | Voice files (one per bin, "not sure", "no object"), then commit `voice/` (small, kept in Git) | `python3 scripts/make_voice.py` | TG-112, 113 |
| 2 | Experiment: the school vision model sorts the same photos as the local model (10 per class of the provisional validation) | `python3 scripts/llm_classify.py --csv models/validation.csv --limit 10` -> `docs/reports/llm_experiment.md` | TG-94, 95 |
| 3 | Same with the other model, if time | `python3 scripts/llm_classify.py --csv models/validation.csv --limit 10 --model school-general --out docs/reports/llm_experiment_general.md` | TG-95 |

The school server drops some calls: every answer is kept (`<data-dir>/llm/answers_*.csv`), the same command run again asks only the photos without answer, and `--replay` rebuilds the report without server (with a better local model later). The experiment on the REAL test photos (own photos of the dog) is repeated after the break with `--folder test_photos`.

