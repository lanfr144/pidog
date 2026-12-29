# Setup manual (PC, dog, tools)

How to set the project up from nothing, in the order that works. Short rules first, because they apply to every step:
**the legs of the dog never move** (one leg servo was burnt; head, tail, voice and camera only), no secret in Git or in a chat (keys, tokens, passwords and
addresses stay in `.env`, which is never committed), and photos never go to Git. Details of each topic are in the files named in the text.

## 1. What you need

| Item | Value |
|---|---|
| PC | Windows with WSL2, Ubuntu 24.04. Work in the Linux file system (`~/pidog`), **not** in `/mnt/c` |
| Python | 3.13 in a venv (`.venv313`), the same minor version as the Pi |
| Dog | PiDog (Raspberry Pi 5, no GPU, no Docker), at the school; reached by ssh with a key |
| Accounts | GitHub (the repository), Taiga (tasks, exported to Git), the school servers (LLM, text to speech) |
| Bins | three printed bins, blue (paper and cardboard), white (glass), yellow (plastic and metal) |

## 2. PC

```bash
git clone https://github.com/lanfr144/pidog.git ~/pidog && cd ~/pidog
curl -LsSf https://astral.sh/uv/install.sh | sh                       # once, if uv is missing
uv venv --python 3.13 .venv313
uv pip install --python .venv313/bin/python -r requirements-dev.txt
cp .env.example .env                                                   # then edit .env: addresses, keys, bins (see 6)
set -a; . ./.env; set +a                                               # every script reads its settings from the environment
bash scripts/check_pidog.sh | tee docs/check_pidog_report.txt          # read-only check of the PC
python3 scripts/check_prereqs.py                                       # exit code 1 = something required is missing
PYTHONPATH=src python3 -m unittest discover -s tests -t .              # all the tests (they do not need the dog)
```

Traps (`docs/environment-pc.md`): `lgpio` fails on `/mnt/c`; scripts copied from Windows may need `sed -i 's/\r$//' file` and `chmod +x`;
`robot_hat` and `picamera2` only work on the Pi, so the PC uses a webcam or a folder of photos. Webcam in WSL: `usbipd` (see README).
Docker is optional (`docker compose run --rm check`).

## 3. Photos and data

1. **Public photos** (RealWaste, TrashNet), training only: `python3 scripts/fetch_datasets.py` (into `$DATA_DIR/external/`; licences in `docs/datasets.md`).
2. **Own photos** with a phone: `docs/photo-protocol.md`. Folders `phone_photos/<class>/<object>/`, then
   `python3 scripts/import_phone_photos.py phone_photos` (dry run), `--go`, `/usr/bin/python3 scripts/check_no_people.py data/raw`, `python3 scripts/split_dataset.py`.
3. **Test photos with the dog camera** (the real test): `./scripts/dog_photos.sh <class> <object> 4` on day one (`docs/day-one.md`, step E).
4. **CRAB photos** are under a Data Use Agreement: never in Git, never on a public service, never shown; the model trained with them stays on the PC
   (`models/all/` is ignored by Git). The demo model does not use them. Read `docs/datasets.md` before touching them.

Photos, logs and `.env` are ignored by Git. Check before every commit: `python3 scripts/check_secrets.py` and `python3 scripts/check_env_sync.py`.

## 4. Train and evaluate (PC only)

```bash
uv pip install --python .venv313/bin/python torch torchvision --index-url https://download.pytorch.org/whl/cpu   # once, about 200 MB
uv pip install --python .venv313/bin/python onnx scikit-learn matplotlib
.venv313/bin/python scripts/train.py --dry-run               # counts per class, trains nothing
.venv313/bin/python scripts/train.py                         # 10 to 25 minutes on the CPU -> models/recycling.onnx, models/classes.json
python3 scripts/check_onnx.py                                # onnxruntime only
python3 scripts/evaluate.py --folder test_photos             # the test: photos the model never saw
python3 scripts/calibrate.py --model-dir models --public-csv models/validation.csv --own test_photos   # probabilities and limits (report only)
```

The limits per class go to `.env` (`CONF_THRESHOLDS`) after you have looked at the report; `calibrate.py` never writes them.

## 5. The dog

The dog is shared with another student: `scripts/pidog_status.sh get` says whether it is free, and you tell each other. Nothing moves without the owner's
explicit "go" and without the owner standing next to the dog (ssh or VPN alone is not enough). Speed at most 60, head yaw -35..35, pitch -20..20, **never** `Pidog()` (it sends angles to the legs).

1. **ssh key**: the private key is in `~/.ssh` and its passphrase is typed by the owner, once per terminal: `eval "$(ssh-agent -s)" && ssh-add ~/.ssh/pidog_ed25519`.
2. **`.env` on the PC** holds the names `PIDOG_HOST`, `PIDOG_SSH_USER`, `PIDOG_REMOTE_DIR`, `PIDOG_SSH_KEY` (values stay in `.env`, never in a chat or in Git).
   `.env` is **never copied to the dog**: the application gets a small `dog.conf` made from allowed names (`scripts/make_dog_env.py`).
3. **Flag**: `echo available > PIDOG_STATUS` only when the dog is yours for the session.
4. **Read-only checks**: `./todo_wsl.sh check`, `./todo_wsl.sh copy`, `./todo_wsl.sh readonly` (and `docs/environment-dog.md` for what was found).
5. **Voice files** (school text to speech, WAV): `python3 scripts/make_voice.py` on the PC, copied with `./todo_wsl.sh copy`; test with `python3 dog_say.py --go --volume 100` on the dog.
6. **Application**: `./todo_wsl.sh app-copy`, `./todo_wsl.sh app-once` (dog camera, nothing moves), `./todo_wsl.sh app-run` (head and tail, after you type `go`).
   The order of the first day is `docs/day-one.md`.
7. **Stop**: `Ctrl+C` (head and tail go back to the centre) and `Esc` in the page. After a buzzing servo, stop everything.
8. `sudo` on the Pi asks for the owner's own password in the terminal: type it yourself, never write it in a command or a file.

## 6. Settings that matter in `.env` (names only; harmless defaults in `.env.example`)

`BINS` (colour and classes of each bin), `BIN_YAWS` (head angle of each bin, **measured where the bins really stand**), `CONF_THRESHOLD` and `CONF_THRESHOLDS`
(limit, global and per class), `TILT_ROLL` ("not sure" tilt), `CENTRE_PX_PER_DEG`, `CAMERA` (`folder`, `webcam`, `dog`), `GESTURE` (`sim`, `dog`), `PORT` (8101),
`DEMO` (1 on demo day: school servers only), `PIDOG_STATUS`, `LLM_STATUS`, `DATA_DIR`. A wrong value stops the start with a message that names it.

## 7. Git, Taiga, GitHub

- Commits: `TG-<ref> fixNN: short text` (ref = Taiga task); spec changes in a commit **before** the code commit. Tests pass before every commit.
- Taiga export: `set -a; . ./.env; set +a; python3 scripts/export_taiga.py --insecure` (the school certificate expired on 2026-12-26). The token is typed at the hidden prompt,
  never pasted in a chat or a file: in Taiga, log in, F12, Application, Local Storage, key `token`.
- Taiga changes from a plan file: `python3 scripts/taiga_update.py docs/taiga_updates/<plan>.json --insecure` (a dry run), then `--go`. Close a task only when it is really done.
- Before a push: `python3 scripts/check_secrets.py`, no photo, no `.env`, no CRAB data, no weights trained with them.

## 8. Ready? (check before using the dog)

- [ ] tests pass, `check_prereqs.py` has no missing item, `check_secrets.py` finds nothing
- [ ] `models/recycling.onnx` exists (the demo model, trained without CRAB photos), `BIN_YAWS` and limits written down
- [ ] the owner is next to the dog, the dog is on the floor, Buddy is stopped, the flag says `available`
- [ ] the owner has said "go" for the step he is about to run
- [ ] at the end: `Ctrl+C`, the dog is lying down (look at it), one line in the README of what was tested
