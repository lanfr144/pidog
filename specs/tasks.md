# Tasks (generated from the Taiga export by scripts/export_taiga.py; commit `TG-<ref> text`)

Rule: change `spec.md` first, then `plan.md` and this list, then the code.


## Sprint 1 - Set up and collect (2026-12-03 to 2026-12-09)


**TG-9** As a student, I can set up the development environment on my PC (WSL) so that I can build and test without the dog (2 pts)

- [x] TG-10 [PC] Write docs/environment-pc.md (WSL, system python vs miniforge, apt packages)
  Check: file exists; a classmate can rebuild the PC set-up from it
- [x] TG-11 [PC] Document the SunFounder install.py patch (trixie/sid version check) and why
  Check: patched installers run on `trixie/sid`; the text says why
- [x] TG-12 [PC] Create requirements.txt (PC) and requirements-dog.txt (extra pip packages on the Pi)
  Check: `pip install -r requirements-pc.txt` works in a clean venv; Pi file adds nothing the Pi already has
- [x] TG-13 [PC] Keep scripts/check_pidog.sh and store the last report in docs/
  Check: `bash scripts/check_pidog.sh` runs read-only; report saved in docs/
- [x] TG-14 [PC] Create .env.example (PIDOG_HOST, PIDOG_SSH_USER, PIDOG_REMOTE_DIR, PIDOG_BASE_URL, SCHOOL_API_KEY, CAMERA, GESTURE, PORT, CONF_THRESHOLD) with no secret
  Check: every name used by `check_prereqs.py` is in `.env.example`; no secret value

**TG-15** As a student, I can prepare my workspace on the PiDog (~/projects/lanfr144) so that my project can run there (3 pts)

- [x] TG-16 [DOG] Check that nobody is using the dog (ps aux, Buddy state)
  Check: `ps aux` shows no `main.py` / `app.py`; Buddy asleep
- [x] TG-17 [DOG] Create ~/projects/lanfr144 and the venv (--system-site-packages)
  Check: folder and `.venv` exist on the Pi; `which python` points into `.venv`
- [x] TG-18 [DOG] pip install -r requirements-dog.txt
  Check: `pip install -r requirements-dog.txt` ends without error on the Pi
- [x] TG-19 [DOG] Verify imports: pidog, cv2, onnxruntime, picamera2 (no movement)
  Check: `python3 -c 'import cv2, onnxruntime'` prints no error; `check_prereqs.py` shows no missing package
- [x] TG-20 [DOG] Verify the school AI server is reachable from the Pi (/v1/models)
  Check: `curl` to `/v1/models` from the Pi gives 200 or 401, not a network error
- [x] TG-21 [DOG] Record the results in docs/environment-dog.md
  Check: `docs/environment-dog.md` table filled and committed
- [ ] TG-159 [DOG] Hardware smoke test: wag tail + 3 barks with scripts/dog_hello.py (owner runs it, Buddy stopped)
  Check: owner runs `dog_hello.py --go`: tail wags, 3 barks heard, head and tail end centred, legs did not move

**TG-22** As a student, I can version the project in Git and export Taiga to Git so that specs, tasks and code stay in sync (5 pts)

- [x] TG-23 [PC] Configure the GitHub remote and branch strategy
  Check: `git push` works; `git remote -v` shows the GitHub URL
- [x] TG-24 [PC] Complete .gitignore (.env, .venv, .lgd-nfy*, __pycache__, large datasets decision)
  Check: `git status` never shows `.env`, `PIDOG_STATUS`, photos or logs
- [x] TG-25 [PC] Write scripts/export_taiga.py (API -> docs/taiga/*.json + backlog.md)
  Check: `python3 scripts/export_taiga.py` writes `docs/taiga/*.json`; `PYTHONPATH=src python3 -m unittest discover -s tests -t .` passes
- [x] TG-26 [PC] First Taiga export committed to Git
  Check: commit `TG-26` contains `docs/taiga/` and `specs/tasks.md` with 148 tasks
- [x] TG-27 [PC] Define commit convention "TG-<ref> text" and version tags X.Y.Z (1.0.0)
  Check: `git log --oneline` shows `TG-<ref>` on every commit made since 2026-12-11; tag `1.0.0` exists
- [x] TG-191 [PC] Add .gitattributes: text files use LF, no CR (development in WSL)
  Check: `git ls-files --eol` shows `i/lf` for every text file; `git add --renormalize .` changes nothing

**TG-28** As a student, I can see whether the PiDog is available via a flag file so that the app picks PC or dog mode and we do not collide (2 pts)

- [x] TG-29 [PC] Define the flag format (PIDOG_STATUS = available|unavailable at repo root, listed in .gitignore) in spec.md
  Check: `spec.md` section 3 and 6 describe the flag; missing file = unavailable
- [x] TG-30 [PC] scripts/pidog_status.sh get|set available|unavailable
  Check: `tests/test_status_script.py` passes (get, set, bad value, missing file)
- [x] TG-31 [PC] app.py reads the flag to choose default CAMERA/GESTURE (env overrides it)
  Check: `tests/test_config.py` passes: defaults from the flag, env overrides, `GESTURE=dog` refused on the PC
- [x] TG-32 [DOG] Place PIDOG_STATUS at the root of the repo copy on the Pi and test reading it (no movement)
  Check: on the Pi, `bash scripts/pidog_status.sh get` prints the flag; no movement

**TG-33** As a student, I write specs/principles.md so that the project rules are fixed before any code (2 pts)

- [x] TG-34 [PC] Draft specs/principles.md
  Check: file exists; each principle is short and testable
- [x] TG-35 [PC] Review against the Student Guide grading sheet
  Check: table in `principles.md` covers the 4 criteria of the guide's grading sheet
- [x] TG-36 [PC] Teacher approval recorded in the Git history
  Check: teacher's approval recorded (commit message or file in docs/)

**TG-37** As a student, I write specs/spec.md so that the behaviour of the recycling helper is unambiguous (5 pts)

- [x] TG-38 [PC] Write the Given/When/Then scenarios
  Check: each scenario has Given/When/Then and a number (5.1 to 5.11)
- [x] TG-39 [PC] Write the categories and confidence-limit sections
  Check: categories table matches `labels.json`; limits per bin in section 6 and 7
- [x] TG-40 [PC] Write the dog appendix (moves, speeds <= 60, yaw -35..35, pitch -20..20)
  Check: dog appendix values match the guide: speed <= 60, yaw -35..35, pitch -20..20
- [x] TG-41 [PC] Write the simulation behaviour: the dog actuator on a mock dog prints [SIM] lines, the page draws the head from the mock state (spec 3, 10)
  Check: scenario for simulation prints the `[SIM] ...` line
- [x] TG-42 [PC] Teacher approval
  Check: teacher's approval recorded

**TG-43** As a student, I write specs/plan.md and specs/tasks.md and keep them in sync with Taiga (3 pts)

- [x] TG-44 [PC] Write specs/plan.md
  Check: every layer of the plan has an interface that appears in the spec
- [x] TG-45 [PC] Generate specs/tasks.md from the Taiga export
  Check: `python3 scripts/export_taiga.py` regenerates `specs/tasks.md`; every task has a check
- [x] TG-46 [PC] Write the weekly review template (pass/fail, what changed in the spec)
  Check: `weekly_review_template.md` has pass/fail, PC/dog and spec changes
- [x] TG-47 [PC] Write the Week 1 review
  Check: `week1_review.md` completed on 2026-12-09, every line pass/fail with evidence

**TG-48** As a student, I choose 3 to 11 bins (a colour plus one or several waste classes) matching the school bins so that the dog points to real bins (2 pts)

- [x] TG-49 [PC] Ask which bins exist at school (names, colours, order) - DONE: PMC (yellow), Paper (blue), Glass (green), black bin added 2026-12-05; teacher's 3 printed bins: blue, yellow, white (2026-12-08), so glass is white by default
  Check: school bin list written in spec section 4
- [x] TG-50 [PC] Write labels.json (catalogue of classes) and the settings BINS, BIN_YAWS, CONF_THRESHOLDS: default 3 bins blue=paper+cardboard, white=glass, yellow=plastic+metal; 3 to 11 bins (spec 4, v2.6)
  Check: `labels.json` loads in `config.py` (test passes); the default bins are the teacher's 3 printed bins (blue, white, yellow)
- [x] TG-51 [PC] Propose one yaw angle per bin (within -35..35) as a first estimate
  Check: every yaw in `labels.json` is inside -35..35 (test passes)

**TG-52** As a student, I collect and split my own photos so that I have training data and a test set the model never saw (8 pts)

- [x] TG-53 [PC] Write the photo-taking protocol
  Check: `docs/photo-protocol.md` says set-up, counts, names, no people
- [ ] TG-54 [PC] Take photos with the laptop webcam / phone
  Check: at least 10 objects per label photographed; files named `<label>_<object>_<nnn>.jpg`
- [x] TG-55 [PC] Split train / test (about 80 / 20) and count per category
  Check: `python3 scripts/split_dataset.py` prints counts per label; no object on both sides (test passes)
- [ ] TG-56 [PC] Check there are no people in the photos
  Check: `python3 scripts/check_no_people.py data/raw` run, flagged photos looked at by eye

**TG-57** As a student, I run Buddy and one SunFounder example on the dog so that I know how the dog behaves (week 1 goal) (2 pts)

- [x] TG-58 [DOG] Read Buddy main.py and the SunFounder examples (read-only)
  Check: owner notes what Buddy's `main.py` and the examples do; nothing run
- [x] TG-59 [DOG] Run Buddy once (owner present, own time slot)
  Check: Buddy ran once in the owner's time slot; written in the review

**TG-160** As a student, I can run the project in Docker on my PC so that all prerequisites are verified and the PC setup is reproducible (5 pts)

- [ ] TG-60 [DOG] Run one SunFounder example (owner present)
  Check: SunFounder examples move the legs and are NOT run (burnt servo): replace by a head/tail-only check (dog_hello.py --go)
- [x] TG-161 [PC] Write requirements.txt (PC dependencies only) and the Dockerfile
  Check: `docker build .` succeeds
- [x] TG-162 [PC] docker-compose.yml with env_file .env, and docker-compose.webcam.yml for /dev/video0
  Check: `docker compose config` shows `env_file` and the webcam device
- [x] TG-163 [PC] scripts/check_prereqs.py: Python, packages, .env names, folders, camera device, school server; exit code not zero if something is missing
  Check: `python3 scripts/check_prereqs.py` exits 1 when a required item is missing, 0 when all present
- [x] TG-164 [PC] Test: docker compose run --rm check passes; remove one package and see it detected
  Check: remove one package: `docker compose run --rm check` reports it and exits 1
- [x] TG-165 [PC] README section "Run with Docker" (PC only, the Pi does not use Docker)
  Check: README section "Run with Docker" followed on a clean WSL by the owner
- [x] TG-166 [DOG] Run scripts/check_prereqs.py on the Pi without Docker (read-only, owner approval first)
  Check: on the Pi `python3 scripts/check_prereqs.py` runs read-only; result written in `docs/environment-dog.md`

## Sprint 2 - Train and test (2026-12-10 to 2026-12-16)


**TG-61** As a student, I train an image classifier on my laptop and export it to ONNX so that it runs on the PC and on the Pi (8 pts)

- [x] TG-62 [PC] Write train.py (fine-tune pretrained network, fixed seed)
  Check: (check to write at the start of its sprint)
- [x] TG-63 [PC] Export to ONNX and write classes.json
  Check: (check to write at the start of its sprint)
- [x] TG-64 [PC] Check the ONNX file with onnxruntime only (no torch import)
  Check: (check to write at the start of its sprint)
- [ ] TG-65 [PC] Record training settings and library versions in the README
  Check: (check to write at the start of its sprint)
- [x] TG-192 [PC] Prepare the CRAB photos: crops per object, not in Git (licence)
  Check: (check to write at the start of its sprint)
- [x] TG-193 [PC] Train two models, old (public photos) and all (+ CRAB), and compare them
  Check: (check to write at the start of its sprint)
- [ ] TG-194 [PC] Train with own dog-camera photos and choose the limits on validation
  Check: (check to write at the start of its sprint)
- [x] TG-199 [PC] Training options for the dog-camera photos: --own-repeat and --aug strong
  Check: (check to write at the start of its sprint)

**TG-66** As a student, I evaluate the classifier on photos it has never seen so that I can report accuracy per category and the main confusions (3 pts)

- [x] TG-67 [PC] Write evaluate.py (accuracy per category, confusion matrix)
  Check: (check to write at the start of its sprint)
- [ ] TG-68 [PC] Run on test_photos/ and save the report
  Check: (check to write at the start of its sprint)
- [ ] TG-69 [PC] Analyse the confusions and write the explanation in the README
  Check: (check to write at the start of its sprint)
- [ ] TG-70 [PC] Write the Week 2 review (pass/fail)
  Check: (check to write at the start of its sprint)

**TG-71** As a developer, I use classifier.py (photo in, category and confidence out) so that the classifier knows nothing about the dog (3 pts)

- [ ] TG-72 [PC] Define the interface in plan.md first (spec before code)
  Check: (check to write at the start of its sprint)
- [x] TG-73 [PC] Implement classifier.py
  Check: (check to write at the start of its sprint)
- [ ] TG-74 [PC] Unit tests with test_photos/ samples
  Check: (check to write at the start of its sprint)
- [x] TG-75 [DOG] Run the same tests on the Pi (CPU time per image noted)
  Check: (check to write at the start of its sprint)

**TG-76** As a student, I can choose the picture source with CAMERA=webcam or CAMERA=folder so that I can test without the dog (5 pts)

- [ ] TG-77 [PC] Write the camera interface in plan.md
  Check: (check to write at the start of its sprint)
- [x] TG-78 [PC] Implement the folder source
  Check: (check to write at the start of its sprint)
- [ ] TG-79 [PC] Implement the webcam source (decision: WSL and Docker; CAMERA=folder is the fallback)
  Check: (check to write at the start of its sprint)
- [x] TG-80 [PC] Unit tests with a fake source
  Check: (check to write at the start of its sprint)
- [ ] TG-189 [PC] Attach the USB webcam to WSL with usbipd-win and check /dev/video0 (UVC/V4L2 kernel support)
  Check: (check to write at the start of its sprint)
- [ ] TG-190 [PC] Test the webcam inside the Docker container with docker-compose.webcam.yml
  Check: (check to write at the start of its sprint)

**TG-81** As a student, I can see what the dog would do with GESTURE=sim so that I can test the behaviour without the dog (3 pts)

- [x] TG-82 [PC] Define the gesture interface (category in, gesture out)
  Check: (check to write at the start of its sprint)
- [x] TG-83 [PC] Implement the sim gesture and the bin-to-yaw table (config)
  Check: (check to write at the start of its sprint)
- [ ] TG-84 [PC] Unit tests for every category and for "not sure"
  Check: (check to write at the start of its sprint)

**TG-85** As a user, when the dog is not available, I see on screen the head turning toward the right bin so that I can follow the behaviour (5 pts)

- [ ] TG-86 [PC] Describe the head indicator in spec.md (what a person sees: the head of the mock dog drawn on the page)
  Check: (check to write at the start of its sprint)
- [ ] TG-87 [PC] Implement the indicator in the web page
  Check: (check to write at the start of its sprint)
- [ ] TG-88 [PC] Test every bin and the not-sure case
  Check: (check to write at the start of its sprint)

**TG-89** As a developer, app.py joins camera, classifier and gesture so that the whole chain runs in simulation on the PC (5 pts)

- [ ] TG-90 [PC] Write the glue sequence in plan.md (frame -> centre -> photo -> head home -> classify -> decide -> gesture)
  Check: (check to write at the start of its sprint)
- [x] TG-91 [PC] Implement app.py with settings from .env
  Check: (check to write at the start of its sprint)
- [ ] TG-92 [PC] End-to-end test on test_photos/ in simulation
  Check: (check to write at the start of its sprint)

**TG-93** As a student, I compare my classifier with the school vision model so that I can include an experiment in my report (3 pts)

- [x] TG-94 [PC] Write the experiment script (OpenAI-compatible client, base URL from SCHOOL_BASE_URL in .env)
  Check: (check to write at the start of its sprint)
- [ ] TG-95 [PC] Run on test_photos/ and compare accuracy
  Check: (check to write at the start of its sprint)
- [ ] TG-96 [PC] Write the findings in the README
  Check: (check to write at the start of its sprint)

## Sprint 3 - Put it on the dog (2026-12-17 to 2026-12-30)


**TG-97** As a student, I can take pictures with the dog camera (CAMERA=dog) so that the classifier sees what the dog sees (5 pts)

- [ ] TG-98 [PC] Write the dog camera source against a fake picamera2 (unit test)
  Check: (check to write at the start of its sprint)
- [ ] TG-99 [DOG] Check the camera is free, capture one test frame (no movement)
  Check: (check to write at the start of its sprint)
- [ ] TG-100 [DOG] Save a few frames and compare colours/angle with the laptop
  Check: (check to write at the start of its sprint)

**TG-101** As a student, I add photos taken with the dog camera and re-test so that the model works with the dog's colours and angle (3 pts)

- [ ] TG-102 [DOG] Take photos with the dog camera (owner approval, own slot)
  Check: (check to write at the start of its sprint)
- [ ] TG-103 [PC] Add them to data/ and test_photos/ and retrain
  Check: (check to write at the start of its sprint)
- [ ] TG-104 [PC] Re-run evaluate.py and compare laptop vs dog camera
  Check: (check to write at the start of its sprint)

**TG-105** As a student, the dog turns its head to the right bin, says its name and wags its tail (GESTURE=dog) (8 pts)

- [x] TG-106 [PC] Write the dog gesture against a mocked Pidog (limits and speed asserted in tests)
  Check: (check to write at the start of its sprint)
- [x] TG-107 [PC] Add safety guard: refuse speed > 60 and out-of-range angles
  Check: (check to write at the start of its sprint)
- [ ] TG-108 [DOG] Dry check: import and instantiate checks only, no movement
  Check: (check to write at the start of its sprint)
- [x] TG-109 [DOG] First head turn, then voice and tail (owner present, dog on the floor)
  Check: (check to write at the start of its sprint)
- [ ] TG-110 [DOG] Calibrate yaw per bin at the real bin positions
  Check: (check to write at the start of its sprint)

**TG-111** As a student, I generate the dog's voice files with the school TTS so that no API key is needed on the Pi (3 pts)

- [x] TG-112 [PC] Script to generate the audio files from labels.json
  Check: (check to write at the start of its sprint)
- [x] TG-113 [PC] Check format and playback
  Check: (check to write at the start of its sprint)
- [x] TG-114 [DOG] Play one file on the dog speaker
  Check: (check to write at the start of its sprint)

**TG-115** As a student, I deploy to ~/projects/lanfr144 on the Pi and run it in my own time slot (3 pts)

- [ ] TG-116 [PC] Write the deployment checklist (README)
  Check: (check to write at the start of its sprint)
- [x] TG-117 [DOG] Copy the project to ~/projects/lanfr144
  Check: (check to write at the start of its sprint)
- [ ] TG-118 [DOG] First run with GESTURE=sim on the Pi (no movement)
  Check: (check to write at the start of its sprint)
- [ ] TG-119 [DOG] First run with GESTURE=dog (owner present)
  Check: (check to write at the start of its sprint)
- [ ] TG-120 [PC] Write the Week 3 review (pass/fail)
  Check: (check to write at the start of its sprint)
- [x] TG-195 [PC] Deployment tooling for the dog: make_dog_env.py, todo_wsl.sh app-copy / app-once / app-run
  Check: (check to write at the start of its sprint)

**TG-121** As a student, every part is validated on the PC and then on the dog so that nothing is only tested in one place (3 pts)

- [x] TG-122 [PC] Create docs/validation.md with the matrix
  Check: (check to write at the start of its sprint)
- [ ] TG-123 [PC] Fill the PC column (all green before going to the dog)
  Check: (check to write at the start of its sprint)
- [ ] TG-124 [DOG] Fill the dog column during own time slots
  Check: (check to write at the start of its sprint)

**TG-125** As a user, the web page shows the video, the decision (category and confidence) and a log (5 pts)

- [ ] TG-126 [PC] Describe the page in spec.md (what the user sees)
  Check: (check to write at the start of its sprint)
- [x] TG-127 [PC] Implement video, decision and log
  Check: (check to write at the start of its sprint)
- [x] TG-128 [PC] Automated test of the API (decision and log endpoints)
  Check: (check to write at the start of its sprint)
- [ ] TG-129 [DOG] Open the page on the dog's network and check video and log
  Check: (check to write at the start of its sprint)

**TG-130** As a user, I can correct a wrong answer and the photo is saved under the right category in my training data (3 pts)

- [x] TG-131 [PC] Describe the correction flow in spec.md
  Check: (check to write at the start of its sprint)
- [x] TG-132 [PC] Implement the correction endpoint and storage
  Check: (check to write at the start of its sprint)
- [x] TG-133 [PC] Tests: valid category, unknown category, unsafe name
  Check: (check to write at the start of its sprint)
- [ ] TG-134 [DOG] Check storage location and free space on the Pi
  Check: (check to write at the start of its sprint)
- [x] TG-197 [PC] train.py reads the corrected photos; scripts/export_dataset.py (AC-10)
  Check: (check to write at the start of its sprint)

**TG-167** As a user, the dog centres the object in the camera image before taking the photo so that it looks at the right object and the photo is better (8 pts)

- [x] TG-168 [PC] Describe the sequence and the centring behaviour in spec.md (what a person sees)
  Check: (check to write at the start of its sprint)
- [ ] TG-169 [PC] Choose and test the object locator on test_photos/ (offset from the image centre)
  Check: (check to write at the start of its sprint)
- [x] TG-170 [PC] Implement centring in the gesture layer: limits, maximum steps, head back to start, mock dog head drawn on the page, no image shifting (AC-17)
  Check: (check to write at the start of its sprint)
- [x] TG-171 [PC] Test: object off-centre, not found, out of reach; head back at start in every case
  Check: (check to write at the start of its sprint)
- [x] TG-172 [DOG] Check the camera field of view and the pixel-to-angle mapping (read-only first, owner approval)
  Check: (check to write at the start of its sprint)
- [ ] TG-173 [DOG] First centring on the dog (owner present, dog on the floor), then photo, head home, bin turn
  Check: (check to write at the start of its sprint)

**TG-174** As a user, I can send the dog back to its start position (two finger snaps, Esc key or a web button) so that I can stop it when it looks at the wrong object (8 pts)

- [ ] TG-175 [PC] Describe the reset behaviour in spec.md (start position: lying down; the dog may sit up at the start of an exercise)
  Check: (check to write at the start of its sprint)
- [ ] TG-176 [PC] Implement reset_position() and the Esc key listener
  Check: (check to write at the start of its sprint)
- [ ] TG-177 [PC] Add the "Back to start position" button to the web page
  Check: (check to write at the start of its sprint)
- [ ] TG-178 [PC] Implement two-snap detection (audio level peaks) with a configurable threshold and test it with recordings
  Check: (check to write at the start of its sprint)
- [ ] TG-179 [PC] Tests: reset during centring, during speech and while idle; it cancels the current object
  Check: (check to write at the start of its sprint)
- [ ] TG-180 [DOG] Check read-only whether the dog has a microphone (arecord -l), owner approval first
  Check: (check to write at the start of its sprint)
- [ ] TG-181 [DOG] Reset test on the dog (owner present): Esc in the ssh session, web button, two snaps
  Check: (check to write at the start of its sprint)

**TG-182** As a user, I get a saved log with the photo of the object, the date, dog information and the bin chosen so that I can check what the dog did (5 pts)

- [x] TG-183 [PC] Define the log entry format in spec.md
  Check: (check to write at the start of its sprint)
- [x] TG-184 [PC] Implement the log writer (JSON Lines and photo files)
  Check: (check to write at the start of its sprint)
- [x] TG-185 [PC] Show the log with photos in the web page
  Check: (check to write at the start of its sprint)
- [x] TG-186 [PC] Test: one entry per object, a correction updates the entry, no entry when no object is found
  Check: (check to write at the start of its sprint)
- [ ] TG-187 [DOG] Check read-only where battery, ultrasonic distance and head angles can be read (owner approval first)
  Check: (check to write at the start of its sprint)
- [ ] TG-188 [DOG] Validate on the dog: entries filled with real dog information
  Check: (check to write at the start of its sprint)

## Sprint 4 - Polish and show (2026-12-31 to 2027-01-06)


**TG-135** As a user, when the classifier is not sure enough, the dog tilts its head and says so (2 pts)

- [x] TG-136 [PC] Update spec.md first: threshold rule and boundary case
  Check: (check to write at the start of its sprint)
- [x] TG-137 [PC] Implement the decision rule and tests (below, equal, above)
  Check: (check to write at the start of its sprint)
- [ ] TG-138 [PC] Choose a default threshold from the accuracy report and justify it in the README
  Check: (check to write at the start of its sprint)
- [ ] TG-139 [DOG] Test the not-sure reaction with an unclear object (owner present)
  Check: (check to write at the start of its sprint)
- [x] TG-198 [PC] Calibration of the probabilities (temperature) and limits per class: scripts/calibrate.py
  Check: (check to write at the start of its sprint)

**TG-140** As a student, the code respects the safety rules so that the dog and the school server are protected (3 pts)

- [x] TG-141 [PC] Automated checks: speed and angle limits asserted in tests
  Check: (check to write at the start of its sprint)
- [ ] TG-142 [PC] Secret scan before each commit (no key in repo)
  Check: (check to write at the start of its sprint)
- [ ] TG-143 [PC] Clean-stop test (SIGINT) with mocked Pidog
  Check: (check to write at the start of its sprint)
- [ ] TG-144 [DOG] Check clean stop on the real dog (owner present)
  Check: (check to write at the start of its sprint)

**TG-145** As a student, the README lets someone else run the project and lists honestly what does not work (3 pts)

- [ ] TG-146 [PC] Write README (install, run, settings, safety)
  Check: (check to write at the start of its sprint)
- [ ] TG-147 [PC] Add the test report and the honest limits
  Check: (check to write at the start of its sprint)
- [ ] TG-148 [PC] A classmate follows the README on a clean setup
  Check: (check to write at the start of its sprint)

**TG-149** As a student, I rehearse a 5-minute live demo on items the dog has never seen (3 pts)

- [ ] TG-150 [PC] Write the demo script and the item list (unseen items)
  Check: (check to write at the start of its sprint)
- [ ] TG-151 [PC] Rehearse in simulation
  Check: (check to write at the start of its sprint)
- [ ] TG-152 [DOG] Rehearse on the dog (own slot, owner present)
  Check: (check to write at the start of its sprint)
- [ ] TG-153 [PC] Prepare the accuracy comparison with the other student
  Check: (check to write at the start of its sprint)
- [ ] TG-154 [PC] Write the Week 4 review (pass/fail)
  Check: (check to write at the start of its sprint)
- [x] TG-196 [PC] Day-one procedure for the dog (docs/day-one.md)
  Check: (check to write at the start of its sprint)

**TG-155** As a student, I show that the spec changed before the code every time so that the SDD process is traceable (2 pts)

- [ ] TG-156 [PC] Audit Git history: spec before code for each change
  Check: (check to write at the start of its sprint)
- [ ] TG-157 [PC] Final Taiga export committed to docs/taiga/
  Check: (check to write at the start of its sprint)
- [ ] TG-158 [PC] Check consistency of the four specs and the code
  Check: (check to write at the start of its sprint)
