#!/usr/bin/env python3
"""Check the prerequisites of the PiDog Recycling Helper (read-only, no dog movement).

Runs in Docker on the PC (docker compose run --rm check) and directly on the Pi
(/usr/bin/python3 scripts/check_prereqs.py; the Pi has no Docker).
Exit code: 0 = all required items present, 1 = something required is missing.
Settings come from the environment (.env sourced or env_file). Secret values are never printed.
"""
import importlib
import os
import platform
import socket
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
results = []  # (level, name, detail)  level: OK, WARN, FAIL


def add(level, name, detail=""):
    results.append((level, name, detail))


def on_pi():
    try:
        return "raspberry pi" in Path("/proc/device-tree/model").read_text(errors="ignore").lower()
    except OSError:
        return False


IS_PI = on_pi()

# 1. Python version
v = sys.version_info
add("OK" if (v.major, v.minor) >= (3, 10) else "FAIL", "python >= 3.10", platform.python_version())

# 2. Packages. PC packages are required everywhere; Pi packages only on the Pi.
PC_PACKAGES = {"flask": "flask", "numpy": "numpy", "cv2": "opencv-python-headless",
               "onnxruntime": "onnxruntime", "PIL": "pillow", "requests": "requests"}
PI_PACKAGES = {"robot_hat": "robot-hat", "pidog": "pidog", "smbus": "python3-smbus (apt)",
               "lgpio": "python3-lgpio (apt)"}


def check_pkg(mod, label, required):
    # robot_hat reads /proc/device-tree at import: only meaningful on the Pi.
    try:
        importlib.import_module(mod)
        add("OK", f"package {mod}", label)
    except Exception as e:  # noqa: BLE001 - report any import problem
        add("FAIL" if required else "WARN", f"package {mod}", f"{label}: {type(e).__name__}: {e}"[:140])


for m, label in PC_PACKAGES.items():
    check_pkg(m, label, True)
for m, label in PI_PACKAGES.items():
    if IS_PI:
        check_pkg(m, label, True)
    else:
        add("OK", f"package {m} (Pi only)", "not required on the PC, checked on the dog")

# 3. Settings: names only, never values
NEEDED = ["CAMERA", "GESTURE", "PORT", "CONF_THRESHOLD"]
OPTIONAL = ["SCHOOL_API_KEY", "SCHOOL_BASE_URL", "PIDOG_HOST", "PIDOG_SSH_USER", "PIDOG_SSH_KEY", "PIDOG_REMOTE_DIR", "PIDOG_BASE_URL"]
for n in NEEDED:
    add("OK" if os.environ.get(n) else "FAIL", f"setting {n}", "set" if os.environ.get(n) else "missing in .env")
for n in OPTIONAL:
    add("OK" if os.environ.get(n) else "WARN", f"setting {n}", "set" if os.environ.get(n) else "not set")

# 4. Folders
for d in ["test_photos", "logs", "data"]:
    p = ROOT / d
    if p.is_dir():
        add("OK", f"folder {d}/", "")
    else:
        try:
            p.mkdir(parents=True, exist_ok=True)
            add("OK", f"folder {d}/", "created")
        except OSError as e:
            add("FAIL", f"folder {d}/", str(e))

# 5. Flag file (local, in .gitignore); missing means unavailable
flag = ROOT / "PIDOG_STATUS"
state = flag.read_text().strip() if flag.is_file() else "unavailable (file missing)"
add("OK", "PIDOG_STATUS", state)
llm_flag = ROOT / "LLM_STATUS"
add("OK", "LLM_STATUS", llm_flag.read_text().strip() if llm_flag.is_file() else "unavailable (file missing)")

# 5a. Demo day: only the school LLM server (teacher's rule of 2026-12-10). Checked here from the environment alone,
# so it also works on the dog where only this script is copied. DEMO=1 means demo day, DEMO=0 (default) means tests.
demo = (os.environ.get("DEMO") or "0").strip()
if demo not in ("0", "1"):
    add("FAIL", "DEMO", f"{demo!r}: expected 0 or 1")
elif demo == "0":
    add("OK", "DEMO=0", "tests: the external LLM is allowed as a fallback; set DEMO=1 for the demo")
else:
    problems = []
    if (os.environ.get("LLM_PROVIDER") or "auto").lower() != "school":
        problems.append("LLM_PROVIDER must be school")
    if os.environ.get("EXTERNAL_LLM_API_KEY"):
        problems.append("EXTERNAL_LLM_API_KEY must be empty")
    add("FAIL" if problems else "OK", "DEMO=1 school LLM only", "; ".join(problems) or "LLM_PROVIDER=school, no external key")

# 5b. Settings, labels and voice format (the same checks as the application at start)
sys.path.insert(0, str(ROOT / "src"))
try:
    from pidog_recycling import config
    st = config.load_settings(dict(os.environ), ROOT, pi=IS_PI)
    add("OK", "bins", ", ".join(f"{b.colour}({'+'.join(b.classes)}, yaw {b.yaw:g})" for b in st.bins))
    add("OK", "classes", ", ".join(x.id for x in st.labels))
    add("OK", "voice format", st.voice_format)
    add("OK", "LLM route", f"{st.llm_route(dict(os.environ))} (LLM_PROVIDER={st.llm_provider})")
except ModuleNotFoundError as e:  # only scripts/check_prereqs.py was copied (dog): the settings are checked on the PC
    add("WARN", "settings", f"src/pidog_recycling not here ({e.name}); checked on the PC")
except Exception as e:  # ConfigError: the message says what to fix
    add("FAIL", "settings", f"{type(e).__name__}: {e}"[:160])

# 6. Camera device when CAMERA=webcam
cam = os.environ.get("CAMERA", "")
if cam == "webcam":
    dev = Path("/dev/video0")
    if dev.exists():
        add("OK", "camera device /dev/video0", "present")
    else:
        add("FAIL", "camera device /dev/video0",
            "missing: attach the webcam with usbipd-win (WSL) and use docker-compose.webcam.yml (Docker)")
elif cam == "folder":
    n = len([f for f in (ROOT / "test_photos").glob("*") if not f.name.startswith(".")]) if (ROOT / "test_photos").is_dir() else 0
    add("OK" if n else "WARN", "CAMERA=folder", f"{n} file(s) in test_photos/")
elif cam == "dog":
    add("OK" if IS_PI else "FAIL", "CAMERA=dog", "running on the Pi" if IS_PI else "only possible on the Pi")

# 7. School AI server reachable (TCP only, no key sent, no request body; the address stays in .env and is not printed)
u = urlparse(os.environ.get("SCHOOL_BASE_URL", ""))
if not u.hostname:
    add("WARN", "school AI server", "SCHOOL_BASE_URL not set in .env; only needed for the experiment")
else:
    try:
        with socket.create_connection((u.hostname, u.port or 80), timeout=3):
            add("OK", "school AI server", "reachable")
    except OSError as e:
        add("WARN", "school AI server", f"not reachable ({e.__class__.__name__}); only needed for the experiment")

# Report
width = max(len(r[1]) for r in results)
for level, name, detail in results:
    print(f"[{level:4}] {name:<{width}}  {detail}")
fails = [r for r in results if r[0] == "FAIL"]
warns = [r for r in results if r[0] == "WARN"]
print(f"\n{len(results) - len(fails) - len(warns)} OK, {len(warns)} warning(s), {len(fails)} missing")
sys.exit(1 if fails else 0)
