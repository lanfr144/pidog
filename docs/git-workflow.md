# Git workflow (TG-23, TG-27)

Remote: `https://github.com/lanfr144/pidog.git`. The Pi folder is `~/projects/lanfr144` (a clone; `.env` is never copied there).

## Branches
- `main`: always works on the PC. Small, finished steps are committed directly to it (one student).
- `tg-<ref>-<words>`: a branch for a risky change (for example `tg-120-onnx-model`); merged into `main` when its PC test passes.
- The dog runs `main` or a tag, never an unmerged branch.

## Commits
Format: `TG-<ref> short text` where `<ref>` is the Taiga number of the story or task. Example: `TG-191 Add .gitattributes (LF, no CR)`.
Taiga is updated by hand (no hook): close the task when the commit is made.

## Versions (tags)
`1.0.0` environment, `1.1.0` spec approved, `1.2.0` model, `1.3.0` runs on the dog, `2.0.0` demo.
`git tag -a 1.0.0 -m "TG-27 environment ready" && git push origin 1.0.0`

## Line endings (TG-191)
All text files: LF, no CR (`.gitattributes`). Develop in WSL (`~/pidog`, not `/mnt/c`). After adding `.gitattributes` to an existing clone: `git add --renormalize .`. A script with `\r: command not found` is fixed with `sed -i 's/\r$//' file`.

## Taiga export (TG-25, TG-26)
```bash
set -a; . ./.env; set +a
python3 scripts/export_taiga.py
git add docs/taiga specs/tasks.md && git commit -m "TG-26 Taiga export"
```
Needs `TAIGA_TOKEN` in `.env` (copy it from the browser), or the script asks for it at the terminal with hidden input. No Taiga password is stored anywhere. Read-only for Taiga.

## First push (TG-23)
```bash
git init -b main && git remote add origin https://github.com/lanfr144/pidog.git
git add . && git status          # check: no .env, no PIDOG_STATUS, no photos
git commit -m "TG-22 First import" && git push -u origin main
```
