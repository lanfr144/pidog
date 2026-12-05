#!/usr/bin/env bash
# wsl_doctor.sh - READ-ONLY diagnosis of ~/pidog in WSL (changes nothing, sends nothing to the dog).
# Usage:  cd ~/pidog && bash wsl_doctor.sh 2>&1 | tee wsl_doctor_report.txt     then paste the report in the chat.
# Optional: bash wsl_doctor.sh --fix   creates .venv with /usr/bin/python3 and installs requirements.txt (asks first).
set -u
cd "$(dirname "${BASH_SOURCE[0]}")" 2>/dev/null || true
echo "=== 1. Where am I ==="; pwd
case "$(pwd)" in /mnt/*) echo "!! on the Windows disk: lgpio fails here, work under /home" ;; esac
echo; echo "=== 2. Which Python runs when I type python3 ==="
type -a python3 | sed 's/^/  /'
echo "  CONDA_PREFIX=${CONDA_PREFIX:-<none>}   VIRTUAL_ENV=${VIRTUAL_ENV:-<none>}"
[ -n "${CONDA_PREFIX:-}" ] && echo "  !! conda is active (the project does not use conda): conda deactivate ; conda config --set auto_activate_base false"

echo; echo "=== 3. Packages per interpreter (import test) ==="
PYS=(/usr/bin/python3); [ -x "$HOME/miniforge3/bin/python3" ] && PYS+=("$HOME/miniforge3/bin/python3"); [ -x .venv/bin/python ] && PYS+=("$PWD/.venv/bin/python")
for py in "${PYS[@]}"; do
  echo "-- $py ($("$py" -c 'import sys;print(sys.version.split()[0])'))"
  "$py" - <<'PY'
import importlib
for m in ["cv2","numpy","flask","onnxruntime","PIL","requests","lgpio","robot_hat","pidog"]:
    try:
        mod = importlib.import_module(m); print(f"   OK    {m} {getattr(mod,'__version__','')}")
    except Exception as e:
        print(f"   MISSING {m}: {type(e).__name__}")
PY
done

echo; echo "=== 4. Git: did unzipping change files that already existed? ==="
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "branch: $(git branch --show-current)   last commit: $(git log -1 --format='%h %s' 2>/dev/null)"
  echo "-- modified tracked files (these were overwritten or edited):"; git status --short | grep -E '^( M|M |MM)' || echo "   none"
  echo "-- new untracked files:"; git status --short | grep '^??' | head -40 || true
  echo "-- to undo one overwritten file:  git checkout -- <file>      (look first: git diff <file>)"
else
  echo "   not a Git repository here: cannot tell which files were overwritten"
fi

echo; echo "=== 5. Existing project parts (names only) ==="
ls -d src/* tests/* scripts/* 2>/dev/null | head -60

echo; echo "=== 6. Tests, with src on the path ==="
for py in "${PYS[@]}"; do
  echo "-- $py"; PYTHONPATH=src "$py" -m unittest discover -s tests 2>&1 | grep -E "^(Ran|OK|FAILED|ERROR:|FAIL:)" | sed 's/^/   /'
done

if [ "${1:-}" = "--fix" ]; then
  echo; echo "=== FIX: .venv with the system Python (no conda) ==="
  read -r -p "Create .venv and run pip install -r requirements.txt ? (yes/no) " a
  if [ "$a" = "yes" ]; then
    /usr/bin/python3 -m venv --system-site-packages .venv && . .venv/bin/activate && pip install -r requirements.txt \
      && PYTHONPATH=src python -m unittest discover -s tests 2>&1 | tail -4
  else echo "nothing done"; fi
fi
