#!/usr/bin/env bash
# Daily Taiga backup (run by the Windows Task Scheduler through wsl.exe, see docs/taiga-backup.md).
# Writes the JSON into $DATA_DIR/taiga_backup/taiga_<d>/ where d = day of the week 0..6 (0 = Sunday): 7 versions are kept.
# Outside Git: it never touches specs/tasks.md or docs/taiga. Needs TAIGA_URL, TAIGA_PROJECT and TAIGA_TOKEN in .env.
# Everything printed goes through scripts/infra_guard.py --filter (addresses and tokens of .env are hidden).
cd "$(dirname "$0")/.." || exit 1
[ -f .env ] || { echo "no .env here: stop"; exit 2; }
set -a; . ./.env; set +a
BACKUP="${DATA_DIR:-$HOME/pidog_data}"
BACKUP="${BACKUP/#\~/$HOME}/taiga_backup"
mkdir -p "$BACKUP" || exit 1
PY=/usr/bin/python3; [ -x "$PY" ] || PY=python3
if [ -z "${TAIGA_TOKEN:-}" ]; then
  echo "$(date '+%F %H:%M') TAIGA_TOKEN is empty in .env: no backup" | tee -a "$BACKUP/taiga_daily.log"; exit 3
fi
"$PY" scripts/export_taiga.py --backup-dir "$BACKUP" < /dev/null 2>&1 | "$PY" scripts/infra_guard.py --filter | tee -a "$BACKUP/taiga_daily.log"
exit "${PIPESTATUS[0]}"
