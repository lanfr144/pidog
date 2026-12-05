# Tasks (generated from the Taiga export by scripts/export_taiga.py; commit `TG-<ref> text`)

First version generated on 2026-12-05 from the backlog (status at that date); the next `python3 scripts/export_taiga.py` overwrites it from Taiga.

Rule: change `spec.md` first, then `plan.md` and this list, then the code.


## Sprint 1 - Set up and collect (2026-12-03 to 2026-12-09)


**TG-9** As a student, I can set up the development environment on my PC (WSL) so that I can build and test without the dog (2 pts)

- [ ] TG-10 [PC] Write docs/environment-pc.md (WSL, system python vs miniforge, apt packages)
- [ ] TG-11 [PC] Document the SunFounder install.py patch (trixie/sid version check) and why
- [ ] TG-12 [PC] Create requirements.txt (PC) and requirements-dog.txt (extra pip packages on the Pi)
- [ ] TG-13 [PC] Keep scripts/check_pidog.sh and store the last report in docs/
- [ ] TG-14 [PC] Create .env.example (PIDOG_HOST, PIDOG_SSH_USER, PIDOG_REMOTE_DIR, PIDOG_BASE_URL, SCHOOL_API_KEY, CAMERA, GESTURE, PORT, CONF_THRESHOLD) with no secret

**TG-15** As a student, I can prepare my workspace on the PiDog (~/projects/lanfr144) so that my project can run there (3 pts)

- [ ] TG-16 [DOG] Check that nobody is using the dog (ps aux, Buddy state)
- [ ] TG-17 [DOG] Create ~/projects/lanfr144 and the venv (--system-site-packages)
- [ ] TG-18 [DOG] pip install -r requirements-dog.txt
- [ ] TG-19 [DOG] Verify imports: pidog, cv2, onnxruntime, picamera2 (no movement)
- [ ] TG-20 [DOG] Verify the school AI server is reachable from the Pi (/v1/models)
- [ ] TG-21 [DOG] Record the results in docs/environment-dog.md
- [ ] TG-159 [DOG] Hardware smoke test: wag tail + 3 barks with scripts/dog_hello.py (owner runs it, Buddy stopped)

**TG-22** As a student, I can version the project in Git and export Taiga to Git so that specs, tasks and code stay in sync (5 pts)

- [ ] TG-23 [PC] Configure the GitHub remote and branch strategy
- [ ] TG-24 [PC] Complete .gitignore (.env, .venv, .lgd-nfy*, __pycache__, large datasets decision)
- [ ] TG-25 [PC] Write scripts/export_taiga.py (API -> docs/taiga/*.json + backlog.md)
- [ ] TG-26 [PC] First Taiga export committed to Git
- [ ] TG-27 [PC] Define commit convention "TG-<ref> text" and version tags X.Y.Z (1.0.0)
- [ ] TG-191 [PC] Add .gitattributes: text files use LF, no CR (development in WSL)

**TG-28** As a student, I can see whether the PiDog is available via a flag file so that the app picks PC or dog mode and we do not collide (2 pts)

- [ ] TG-29 [PC] Define the flag format (PIDOG_STATUS = available|unavailable at repo root, listed in .gitignore) in spec.md
- [ ] TG-30 [PC] scripts/pidog_status.sh get|set available|unavailable
- [ ] TG-31 [PC] app.py reads the flag to choose default CAMERA/GESTURE (env overrides it)
- [ ] TG-32 [DOG] Place PIDOG_STATUS at the root of the repo copy on the Pi and test reading it (no movement)

**TG-33** As a student, I write specs/principles.md so that the project rules are fixed before any code (2 pts)

- [ ] TG-34 [PC] Draft specs/principles.md
- [ ] TG-35 [PC] Review against the Student Guide grading sheet
- [ ] TG-36 [PC] Teacher approval recorded in the Git history

**TG-37** As a student, I write specs/spec.md so that the behaviour of the recycling helper is unambiguous (5 pts)

- [ ] TG-38 [PC] Write the Given/When/Then scenarios
- [ ] TG-39 [PC] Write the categories and confidence-limit sections
- [ ] TG-40 [PC] Write the dog appendix (moves, speeds <= 60, yaw -35..35, pitch -20..20)
- [ ] TG-41 [PC] Write the on-screen simulation behaviour
- [ ] TG-42 [PC] Teacher approval

**TG-43** As a student, I write specs/plan.md and specs/tasks.md and keep them in sync with Taiga (3 pts)

- [ ] TG-44 [PC] Write specs/plan.md
- [ ] TG-45 [PC] Generate specs/tasks.md from the Taiga export
- [ ] TG-46 [PC] Write the weekly review template (pass/fail, what changed in the spec)
- [ ] TG-47 [PC] Write the Week 1 review

**TG-48** As a student, I choose 4 to 6 waste categories matching the school bins so that the dog points to real bins (2 pts)

- [x] TG-49 [PC] Ask which bins exist at school - DONE: PMC (yellow), Paper (blue), Glass (green), black bin added 2026-12-05
- [ ] TG-50 [PC] Write labels.json and the bin colour table: pmc/yellow, paper/blue, glass/green + residual/black
- [ ] TG-51 [PC] Propose one yaw angle per bin (within -35..35) as a first estimate

**TG-52** As a student, I collect and split my own photos so that I have training data and a test set the model never saw (8 pts)

- [ ] TG-53 [PC] Write the photo-taking protocol
- [ ] TG-54 [PC] Take photos with the laptop webcam / phone
- [ ] TG-55 [PC] Split train / test (about 80 / 20) and count per category
- [ ] TG-56 [PC] Check there are no people in the photos

**TG-57** As a student, I run Buddy and one SunFounder example on the dog so that I know how the dog behaves (week 1 goal) (2 pts)

- [ ] TG-58 [DOG] Read Buddy main.py and the SunFounder examples (read-only)
- [ ] TG-59 [DOG] Run Buddy once (owner present, own time slot)
- [ ] TG-60 [DOG] Run one SunFounder example (owner present)

**TG-160** As a student, I can run the project in Docker on my PC so that all prerequisites are verified and the PC setup is reproducible (5 pts)

- [ ] TG-161 [PC] Write requirements.txt (PC dependencies only) and the Dockerfile
- [ ] TG-162 [PC] docker-compose.yml with env_file .env, and docker-compose.webcam.yml for /dev/video0
- [ ] TG-163 [PC] scripts/check_prereqs.py: Python, packages, .env names, folders, camera device, school server; exit code not zero if something is missing
- [ ] TG-164 [PC] Test: docker compose run --rm check passes; remove one package and see it detected
- [ ] TG-165 [PC] README section "Run with Docker" (PC only, the Pi does not use Docker)
- [ ] TG-166 [DOG] Run scripts/check_prereqs.py on the Pi without Docker (read-only, owner approval first)

## Sprint 2 - Train and test (2026-12-10 to 2026-12-16)


**TG-61** As a student, I train an image classifier on my laptop and export it to ONNX so that it runs on the PC and on the Pi (8 pts)

- [ ] TG-62 [PC] Write train.py (fine-tune pretrained network, fixed seed)
- [ ] TG-63 [PC] Export to ONNX and write classes.json
- [ ] TG-64 [PC] Check the ONNX file with onnxruntime only (no torch import)
- [ ] TG-65 [PC] Record training settings and library versions in the README

**TG-66** As a student, I evaluate the classifier on photos it has never seen so that I can report accuracy per category and the main confusions (3 pts)

- [ ] TG-67 [PC] Write evaluate.py (accuracy per category, confusion matrix)
- [ ] TG-68 [PC] Run on test_photos/ and save the report
- [ ] TG-69 [PC] Analyse the confusions and write the explanation in the README
- [ ] TG-70 [PC] Write the Week 2 review (pass/fail)

**TG-71** As a developer, I use classifier.py (photo in, category and confidence out) so that the classifier knows nothing about the dog (3 pts)

- [ ] TG-72 [PC] Define the interface in plan.md first (spec before code)
- [ ] TG-73 [PC] Implement classifier.py
- [ ] TG-74 [PC] Unit tests with test_photos/ samples
- [ ] TG-75 [DOG] Run the same tests on the Pi (CPU time per image noted)

**TG-76** As a student, I can choose the picture source with CAMERA=webcam or CAMERA=folder so that I can test without the dog (5 pts)

- [ ] TG-77 [PC] Write the camera interface in plan.md
- [ ] TG-78 [PC] Implement the folder source
- [ ] TG-79 [PC] Implement the webcam source (decision: WSL and Docker; CAMERA=folder is the fallback)
- [ ] TG-80 [PC] Unit tests with a fake source
- [ ] TG-189 [PC] Attach the USB webcam to WSL with usbipd-win and check /dev/video0 (UVC/V4L2 kernel support)
- [ ] TG-190 [PC] Test the webcam inside the Docker container with docker-compose.webcam.yml

**TG-81** As a student, I can see what the dog would do with GESTURE=sim so that I can test the behaviour without the dog (3 pts)

- [ ] TG-82 [PC] Define the gesture interface (category in, gesture out)
- [ ] TG-83 [PC] Implement the sim gesture and the bin-to-yaw table (config)
- [ ] TG-84 [PC] Unit tests for every category and for "not sure"

**TG-85** As a user, when the dog is not available, I see on screen the head turning toward the right bin so that I can follow the behaviour (5 pts)

- [ ] TG-86 [PC] Describe the on-screen indicator in spec.md (what a person sees)
- [ ] TG-87 [PC] Implement the indicator in the web page
- [ ] TG-88 [PC] Test every bin and the not-sure case

**TG-89** As a developer, app.py joins camera, classifier and gesture so that the whole chain runs in simulation on the PC (5 pts)

- [ ] TG-90 [PC] Write the glue sequence in plan.md (frame -> centre -> photo -> head home -> classify -> decide -> gesture)
- [ ] TG-91 [PC] Implement app.py with settings from .env
- [ ] TG-92 [PC] End-to-end test on test_photos/ in simulation

**TG-93** As a student, I compare my classifier with the school vision model so that I can include an experiment in my report (3 pts)

- [ ] TG-94 [PC] Write the experiment script (OpenAI-compatible client, base URL ${SCHOOL_BASE_URL})
- [ ] TG-95 [PC] Run on test_photos/ and compare accuracy
- [ ] TG-96 [PC] Write the findings in the README

## Sprint 3 - Put it on the dog (2026-12-17 to 2026-12-30)


**TG-97** As a student, I can take pictures with the dog camera (CAMERA=dog) so that the classifier sees what the dog sees (5 pts)

- [ ] TG-98 [PC] Write the dog camera source against a fake picamera2 (unit test)
- [ ] TG-99 [DOG] Check the camera is free, capture one test frame (no movement)
- [ ] TG-100 [DOG] Save a few frames and compare colours/angle with the laptop

**TG-101** As a student, I add photos taken with the dog camera and re-test so that the model works with the dog's colours and angle (3 pts)

- [ ] TG-102 [DOG] Take photos with the dog camera (owner approval, own slot)
- [ ] TG-103 [PC] Add them to data/ and test_photos/ and retrain
- [ ] TG-104 [PC] Re-run evaluate.py and compare laptop vs dog camera

**TG-105** As a student, the dog turns its head to the right bin, says its name and wags its tail (GESTURE=dog) (8 pts)

- [ ] TG-106 [PC] Write the dog gesture against a mocked Pidog (limits and speed asserted in tests)
- [ ] TG-107 [PC] Add safety guard: refuse speed > 60 and out-of-range angles
- [ ] TG-108 [DOG] Dry check: import and instantiate checks only, no movement
- [ ] TG-109 [DOG] First head turn, then voice and tail (owner present, dog on the floor)
- [ ] TG-110 [DOG] Calibrate yaw per bin at the real bin positions

**TG-111** As a student, I generate the dog's voice files with the school TTS so that no API key is needed on the Pi (3 pts)

- [ ] TG-112 [PC] Script to generate the audio files from labels.json
- [ ] TG-113 [PC] Check format and playback
- [ ] TG-114 [DOG] Play one file on the dog speaker

**TG-115** As a student, I deploy to ~/projects/lanfr144 on the Pi and run it in my own time slot (3 pts)

- [ ] TG-116 [PC] Write the deployment checklist (README)
- [ ] TG-117 [DOG] Copy the project to ~/projects/lanfr144
- [ ] TG-118 [DOG] First run with GESTURE=sim on the Pi (no movement)
- [ ] TG-119 [DOG] First run with GESTURE=dog (owner present)
- [ ] TG-120 [PC] Write the Week 3 review (pass/fail)

**TG-121** As a student, every part is validated on the PC and then on the dog so that nothing is only tested in one place (3 pts)

- [ ] TG-122 [PC] Create docs/validation.md with the matrix
- [ ] TG-123 [PC] Fill the PC column (all green before going to the dog)
- [ ] TG-124 [DOG] Fill the dog column during own time slots

**TG-125** As a user, the web page shows the video, the decision (category and confidence) and a log (5 pts)

- [ ] TG-126 [PC] Describe the page in spec.md (what the user sees)
- [ ] TG-127 [PC] Implement video, decision and log
- [ ] TG-128 [PC] Automated test of the API (decision and log endpoints)
- [ ] TG-129 [DOG] Open the page on the dog's network and check video and log

**TG-130** As a user, I can correct a wrong answer and the photo is saved under the right category in my training data (3 pts)

- [ ] TG-131 [PC] Describe the correction flow in spec.md
- [ ] TG-132 [PC] Implement the correction endpoint and storage
- [ ] TG-133 [PC] Tests: valid category, unknown category, unsafe name
- [ ] TG-134 [DOG] Check storage location and free space on the Pi

**TG-167** As a user, the dog centres the object in the camera image before taking the photo so that it looks at the right object and the photo is better (8 pts)

- [ ] TG-168 [PC] Describe the sequence and the centring behaviour in spec.md (what a person sees)
- [ ] TG-169 [PC] Choose and test the object locator on test_photos/ (offset from the image centre)
- [ ] TG-170 [PC] Implement centring in the gesture layer: limits, maximum steps, head back to start, simulated head on screen
- [ ] TG-171 [PC] Test: object off-centre, not found, out of reach; head back at start in every case
- [ ] TG-172 [DOG] Check the camera field of view and the pixel-to-angle mapping (read-only first, owner approval)
- [ ] TG-173 [DOG] First centring on the dog (owner present, dog on the floor), then photo, head home, bin turn

**TG-174** As a user, I can send the dog back to its start position (two finger snaps, Esc key or a web button) so that I can stop it when it looks at the wrong object (8 pts)

- [ ] TG-175 [PC] Describe the reset behaviour in spec.md (start position: lying down; the dog may sit up at the start of an exercise)
- [ ] TG-176 [PC] Implement reset_position() and the Esc key listener
- [ ] TG-177 [PC] Add the "Back to start position" button to the web page
- [ ] TG-178 [PC] Implement two-snap detection (audio level peaks) with a configurable threshold and test it with recordings
- [ ] TG-179 [PC] Tests: reset during centring, during speech and while idle; it cancels the current object
- [ ] TG-180 [DOG] Check read-only whether the dog has a microphone (arecord -l), owner approval first
- [ ] TG-181 [DOG] Reset test on the dog (owner present): Esc in the ssh session, web button, two snaps

**TG-182** As a user, I get a saved log with the photo of the object, the date, dog information and the bin chosen so that I can check what the dog did (5 pts)

- [ ] TG-183 [PC] Define the log entry format in spec.md
- [ ] TG-184 [PC] Implement the log writer (JSON Lines and photo files)
- [ ] TG-185 [PC] Show the log with photos in the web page
- [ ] TG-186 [PC] Test: one entry per object, a correction updates the entry, no entry when no object is found
- [ ] TG-187 [DOG] Check read-only where battery, ultrasonic distance and head angles can be read (owner approval first)
- [ ] TG-188 [DOG] Validate on the dog: entries filled with real dog information

## Sprint 4 - Polish and show (2026-12-31 to 2027-01-10)


**TG-135** As a user, when the classifier is not sure enough, the dog tilts its head and says so (2 pts)

- [ ] TG-136 [PC] Update spec.md first: threshold rule and boundary case
- [ ] TG-137 [PC] Implement the decision rule and tests (below, equal, above)
- [ ] TG-138 [PC] Choose a default threshold from the accuracy report and justify it in the README
- [ ] TG-139 [DOG] Test the not-sure reaction with an unclear object (owner present)

**TG-140** As a student, the code respects the safety rules so that the dog and the school server are protected (3 pts)

- [ ] TG-141 [PC] Automated checks: speed and angle limits asserted in tests
- [ ] TG-142 [PC] Secret scan before each commit (no key in repo)
- [ ] TG-143 [PC] Clean-stop test (SIGINT) with mocked Pidog
- [ ] TG-144 [DOG] Check clean stop on the real dog (owner present)

**TG-145** As a student, the README lets someone else run the project and lists honestly what does not work (3 pts)

- [ ] TG-146 [PC] Write README (install, run, settings, safety)
- [ ] TG-147 [PC] Add the test report and the honest limits
- [ ] TG-148 [PC] A classmate follows the README on a clean setup

**TG-149** As a student, I rehearse a 5-minute live demo on items the dog has never seen (3 pts)

- [ ] TG-150 [PC] Write the demo script and the item list (unseen items)
- [ ] TG-151 [PC] Rehearse in simulation
- [ ] TG-152 [DOG] Rehearse on the dog (own slot, owner present)
- [ ] TG-153 [PC] Prepare the accuracy comparison with the other student
- [ ] TG-154 [PC] Write the Week 4 review (pass/fail)

**TG-155** As a student, I show that the spec changed before the code every time so that the SDD process is traceable (2 pts)

- [ ] TG-156 [PC] Audit Git history: spec before code for each change
- [ ] TG-157 [PC] Final Taiga export committed to docs/taiga/
- [ ] TG-158 [PC] Check consistency of the four specs and the code
