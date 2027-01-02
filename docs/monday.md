# Monday tests (read-only)

Nothing is installed and nothing moves. The commands are in scripts; the output goes to `logs/monday_<date>.log`
(the log holds no key). Run them from `~/pidog`, after `cp .env.example .env` and filling `.env`.

```bash
./scripts/monday.sh list     # the list below, with the command of each test
./scripts/monday.sh pc       # tests that need no dog
./scripts/monday.sh dog      # tests on the PiDog (shows a warning, waits for Enter; needs PIDOG_STATUS=available)
./scripts/monday.sh day1     # day one, read-only part: PC + dog checks, model speed, school server seen from the dog, one round with the dog camera (gesture simulated). Nothing moves
./scripts/monday.sh llm      # on the school network or VPN: checks the school AI server, then the school-fast and school-general series (public photos and, if present, test_photos/)
./scripts/monday.sh algos    # no VPN needed; uses .venv313 when it has torch, torchvision, scikit-learn, cv2 (else /usr/bin/python3 and cnn-svm is skipped); compares the model with classic features + SVM (and frozen CNN + SVM if torch is installed); writes docs/reports/algo_comparison.md
```

`school-general` and `school-fast` are not files: they are model names on the school AI server (`AI_MODEL_GENERAL` and `AI_MODEL_FAST` in `.env`). `monday.sh llm` reaches them only with the school VPN connected: without it step L1 says `FAIL no answer (timeout)` and the series is skipped (2026-12-31: that is what happened, the VPN was off). Connect the VPN, run `./scripts/monday.sh llm` again.

Day one in two commands (owner next to the dog, spec AC-24): `./scripts/monday.sh day1`, then `./todo_wsl.sh move-session`. The second one asks for ONE typed `go`
and one sudo password, then runs the voice, the head sweep, the yaw of each bin, the tilt of "not sure" and one gesture per bin (head and tail only, the legs never move),
and prints `BIN_YAWS=...` and `TILT_ROLL=...` to put in `.env`. At the end: Ctrl+C, look that the dog is lying down, write in the README what was tested.

## 1. PC (no dog)

| Test | What it decides | Command |
|---|---|---|
| P1 `.env` names = `.env.example` names | nothing forgotten | `scripts/check_env_sync.py` |
| P2 no secret or school address in Git | the public repository stays clean | `scripts/check_secrets.py` |
| P3 unit tests | the code still works | `PYTHONPATH=src python3 -m unittest discover -s tests -t .` |
| P4 prerequisites | Python packages, webcam, folders | `scripts/check_prereqs.py` |
| P5 LLM: school and external, text and vision | `LLM_STATUS` and the route (`LLM_PROVIDER`) | `scripts/check_llm.py` |
| P6 TTS: WAV, MP3 | `VOICE_AUDIO_FORMAT` (WAV preferred) | `scripts/check_tts.py` |
| P7 datasets | what is downloaded | `scripts/fetch_datasets.py --dry-run` |

P5 and P6 only work inside the school network for the school server. From home, `LLM_STATUS` stays `unavailable`
and the external LLM (Claude by default, or Mistral) is used if `EXTERNAL_LLM_API_KEY` is set.
Listen to the files written by P6 (`$DATA_DIR/voice_test/`): voice, pronunciation of the bin names.

## 2. PiDog (read-only)

Set `scripts/pidog_status.sh set available` only when you are the one using the dog (tell the other student).

| Test | What it decides | Command |
|---|---|---|
| D0 the ssh connection fails | why: network, key file, key accepted (read-only, nothing real printed) | `./scripts/ssh_debug.sh` |
| D1 ssh key, remote folder, web page | the dog is reachable | `./todo_wsl.sh check` |
| D1b copy `todo_pidog.sh` to the dog | the next steps run there (never `.env`) | `./todo_wsl.sh copy` |
| D2 who holds camera, motors, audio (Buddy?) | no conflict with the teacher's program | `./todo_wsl.sh remote procs` |
| D3 OS, Python, temperature, disk | environment page | `./todo_wsl.sh remote info` |
| D4 `command -v aplay mpg123` and versions of pidog, robot_hat, vilib, picamera2, onnxruntime, cv2 | WAV or MP3 on the dog; what is missing | `./todo_wsl.sh remote versions` |
| D5 microphone, two finger snaps | microphone and sound direction | `./todo_wsl.sh audio --record` |
| D6 library API (sound direction, battery, ultrasonic) | how the sensors are read | `./todo_wsl.sh remote api` |
| D7 camera detected, one photo, its size | 640x480 or 640x640 for the sorting company | `./todo_wsl.sh camera` |
| D8 does the dog reach the internet? | can anything be installed or an external LLM be called from the dog (information only) | included in D4 |

Not part of this list, because each needs its own go: playing a sound (`aplay`/`mpg123`), any movement (`./todo_wsl.sh hello-go`).

## 3. What to bring back

Everything printed by `monday.sh` and `ssh_debug.sh` goes through `scripts/infra_guard.py --filter`: addresses, accounts and keys of `.env` appear as `${NAME}`, so the output and the log can be pasted.

Paste `logs/monday_<date>.log` and `logs/dog_session_<date>.log`, and answer: WAV or MP3? microphone present?
school LLM reachable from the classroom? photo size?

## ssh key with a passphrase

The scripts use `BatchMode`: they never ask for a passphrase. If the key has one (`ssh-keygen -y -f "$PIDOG_SSH_KEY"` asks for it), load it once in each terminal before any dog test:

```bash
eval "$(ssh-agent -s)"
ssh-add "$PIDOG_SSH_KEY"
./scripts/ssh_debug.sh      # must end with: OK
```
