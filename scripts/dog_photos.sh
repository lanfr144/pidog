#!/usr/bin/env bash
# Take photos of ONE object with the camera of the dog (640 x 480) and file them for training:
#     data/raw/<label>/<label>_<object>_<nnn>.jpg        (the name the photo protocol and split_dataset.py expect)
#
#   ./scripts/dog_photos.sh <label> <object> [count] [--dry-run]
#   ./scripts/dog_photos.sh glass bottle-green 4          # 4 photos of one green bottle, turning it between photos
#   ./scripts/dog_photos.sh pmc can-cola 4 --dry-run      # only shows the file names, touches nothing
#
# label  = an id of labels.json (paper_cardboard, glass, pmc, ...).  object = a short name, a-z 0-9 and "-": one real OBJECT
# (the split keeps all photos of one object on the same side). Objects only, never people. Nothing moves: only the camera is used.
# Needs: the dog reachable (scripts/pidog_status.sh set available), the ssh key loaded (ssh-add), todo_pidog.sh on the dog
# (./todo_wsl.sh copy). Everything printed goes through scripts/infra_guard.py --filter (addresses and keys of .env are hidden).
set -uo pipefail
set +x +v
cd "$(dirname "$0")/.." || exit 1
PY=/usr/bin/python3; [ -x "$PY" ] || PY=python3

label="${1:-}"; object="${2:-}"; count="${3:-4}"; dry=0
for a in "$@"; do [ "$a" = "--dry-run" ] && dry=1; done
[ "$count" = "--dry-run" ] && count=4

run() {
  if [ -z "$label" ] || [ -z "$object" ]; then sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; return 2; fi
  if ! "$PY" -c 'import json,sys; ids=[l["id"] for l in json.load(open("labels.json"))["labels"]]; sys.exit(0 if sys.argv[1] in ids else 1)' "$label"; then
    echo "unknown label '$label'. Labels: $("$PY" -c 'import json; print(" ".join(l["id"] for l in json.load(open("labels.json"))["labels"]))')"; return 2
  fi
  if ! [[ "$object" =~ ^[a-z0-9][a-z0-9-]{0,40}$ ]]; then echo "object name '$object': use a-z, 0-9 and '-' only (example: bottle-green)"; return 2; fi
  if ! [[ "$count" =~ ^[0-9]+$ ]] || [ "$count" -lt 1 ] || [ "$count" -gt 20 ]; then echo "count must be 1 to 20"; return 2; fi
  dest="data/raw/$label"
  done_n=$(ls "$dest/${label}_${object}_"*.jpg 2>/dev/null | wc -l)
  echo "label $label, object $object: $count photo(s), numbering from $((done_n + 1)), into $dest/"
  if [ "$dry" = 1 ]; then
    for i in $(seq 1 "$count"); do printf '  would write %s/%s_%s_%03d.jpg\n' "$dest" "$label" "$object" $((done_n + i)); done
    return 0
  fi
  set -a; . ./.env; set +a
  : "${PIDOG_HOST:?missing in .env}" "${PIDOG_SSH_USER:?missing in .env}" "${PIDOG_REMOTE_DIR:?missing in .env}" "${PIDOG_SSH_KEY:?missing in .env}"
  [ "$(cat PIDOG_STATUS 2>/dev/null || echo unavailable)" = "available" ] || { echo "PIDOG_STATUS is not 'available': stop. (scripts/pidog_status.sh set available)"; return 2; }
  R="${PIDOG_REMOTE_DIR#"$HOME"/}"; R="${R#\~/}"; TARGET="$PIDOG_SSH_USER@$PIDOG_HOST"
  SSH=(ssh -n -i "$PIDOG_SSH_KEY" -o BatchMode=yes -o ConnectTimeout=8 "$TARGET")
  if ! "${SSH[@]}" "test -f '$R/todo_pidog.sh'"; then
    echo "cannot reach the dog, or todo_pidog.sh is not on it. Try: ./scripts/ssh_debug.sh  then  ./todo_wsl.sh copy"; return 1
  fi
  mkdir -p "$dest"
  for i in $(seq 1 "$count"); do
    n=$((done_n + i)); target_file=$(printf '%s/%s_%s_%03d.jpg' "$dest" "$label" "$object" "$n")
    echo "Photo $i of $count: put the object alone on a plain background, 30-40 cm from the dog, nobody in the picture. Enter = take it, q = stop."
    read -r answer </dev/tty
    [ "$answer" = "q" ] && break
    photo=$("${SSH[@]}" "cd '$R' && bash todo_pidog.sh camera-photo" 2>&1 | sed -n 's/^PHOTO=//p' | tail -1)
    if [ -z "$photo" ]; then echo "no photo taken (is the camera busy? is another program using it?)"; return 1; fi
    if scp -q -i "$PIDOG_SSH_KEY" -o BatchMode=yes "$TARGET:$R/$photo" "$target_file"; then
      echo "  saved $target_file ($(stat -c %s "$target_file") bytes)"
    else
      echo "  copy failed"; return 1
    fi
  done
  echo
  echo "Next: look at the photos (sharp? colours? object alone?), then /usr/bin/python3 scripts/check_no_people.py $dest ;  split with python3 scripts/split_dataset.py"
}

run 2>&1 | "$PY" scripts/infra_guard.py --filter
exit "${PIPESTATUS[0]}"
