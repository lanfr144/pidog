# Backlog (exported from Taiga; do not edit by hand)


## Sprint 1 - Set up and collect (2026-12-03 to 2026-12-09) - 11 stories, 39 points


### #9 As a student, I can set up the development environment on my PC (WSL) so that I can build and test without the dog  [New, 2 pts]

**Goal:** a reproducible PC environment (WSL Ubuntu 24.04) for developing and simulating the recycling helper.

**Acceptance criteria**
- `/usr/bin/python3` imports `robot_hat` and `pidog` (needs `python3-smbus`, `python3-lgpio`).
- `vilib` failing on `picamera2` is documented as expected on the PC.
- All work runs from a Linux folder (`~/pidog`), never from `/mnt/c` (lgpio creates a named pipe).
- `scripts/check_pidog.sh` reports no missing requirement except the documented Pi-only ones.

**Validation:** PC only.

- [x] #10 [PC] Write docs/environment-pc.md (WSL, system python vs miniforge, apt packages)
- [x] #11 [PC] Document the SunFounder install.py patch (trixie/sid version check) and why
- [x] #12 [PC] Create requirements.txt (PC) and requirements-dog.txt (extra pip packages on the Pi)
- [x] #13 [PC] Keep scripts/check_pidog.sh and store the last report in docs/
- [x] #14 [PC] Create .env.example (PIDOG_HOST, PIDOG_SSH_USER, PIDOG_REMOTE_DIR, PIDOG_BASE_URL, SCHOOL_API_KEY, CAMERA, GESTURE, PORT, CONF_THRESHOLD) with no secret


### #15 As a student, I can prepare my workspace on the PiDog (~/projects/lanfr144) so that my project can run there  [New, 3 pts]

**Goal:** my own folder and virtual environment on the Pi, without touching the other student's files.

**Acceptance criteria**
- Nobody is using the dog before I start (`ps aux | grep -E "main.py|app.py"`).
- `~/projects/lanfr144` exists; venv created with `--system-site-packages`.
- `pip install -r requirements-dog.txt` succeeds.
- `pidog`, `cv2`, `onnxruntime`, `picamera2` import on the Pi.
- The school AI server is reachable from the Pi (or the teacher is told).
- Result recorded in `docs/environment-dog.md`.

**Validation:** dog (read-only checks first).

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [x] #16 [DOG] Check that nobody is using the dog (ps aux, Buddy state)
- [x] #17 [DOG] Create ~/projects/lanfr144 and the venv (--system-site-packages)
- [x] #18 [DOG] pip install -r requirements-dog.txt
- [x] #19 [DOG] Verify imports: pidog, cv2, onnxruntime, picamera2 (no movement)
- [x] #20 [DOG] Verify the school AI server is reachable from the Pi (/v1/models)
- [x] #21 [DOG] Record the results in docs/environment-dog.md
- [ ] #159 [DOG] Hardware smoke test: wag tail + 3 barks with scripts/dog_hello.py (owner runs it, Buddy stopped)


### #22 As a student, I can version the project in Git and export Taiga to Git so that specs, tasks and code stay in sync  [New, 5 pts]

**Acceptance criteria**
- Remote `https://github.com/lanfr144/pidog.git` configured; `.gitignore` covers `.env`, `.venv`, lgpio `.lgd-nfy*`, caches.
- The cloned SunFounder library lives outside the repo (`~/sunfounder-pidog`).
- `scripts/export_taiga.py` exports epics, user stories and tasks to `docs/taiga/` (JSON + Markdown).
- A Taiga export is committed after every change of scope.
- Commit messages reference the Taiga task (`#ref`).
- `.gitattributes` forces LF line endings (no CR) for all text files: development is done in WSL.

**Validation:** PC.

**Commit rule:** every commit message starts with `TG-<taiga ref>` (example: `TG-123 PiDog Prerequisite Setup.`). Taiga has no hook here, so the task is updated **by hand** at each commit (status + comment with the commit hash).
**Version tags:** `MAJOR.MINOR.PATCH`, e.g. `1.0.0` (annotated tags). See the wiki page "home".

- [x] #23 [PC] Configure the GitHub remote and branch strategy
- [x] #24 [PC] Complete .gitignore (.env, .venv, .lgd-nfy*, __pycache__, large datasets decision)
- [x] #25 [PC] Write scripts/export_taiga.py (API -> docs/taiga/*.json + backlog.md)
- [x] #26 [PC] First Taiga export committed to Git
- [x] #27 [PC] Define commit convention "TG-<ref> text" and version tags X.Y.Z (1.0.0)
- [x] #191 [PC] Add .gitattributes: text files use LF, no CR (development in WSL)


### #28 As a student, I can see whether the PiDog is available via a flag file so that the app picks PC or dog mode and we do not collide  [New, 2 pts]

**Goal:** a simple witness file: PiDog available / not available. Two students share one dog and only one program may use camera and motors at a time.

**Acceptance criteria**
- One flag file named `PIDOG_STATUS` at the root of the Git repository (the "home" of the repo), with the value `available` or `unavailable`; missing or unreadable means `unavailable` (safe default).
- The file name is listed in `.gitignore`: the status is local to each machine (PC and Pi) and never committed.
- The app logs which mode it chose (PC simulation or dog) at startup.
- The flag never moves the dog by itself: real movement still needs `CAMERA=dog GESTURE=dog` and the owner's approval.
- On the Pi the same file lives at the root of my own copy of the repo (`~/projects/lanfr144/...`), never in the other student's folder.

**Decision (owner, 2026-12-03):** the flag file is in the root of the Git repository and its name is in `.gitignore`.

**Validation:** PC and dog.

- [x] #29 [PC] Define the flag format (PIDOG_STATUS = available|unavailable at repo root, listed in .gitignore) in spec.md
- [x] #30 [PC] scripts/pidog_status.sh get|set available|unavailable
- [x] #31 [PC] app.py reads the flag to choose default CAMERA/GESTURE (env overrides it)
- [x] #32 [DOG] Place PIDOG_STATUS at the root of the repo copy on the Pi and test reading it (no movement)


### #33 As a student, I write specs/principles.md so that the project rules are fixed before any code  [New, 2 pts]

**Acceptance criteria**
- States the SDD rule: change the spec, then plan and tasks, then the code.
- Lists the principles: three layers (camera, classifier, gesture), real and simulated versions chosen by settings, same code on PC and dog, gesture described by what a person sees, safety limits, no secrets in Git, objects only (no people), school AI server only.
- Approved by the teacher before any application code is generated (graded).
- Format not imposed by the teacher: keep the four documents simple, robust and didactic.

- [x] #34 [PC] Draft specs/principles.md
- [x] #35 [PC] Review against the Student Guide grading sheet
- [x] #36 [PC] Teacher approval recorded in the Git history


### #37 As a student, I write specs/spec.md so that the behaviour of the recycling helper is unambiguous  [New, 5 pts]

**Acceptance criteria**
- The 5 behaviours of the guide as Given/When/Then scenarios: (1) camera shows an item, (2) classifier gives category and confidence, (3) sure enough: head to the right bin + bin name + wag, (4) not sure: tilt head and say so, (5) web page with video, decision, log and correction.
- Confidence limit defined and configurable.
- Gesture described by what a person sees; the dog's exact moves are in a separate appendix (only the appendix changes for a robot arm).
- On the PC the head turn is shown on screen when the dog is unavailable.
- Sequence described: frame -> centre the object -> photo -> head back to the start position -> classify -> decide -> gesture (see the centring story).
- Reset to the start position (two finger snaps, Esc key, web button) described by what a person sees.
- Log entry described: photo, date, dog information, bin chosen.
- Docker (PC only) and the webcam in WSL/Docker are recorded in plan.md; the Pi does not use Docker.
- Bins are in front of the dog, inside the head rotation range; the body never turns. Start position: lying down (the dog may sit up at the beginning of an exercise).

- [x] #38 [PC] Write the Given/When/Then scenarios
- [x] #39 [PC] Write the categories and confidence-limit sections
- [x] #40 [PC] Write the dog appendix (moves, speeds <= 60, yaw -35..35, pitch -20..20)
- [x] #41 [PC] Write the simulation behaviour: the dog actuator on a mock dog prints [SIM] lines, the page draws the head from the mock state (spec 3, 10)
- [x] #42 [PC] Teacher approval


### #43 As a student, I write specs/plan.md and specs/tasks.md and keep them in sync with Taiga  [New, 3 pts]

**Acceptance criteria**
- plan.md describes the layout (`app.py`, `camera.py`, `classifier.py`, `gesture.py`, `specs/`, `data/`, `test_photos/`, `models/`), interfaces and test strategy (PC first, then dog).
- tasks.md is generated from the Taiga export; every task has a check and a commit.
- A written pass/fail review at the end of each week.
- Every task has a check (`specs/checks.json`, shown in `specs/tasks.md`) and a commit `TG-<ref>`: the guide grades this.

- [x] #44 [PC] Write specs/plan.md
- [x] #45 [PC] Generate specs/tasks.md from the Taiga export
- [x] #46 [PC] Write the weekly review template (pass/fail, what changed in the spec)
- [x] #47 [PC] Write the Week 1 review


### #48 As a student, I choose 3 to 11 bins (a colour plus one or several waste classes) matching the school bins so that the dog points to real bins  [New, 2 pts]

**Acceptance criteria**

*   3 to 6 categories confirmed against the bins at school (name and colour).
*   `labels.json` and a bin-to-yaw table (one yaw angle per bin, to be calibrated where the bins stand).
*   Objects only, never people.

**Decision (owner, 2026-12-03) - bins available now**

*   **PMC**: yellow bin / PMC packaging.
*   **Paper**: blue bin (paper and cardboard).
*   **Glass**: green bin / glass collection points.
*   **Residual**: black bin (residual waste), added 2026-12-05 (black = Residual, to confirm with the teacher).

**Decision (owner, 2026-12-05):** 4 classes for 4 bins: blue = Paper, green = Glass, yellow = PMC, black = Residual. The residual bin is the black bin.

*   The teacher 3D-prints the bins (owner, 2026-12-05). Blue bin model: 14.5 cm high with the lid closed; photos in `docs/bins/`. Number and colours of the printed bins: to confirm with the teacher
*   Teacher's 3 printed bins: blue, yellow, white (2026-12-08), so glass is white by default

- [x] #49 [PC] Ask which bins exist at school (names, colours, order) - DONE: PMC (yellow), Paper (blue), Glass (green), black bin added 2026-12-05; teacher's 3 printed bins: blue, yellow, white (2026-12-08), so glass is white by default
- [x] #50 [PC] Write labels.json (catalogue of classes) and the settings BINS, BIN_YAWS, CONF_THRESHOLDS: default 3 bins blue=paper+cardboard, white=glass, yellow=plastic+metal; 3 to 11 bins (spec 4, v2.6)
- [x] #51 [PC] Propose one yaw angle per bin (within -35..35) as a first estimate


### #52 As a student, I collect and split my own photos so that I have training data and a test set the model never saw  [New, 8 pts]

**Acceptance criteria**
- Enough varied photos per category (different backgrounds, light, angles); target 60-100 per category.
- About one fifth kept aside in `test_photos/`, never used for training.
- No people in any photo.
- Dataset counts per category written in the README.

- [x] #53 [PC] Write the photo-taking protocol
- [ ] #54 [PC] Take photos with the laptop webcam / phone
- [x] #55 [PC] Split train / test (about 80 / 20) and count per category
- [ ] #56 [PC] Check there are no people in the photos


### #57 As a student, I run Buddy and one SunFounder example on the dog so that I know how the dog behaves (week 1 goal)  [New, 2 pts]

**Acceptance criteria**
- Buddy page loads and the owner confirms it works.
- One SunFounder example (e.g. `1_wake_up.py`) is read and understood; run only with the owner present.
- I can explain every line that moves a motor; speed never above 60.

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [x] #58 [DOG] Read Buddy main.py and the SunFounder examples (read-only)
- [x] #59 [DOG] Run Buddy once (owner present, own time slot)


### #160 As a student, I can run the project in Docker on my PC so that all prerequisites are verified and the PC setup is reproducible  [New, 5 pts]

**Goal:** run the whole PC version in Docker so that a missing prerequisite is found at once. **The Pi has no Docker and does not use it**: on the dog the project runs directly with `/usr/bin/python3`.

**Acceptance criteria**
- `Dockerfile` and `docker-compose.yml` build an image with the PC dependencies only (no `robot_hat`, `vilib` or `picamera2`).
- Settings come from `.env` (`env_file: .env`), never written in the image.
- `docker compose run --rm check` runs `scripts/check_prereqs.py`: Python version, packages, `.env` variable names (not values), folders, `/dev/video0` when `CAMERA=webcam`, school AI server reachable. The exit code is not zero when something is missing.
- The webcam is passed in a separate file `docker-compose.webcam.yml` (`--device /dev/video0`), so the normal compose file also works without a camera.
- The same `check_prereqs.py` runs on the Pi without Docker (read-only, no movement).
- README section "Run with Docker".
- Docker verifies only the PC prerequisites; Pi specifics (picamera2, `robot_hat`, arm64) are checked on the dog.

**Validation:** PC (Docker) and dog (check script only, no Docker).

**Decision (owner, 2026-12-04):** the project is put in Docker on the PC; the PiDog has no Docker and will not use it.

- [ ] #60 [DOG] Run one SunFounder example (owner present)
- [x] #161 [PC] Write requirements.txt (PC dependencies only) and the Dockerfile
- [x] #162 [PC] docker-compose.yml with env_file .env, and docker-compose.webcam.yml for /dev/video0
- [x] #163 [PC] scripts/check_prereqs.py: Python, packages, .env names, folders, camera device, school server; exit code not zero if something is missing
- [x] #164 [PC] Test: docker compose run --rm check passes; remove one package and see it detected
- [x] #165 [PC] README section "Run with Docker" (PC only, the Pi does not use Docker)
- [x] #166 [DOG] Run scripts/check_prereqs.py on the Pi without Docker (read-only, owner approval first)


## Sprint 2 - Train and test (2026-12-10 to 2026-12-16) - 8 stories, 35 points


### #61 As a student, I train an image classifier on my laptop and export it to ONNX so that it runs on the PC and on the Pi  [New, 8 pts]

**Acceptance criteria**
- Pretrained small network (e.g. MobileNet) fine-tuned on `data/`; exported to `models/recycling.onnx` with `classes.json`.
- Training is reproducible (seed, script, versions noted).
- At runtime only `onnxruntime` and OpenCV are needed (the Pi has no PyTorch or scikit-learn).

**Validation:** PC.

- [x] #62 [PC] Write train.py (fine-tune pretrained network, fixed seed)
- [x] #63 [PC] Export to ONNX and write classes.json
- [x] #64 [PC] Check the ONNX file with onnxruntime only (no torch import)
- [ ] #65 [PC] Record training settings and library versions in the README
- [x] #192 [PC] Prepare the CRAB photos: crops per object, not in Git (licence)
- [x] #193 [PC] Train two models, old (public photos) and all (+ CRAB), and compare them
- [ ] #194 [PC] Train with own dog-camera photos and choose the limits on validation
- [x] #199 [PC] Training options for the dog-camera photos: --own-repeat and --aug strong


### #66 As a student, I evaluate the classifier on photos it has never seen so that I can report accuracy per category and the main confusions  [New, 3 pts]

**Acceptance criteria**
- Accuracy per category and global accuracy on `test_photos/`.
- Confusion matrix and the main mix-ups explained (which items, why).
- Report in the README (graded: Data and classifier, 4 points).
- Week 2 checkpoint: model tested on laptop.

- [x] #67 [PC] Write evaluate.py (accuracy per category, confusion matrix)
- [ ] #68 [PC] Run on test_photos/ and save the report
- [ ] #69 [PC] Analyse the confusions and write the explanation in the README
- [ ] #70 [PC] Write the Week 2 review (pass/fail)


### #71 As a developer, I use classifier.py (photo in, category and confidence out) so that the classifier knows nothing about the dog  [New, 3 pts]

**Acceptance criteria**
- `classify(image) -> (category, confidence)` using `onnxruntime`.
- Same file on PC and Pi, unchanged.
- Unit tests with known photos; confidence between 0 and 1; unknown input handled.
- The Pi has no GPU: CPU inference with `onnxruntime` and a small network.

**Validation:** PC, then dog (same tests).

- [ ] #72 [PC] Define the interface in plan.md first (spec before code)
- [x] #73 [PC] Implement classifier.py
- [ ] #74 [PC] Unit tests with test_photos/ samples
- [x] #75 [DOG] Run the same tests on the Pi (CPU time per image noted)


### #76 As a student, I can choose the picture source with CAMERA=webcam or CAMERA=folder so that I can test without the dog  [New, 5 pts]

**Acceptance criteria**
- `camera.py` gives the next picture through one simple interface.
- `CAMERA=webcam`: laptop camera. `CAMERA=folder`: walks `test_photos/`.
- Switching needs no code change (setting only).
- The webcam works in WSL (Ubuntu) and in Docker on the PC, not with native Windows Python: the USB camera is attached to WSL with usbipd-win and appears as `/dev/video0`; Docker receives it with `--device /dev/video0` through a separate `docker-compose.webcam.yml`.
- `CAMERA=folder` stays as the fallback when no camera is attached.

**Validation:** PC (WSL and Docker).

**Decision (owner, 2026-12-04, replaces the decision of 2026-12-03):** the PC webcam is used in WSL and in Docker, not on native Windows. Same code, only the setting changes. Prerequisites to verify: usbipd-win on Windows and a WSL kernel with UVC/V4L2 camera drivers (the stock WSL kernel may not have them).

- [ ] #77 [PC] Write the camera interface in plan.md
- [x] #78 [PC] Implement the folder source
- [ ] #79 [PC] Implement the webcam source (decision: WSL and Docker; CAMERA=folder is the fallback)
- [x] #80 [PC] Unit tests with a fake source
- [ ] #189 [PC] Attach the USB webcam to WSL with usbipd-win and check /dev/video0 (UVC/V4L2 kernel support)
- [ ] #190 [PC] Test the webcam inside the Docker container with docker-compose.webcam.yml


### #81 As a student, I can see what the dog would do with GESTURE=sim so that I can test the behaviour without the dog  [New, 3 pts]

**Acceptance criteria**
- `GESTURE=sim` prints e.g. `[SIM] head yaw=-20, wag_tail, say "paper bin"`.
- Not sure: `[SIM] tilt_head, say "I am not sure"`.
- Same interface as the real gesture layer (`gesture.py`); no dependency on the classifier.
- All dog moves/values live in one place (arm-ready).

**Validation:** PC.

- [x] #82 [PC] Define the gesture interface (category in, gesture out)
- [x] #83 [PC] Implement the sim gesture and the bin-to-yaw table (config)
- [ ] #84 [PC] Unit tests for every category and for "not sure"


### #85 As a user, when the dog is not available, I see on screen the head turning toward the right bin so that I can follow the behaviour  [New, 5 pts]

**Acceptance criteria**
- The web page shows a simple dog head (or arrow) that turns toward the bin of the decision and shows the bin name and colour.
- Wag and tilt (not sure) are shown as simple animations or labels.
- The same decision data drives both the screen indicator and (later) the real dog.
- The on-screen head also shows the centring and goes back to its start position after the photo and on reset.

**Validation:** PC (screen). On the dog the same event also moves the real head toward the bin colour.

- [ ] #86 [PC] Describe the head indicator in spec.md (what a person sees: the head of the mock dog drawn on the page)
- [ ] #87 [PC] Implement the indicator in the web page
- [ ] #88 [PC] Test every bin and the not-sure case


### #89 As a developer, app.py joins camera, classifier and gesture so that the whole chain runs in simulation on the PC  [New, 5 pts]

**Acceptance criteria**
- `python app.py` with `CAMERA=folder GESTURE=sim PORT=8101` runs the full chain.
- Settings only through environment/.env (CAMERA, GESTURE, PORT, CONF_THRESHOLD).
- Layers are independent: replacing one does not change the others.
- Week 2 checkpoint: everything runs in simulation.
- The chain follows the sequence: frame -> centre -> photo -> head back to start -> classify -> decide -> gesture. A reset can interrupt it at any step.

**Validation:** PC.

- [ ] #90 [PC] Write the glue sequence in plan.md (frame -> centre -> photo -> head home -> classify -> decide -> gesture)
- [x] #91 [PC] Implement app.py with settings from .env
- [ ] #92 [PC] End-to-end test on test_photos/ in simulation


### #93 As a student, I compare my classifier with the school vision model so that I can include an experiment in my report  [New, 3 pts]

**Acceptance criteria**
- `school-fast` or `school-general` classifies the same test photos (key in `SCHOOL_API_KEY`, never in Git or prompts; `max_tokens >= 2000` for school-general).
- Accuracy compared with my own classifier.
- Only the school server is called (no outside AI service).
- Checked 2026-12-04: the server is a LiteLLM proxy (v1.106.0), OpenAI-compatible, with chat/completions, embeddings, audio speech and transcriptions, images, rerank and other endpoints; a key is needed to list models. The owner confirmed on 2026-12-04 that the school models accept images (to be tested with the key).

**Validation:** PC.

- [x] #94 [PC] Write the experiment script (OpenAI-compatible client, base URL from SCHOOL_BASE_URL in .env)
- [ ] #95 [PC] Run on test_photos/ and compare accuracy
- [ ] #96 [PC] Write the findings in the README


## Sprint 3 - Put it on the dog (2026-12-17 to 2026-12-30) - 11 stories, 54 points


### #97 As a student, I can take pictures with the dog camera (CAMERA=dog) so that the classifier sees what the dog sees  [New, 5 pts]

**Acceptance criteria**
- `CAMERA=dog` uses picamera2 and returns frames through the same interface as webcam/folder.
- Only one program uses the camera at a time (Buddy stopped first).
- Frames are OpenCV/numpy images in the colour order the classifier expects.

**Validation:** PC (fake frames) then dog.

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [ ] #98 [PC] Write the dog camera source against a fake picamera2 (unit test)
- [ ] #99 [DOG] Check the camera is free, capture one test frame (no movement)
- [ ] #100 [DOG] Save a few frames and compare colours/angle with the laptop


### #101 As a student, I add photos taken with the dog camera and re-test so that the model works with the dog's colours and angle  [New, 3 pts]

**Acceptance criteria**
- Photos of the same objects from the dog camera, objects only.
- Accuracy per category re-measured on dog-camera test photos; difference with laptop photos reported.
- Retrained/updated ONNX validated on the PC before copying to the Pi.

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [ ] #102 [DOG] Take photos with the dog camera (owner approval, own slot)
- [ ] #103 [PC] Add them to data/ and test_photos/ and retrain
- [ ] #104 [PC] Re-run evaluate.py and compare laptop vs dog camera


### #105 As a student, the dog turns its head to the right bin, says its name and wags its tail (GESTURE=dog)  [New, 8 pts]

**Acceptance criteria**
- Head yaw to the bin angle (limits: yaw -35..35, pitch -20..20); speed never above 60.
- Voice: ready-made MP3 played with `mpg123 -q`; tail wag with `do_action("wag_tail")`.
- All dog moves in `gesture.py` only; `dog.close()` always called, dog lying at the end.
- Yaw angles calibrated at the real bins.
- Run inside a normal ssh session (not a one-line ssh command) so the servos work.
- Order on the dog: centre the object, take the photo, head back to the start position, classify, then turn to the bin (see the centring story). `reset_position()` can stop it at any moment.
- The bins are placed in front of the dog, inside the head rotation range: the dog only turns its head, never its body.

**Validation:** PC (sim and mocked Pidog) then dog.

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [x] #106 [PC] Write the dog gesture against a mocked Pidog (limits and speed asserted in tests)
- [x] #107 [PC] Add safety guard: refuse speed > 60 and out-of-range angles
- [ ] #108 [DOG] Dry check: import and instantiate checks only, no movement
- [x] #109 [DOG] First head turn, then voice and tail (owner present, dog on the floor)
- [ ] #110 [DOG] Calibrate yaw per bin at the real bin positions


### #111 As a student, I generate the dog's voice files with the school TTS so that no API key is needed on the Pi  [New, 3 pts]

**Acceptance criteria**
- One MP3 per bin name and one for "not sure", made on the laptop with `school-tts` (voice e.g. `female-british-english`).
- Real file format checked (mpg123 plays MP3 only; WAV needs aplay).
- Files stored in the project; no key on the Pi.

**Validation:** PC (playback), dog (speaker).

- [x] #112 [PC] Script to generate the audio files from labels.json
- [x] #113 [PC] Check format and playback
- [x] #114 [DOG] Play one file on the dog speaker


### #115 As a student, I deploy to ~/projects/lanfr144 on the Pi and run it in my own time slot  [New, 3 pts]

**Acceptance criteria**
- Project copied with Git (or scp) to `~/projects/lanfr144/recycling-helper`.
- Procedure in the README: check nobody uses the dog, stop Buddy, start in a normal ssh session `CAMERA=dog GESTURE=dog PORT=8101 python app.py` (port 8102 for the second student), Ctrl+C at the end, dog lying down.
- Time slots agreed with the other student; the flag file shows availability.
- Week 3 checkpoint: runs on the dog.
- No Docker on the Pi: the project runs with `/usr/bin/python3`; `scripts/check_prereqs.py` runs there without Docker (read-only).

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [ ] #116 [PC] Write the deployment checklist (README)
- [x] #117 [DOG] Copy the project to ~/projects/lanfr144
- [ ] #118 [DOG] First run with GESTURE=sim on the Pi (no movement)
- [ ] #119 [DOG] First run with GESTURE=dog (owner present)
- [ ] #120 [PC] Write the Week 3 review (pass/fail)
- [x] #195 [PC] Deployment tooling for the dog: make_dog_env.py, todo_wsl.sh app-copy / app-once / app-run


### #121 As a student, every part is validated on the PC and then on the dog so that nothing is only tested in one place  [New, 3 pts]

**Acceptance criteria**
- A validation matrix (part x PC x dog) in `docs/validation.md`: environment, camera, classifier, gesture, web page, safety guard.
- Each cell: command, expected result, actual result, date.
- Anything that fails on the dog is fixed in the spec first, then plan/tasks, then the code.

- [x] #122 [PC] Create docs/validation.md with the matrix
- [ ] #123 [PC] Fill the PC column (all green before going to the dog)
- [ ] #124 [DOG] Fill the dog column during own time slots


### #125 As a user, the web page shows the video, the decision (category and confidence) and a log  [New, 5 pts]

**Acceptance criteria**
- Live video (or the current photo in folder mode).
- Last decision: category, confidence, "sure"/"not sure", the gesture performed (or simulated).
- Scrolling log with time, category, confidence and action.
- Works on the PC (port 8101/8102) and on the dog.
- The web page has a "Back to start position" button (see the reset story) and shows the saved log entries with their photo (see the log story).

**Validation:** PC, then dog.

- [ ] #126 [PC] Describe the page in spec.md (what the user sees)
- [x] #127 [PC] Implement video, decision and log
- [x] #128 [PC] Automated test of the API (decision and log endpoints)
- [ ] #129 [DOG] Open the page on the dog's network and check video and log


### #130 As a user, I can correct a wrong answer and the photo is saved under the right category in my training data  [New, 3 pts]

**Acceptance criteria**
- Each log entry has a "correct category" choice.
- The photo is saved in `data/<category>/` with a unique name; the correction is logged.
- Only known categories are accepted; no path traversal in file names.
- Retraining can use the new photos.
- A correction also updates the log entry of that object (see the log story).

**Validation:** PC, then dog.

- [x] #131 [PC] Describe the correction flow in spec.md
- [x] #132 [PC] Implement the correction endpoint and storage
- [x] #133 [PC] Tests: valid category, unknown category, unsafe name
- [ ] #134 [DOG] Check storage location and free space on the Pi
- [x] #197 [PC] train.py reads the corrected photos; scripts/export_dataset.py (AC-10)


### #167 As a user, the dog centres the object in the camera image before taking the photo so that it looks at the right object and the photo is better  [New, 8 pts]

**Goal:** the object shown is placed in the middle of the image before the picture used for classification is taken. Then the head goes back to its start position and the bin choice happens.

**Acceptance criteria**
- Sequence: frame -> locate the object -> centre it (small head moves) -> take the photo -> head back to the start position -> classify -> decide -> gesture (bin, voice, tail) or tilt if not sure.
- Centring uses small steps within the safety limits (yaw -35..35, pitch -20..20, speed <= 60) and a maximum number of steps.
- If no object is found or it is out of reach, the head does not go beyond the limits, the dog tilts its head and says it does not see an object, and nothing is classified.
- The photo is taken only when the object is centred within a tolerance (configurable). This centred photo is the one saved in the log.
- The head always returns to the start position after the photo, even on error.
- PC: the centring is simulated on screen (a head indicator moves and the picture is shown centred); same decision data as on the dog.
- How the object is located (for example the largest object on a plain background) is decided in plan.md.
- At the start of an exercise the dog may sit up so that the camera is higher; "start position" for the head means its neutral position in that posture.
- The bins are in front of the dog, inside the head rotation range (yaw -35..35): the body never turns.

**Validation:** PC (simulation), then dog (owner present, dog on the floor).

**Decision (owner, 2026-12-04):** centre the objects shown in the camera image; return the head to its start position after the photo, then do all the bin-choice processing.

> **Dog rule:** no command to the PiDog without the owner's explicit approval.

- [x] #168 [PC] Describe the sequence and the centring behaviour in spec.md (what a person sees)
- [ ] #169 [PC] Choose and test the object locator on test_photos/ (offset from the image centre)
- [x] #170 [PC] Implement centring in the gesture layer: limits, maximum steps, head back to start, mock dog head drawn on the page, no image shifting (AC-17)
- [x] #171 [PC] Test: object off-centre, not found, out of reach; head back at start in every case
- [x] #172 [DOG] Check the camera field of view and the pixel-to-angle mapping (read-only first, owner approval)
- [ ] #173 [DOG] First centring on the dog (owner present, dog on the floor), then photo, head home, bin turn


### #174 As a user, I can send the dog back to its start position (two finger snaps, Esc key or a web button) so that I can stop it when it looks at the wrong object  [New, 8 pts]

**Goal:** a quick way to put the dog back in its start position, for example when it looks at another object than the one intended.

**Acceptance criteria**
- One function `reset_position()` in the gesture layer stops the current movement, cancels the processing of the current object and puts the dog back in its start position (lying down). The three triggers below call this same function.
- Two finger snaps heard by a microphone (within a short time window, configurable threshold) trigger it.
- The `Esc` key on the keyboard triggers it (in the terminal, a lone Esc must be told apart from arrow-key sequences).
- The web page has a "Back to start position" button that triggers it.
- The reset has priority over everything else and is written to the log with its source (snaps, key, web).
- The dog's own barks must not trigger the snap detector (listening is paused while the dog speaks).
- PC: the on-screen head returns to the centre; snaps use the PC microphone, and are skipped with a message if there is none.
- The start position is lying down (owner decision 2026-12-04). At the start of an exercise the dog may sit up so that the camera is higher; the reset brings it back to lying down.
- Microphone: the owner allowed a read-only check on the dog (`arecord -l`; the dog is used only by the owner for now). The result is recorded here before the snap detector is built.

**Validation:** PC, then dog (owner present).

**Decision (owner, 2026-12-04):** two finger snaps, the Esc key and a web button return the dog to its start position (lying down).

> **Dog rule:** no command to the PiDog without the owner's explicit approval.

- [ ] #175 [PC] Describe the reset behaviour in spec.md (start position: lying down; the dog may sit up at the start of an exercise)
- [ ] #176 [PC] Implement reset_position() and the Esc key listener
- [ ] #177 [PC] Add the "Back to start position" button to the web page
- [ ] #178 [PC] Implement two-snap detection (audio level peaks) with a configurable threshold and test it with recordings
- [ ] #179 [PC] Tests: reset during centring, during speech and while idle; it cancels the current object
- [ ] #180 [DOG] Check read-only whether the dog has a microphone (arecord -l), owner approval first
- [ ] #181 [DOG] Reset test on the dog (owner present): Esc in the ssh session, web button, two snaps


### #182 As a user, I get a saved log with the photo of the object, the date, dog information and the bin chosen so that I can check what the dog did  [New, 5 pts]

**Acceptance criteria**
- One entry per object in `logs/`: a JSON Lines file plus one photo file per entry.
- Each entry has: ISO date and time, the centred photo, category, confidence, threshold used, decision (bin name and colour, or "not sure"), gesture performed, mode and settings (CAMERA, GESTURE), dog information (head angles, centring steps, battery voltage, ultrasonic distance when available) and reset events with their source.
- On the PC the dog information fields are simulated or empty, never invented.
- When the user corrects an answer, the entry is updated (corrected category) and the photo is also saved under the right category.
- The web page shows the latest entries with their photo.
- `logs/` is listed in `.gitignore` (photos stay local). Only objects are photographed, never people.

**Validation:** PC, then dog.

**Decision (owner, 2026-12-04):** save a log with the photo of the object shown, the date, other useful dog information and the bin where the dog puts the object.

- [x] #183 [PC] Define the log entry format in spec.md
- [x] #184 [PC] Implement the log writer (JSON Lines and photo files)
- [x] #185 [PC] Show the log with photos in the web page
- [x] #186 [PC] Test: one entry per object, a correction updates the entry, no entry when no object is found
- [ ] #187 [DOG] Check read-only where battery, ultrasonic distance and head angles can be read (owner approval first)
- [ ] #188 [DOG] Validate on the dog: entries filled with real dog information


## Sprint 4 - Polish and show (2026-12-31 to 2027-01-06) - 5 stories, 13 points


### #135 As a user, when the classifier is not sure enough, the dog tilts its head and says so  [New, 2 pts]

**Acceptance criteria**
- Confidence limit configurable (`CONF_THRESHOLD`, default chosen from the test report, adjustable on the web page).
- Below the limit: tilt head and say "not sure" (dog) / `[SIM] tilt_head` and on-screen indicator (PC); no head turn to a bin.
- At or above the limit: head turn, bin name, tail wag.
- Behaviour at exactly the threshold is specified and tested.

**Validation:** PC (sim) then dog.

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".

- [x] #136 [PC] Update spec.md first: threshold rule and boundary case
- [x] #137 [PC] Implement the decision rule and tests (below, equal, above)
- [ ] #138 [PC] Choose a default threshold from the accuracy report and justify it in the README
- [ ] #139 [DOG] Test the not-sure reaction with an unclear object (owner present)
- [x] #198 [PC] Calibration of the probabilities (temperature) and limits per class: scripts/calibrate.py


### #140 As a student, the code respects the safety rules so that the dog and the school server are protected  [New, 3 pts]

**Acceptance criteria (rules of the Student Guide, checked in the live demo, part of 'The application works' (7 points))**
- Speed never above 60; head yaw -35..35 and pitch -20..20; clean stop (Ctrl+C: dog lying, `close()` called).
- Own folder and own Git repository; the other student's files and `pidog-open-day` are never edited.
- No secret in Git (`.env` ignored, key only in `SCHOOL_API_KEY`).
- No people in photos; only the school AI server (the address in SCHOOL_BASE_URL (.env)) is called.
- The reset has priority over every movement; centring never goes beyond the yaw/pitch limits or speed 60.

**Validation:** PC (automated checks) and dog.

- [x] #141 [PC] Automated checks: speed and angle limits asserted in tests
- [ ] #142 [PC] Secret scan before each commit (no key in repo)
- [ ] #143 [PC] Clean-stop test (SIGINT) with mocked Pidog
- [ ] #144 [DOG] Check clean stop on the real dog (owner present)


### #145 As a student, the README lets someone else run the project and lists honestly what does not work  [New, 3 pts]

**Acceptance criteria (graded: Demo and understanding, 5 points)**
- Install and run on PC and on the dog, step by step.
- Test report (data, accuracy per category, confusions, school-model comparison).
- Honest list: what does not work, what I would improve.
- Consistent with specs/ and the code.

- [ ] #146 [PC] Write README (install, run, settings, safety)
- [ ] #147 [PC] Add the test report and the honest limits
- [ ] #148 [PC] A classmate follows the README on a clean setup


### #149 As a student, I rehearse a 5-minute live demo on items the dog has never seen  [New, 3 pts]

**Acceptance criteria**
- Clear 5-minute demo: simulation on the PC and live on the dog (if available), items the dog has never seen.
- 1 minute on how the classifier was trained and what I would improve.
- I can explain any part of my code the teacher picks, especially every line that moves a motor.
- Final comparison of the two students' accuracy results.

**Fallback:** if the dog is unavailable, the full demo runs in simulation on the PC.

> **Dog rule:** never send a command to the PiDog without the owner's explicit approval. Checks (read-only) are allowed when the owner says the dog is available. No movement without a separate "go".
- The live demo is on Thursday 2027-01-07 (owner, 2026-12-05).

- [ ] #150 [PC] Write the demo script and the item list (unseen items)
- [ ] #151 [PC] Rehearse in simulation
- [ ] #152 [DOG] Rehearse on the dog (own slot, owner present)
- [ ] #153 [PC] Prepare the accuracy comparison with the other student
- [ ] #154 [PC] Write the Week 4 review (pass/fail)
- [x] #196 [PC] Day-one procedure for the dog (docs/day-one.md)


### #155 As a student, I show that the spec changed before the code every time so that the SDD process is traceable  [New, 2 pts]

**Acceptance criteria (graded: Spec-driven process, 4 points)**
- Git history shows spec/plan/tasks commits before the matching code commits.
- principles, spec, plan and tasks agree with each other and with the code.
- Every task has a check and a commit; Taiga exports are committed.
- Weekly pass/fail reviews are written (weeks 1 to 4).

- [ ] #156 [PC] Audit Git history: spec before code for each change
- [ ] #157 [PC] Final Taiga export committed to docs/taiga/
- [ ] #158 [PC] Check consistency of the four specs and the code
