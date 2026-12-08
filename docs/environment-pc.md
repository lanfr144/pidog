# PC environment (TG-10, TG-11, TG-12, TG-13, TG-14)

## What is used

| Item | Value |
|---|---|
| Machine | WSL2, Ubuntu 24.04, distribution `AI-P02` |
| Python | 3.13, like the Pi: `curl -LsSf https://astral.sh/uv/install.sh | sh; uv venv --python 3.13 .venv313; uv pip install --python .venv313/bin/python -r requirements-dev.txt`, then `.venv313/bin/python`. The system Python `/usr/bin/python3` 3.12.3 also runs everything (and has `cv2` from apt). **Conda / miniforge is not used** (the SunFounder installers and `lgpio` expect the system Python) |
| SunFounder libraries | `robot-hat` 2.5.8, `vilib` 0.4.0, `pidog` 1.4.0 (sources of `pidog` in `~/sunfounder-pidog`) |
| Project folder | `~/pidog` in the Linux file system, NOT `/mnt/c` (see "Traps") |
| Docker | PC only, `python:3.13-slim`, see README |
| Files | LF, no CR (`.gitattributes`) |

The PC never moves the dog. It builds, trains and simulates; `robot_hat` and `picamera2` only work on the Pi.

## Install order (recommended; compare with your shell history)

1. System packages with apt (Python headers, build tools, `python3-lgpio`, `python3-smbus`, `v4l-utils`, `mpg123`): the exact list that worked is the output of `bash scripts/check_pidog.sh` (save it: `bash scripts/check_pidog.sh | tee docs/check_pidog_report.txt`, TG-13).
2. SunFounder: clone `robot-hat`, `vilib`, `pidog`; run each `install.py` with `/usr/bin/python3` after the patch below.
3. Project: the system Python already has OpenCV 4.6, numpy, onnxruntime, flask and lgpio (checked with `wsl_doctor.sh`); `pip install -r requirements-pc.txt` only if something is missing (in a venv, `Ubuntu 24.04` refuses system-wide pip). Training later with `requirements-train.txt` (PC only).
4. `cp .env.example .env`, fill in, `set -a; . ./.env; set +a`.

## The `install.py` patch (TG-11)

Problem: the installers of `robot-hat` and `vilib` read `/etc/debian_version` and convert its first field to a number.
On Debian testing and on Ubuntu (so also WSL) the file holds a codename such as `trixie/sid`, so the conversion fails and the
installation stops.

Fix, in `check_raspbain_version()` of both `install.py` files: try the number first; if it is not a number, look the
first word up in a table (`buster` 10, `bullseye` 11, `bookworm` 12, `trixie` 13, `forky`/`sid` 14); if unknown,
assume Debian 12 behaviour. The patched files are the ones used on the PC; they are not part of this repository
(they belong to the SunFounder projects). If SunFounder updates its installer, check that its version test still copes
with `trixie/sid` before running it.

## Traps met

- `lgpio` creates a named pipe `.lgd-nfy*` in the current folder; this fails on `/mnt/c`. Work under `/home`. The file is in `.gitignore`.
- `import robot_hat` reads `/proc/device-tree`, which exists only on the Pi: on the PC it fails, so the application imports it only inside `actuators/dog.py`.
- `picamera2` is Pi only. On the PC the camera is the webcam (via `usbipd` in WSL) or a folder of photos.
- The library `speak()` needs `sudo`; the project plays MP3 files with `mpg123 -q`.
- Scripts copied from Windows may lose the execute bit and gain CR: `chmod +x scripts/*` and `sed -i 's/\r$//' file`.

## Files made for this chapter

| Task | File |
|---|---|
| TG-10 | this file |
| TG-11 | the "patch" section above |
| TG-12 | `requirements.txt` (what the Pi lacks), `requirements-pc.txt` (PC and Docker), `requirements-dog.txt` (Pi), `requirements-train.txt` (PC training) |
| TG-13 | `scripts/check_pidog.sh` (read-only) and `docs/check_pidog_report.txt` (the owner saves the last report) |
| TG-14 | `.env.example` (names and harmless defaults, no secret) |
