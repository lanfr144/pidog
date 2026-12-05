#!/usr/bin/env bash
# Vérification de l'environnement de développement PiDog (WSL / Linux)
# Usage :  cd ~/pidog && bash check_pidog.sh
# Ne modifie rien : lecture seule.

PYS=("/usr/bin/python3")
[ -x "$HOME/miniforge3/bin/python3" ] && PYS+=("$HOME/miniforge3/bin/python3")

echo "=============== 1. SYSTEME ==============="
. /etc/os-release 2>/dev/null && echo "OS            : $PRETTY_NAME"
echo "debian_version: $(cat /etc/debian_version 2>/dev/null)"
echo "Noyau         : $(uname -r)"
grep -qi microsoft /proc/version && echo "Environnement : WSL" || echo "Environnement : Linux natif"
echo "Architecture  : $(uname -m) / $(getconf LONG_BIT) bits"
echo "Dossier actuel: $(pwd)   (doit etre sous /home, pas /mnt/c)"
case "$(pwd)" in /mnt/*) echo "  !! ATTENTION: dossier sur le disque Windows -> lgpio echouera";; esac

echo
echo "=============== 2. PYTHON ==============="
type -a python3 2>/dev/null | sed 's/^/  /'
echo "  python (PATH) -> $(command -v python 2>/dev/null)"
echo "  pip3          -> $(command -v pip3 2>/dev/null)"
[ -n "$VIRTUAL_ENV" ] && echo "  VIRTUAL_ENV=$VIRTUAL_ENV"
[ -n "$CONDA_PREFIX" ] && echo "  CONDA_PREFIX=$CONDA_PREFIX (conda actif)"

echo
echo "=============== 3. PAQUETS PYTHON (par interpreteur) ==============="
cat > /tmp/check_pidog_py.py <<'EOF'
import sys, os, importlib, importlib.metadata as md, subprocess, tempfile

print("Interpreteur :", sys.executable, sys.version.split()[0])

# (nom du module, nom de la distribution pip, obligatoire pour pidog ?, remarque)
MODS = [
    ("smbus2",        "smbus2",        True,  "bus I2C"),
    ("lgpio",         "lgpio",         True,  "GPIO (paquet apt: python3-lgpio)"),
    ("gpiozero",      "gpiozero",      True,  ""),
    ("spidev",        "spidev",        True,  ""),
    ("serial",        "pyserial",      True,  ""),
    ("PIL",           "pillow",        True,  ""),
    ("pygame",        "pygame",        True,  "son"),
    ("pyaudio",       "pyaudio",       True,  "micro"),
    ("sunfounder_voice_assistant", "sunfounder-voice-assistant", True, "voix / TTS"),
    ("numpy",         "numpy",         True,  ""),
    ("cv2",           "opencv-python", False, "vilib (paquet apt: python3-opencv)"),
    ("flask",         "Flask",         False, "vilib: flux video web"),
    ("imutils",       "imutils",       False, "vilib"),
    ("qrcode",        "qrcode",        False, "vilib"),
    ("pyzbar",        "pyzbar",        False, "vilib"),
    ("readchar",      "readchar",      False, "exemples (clavier)"),
    ("picamera2",     "picamera2",     False, "camera Pi : normal si absent sous WSL"),
]
def ver(dist):
    for d in (dist, dist.replace("-", "_"), dist.lower()):
        try: return md.version(d)
        except Exception: pass
    return None

print(f"  {'module':28} {'etat':8} {'version':12} remarque")
for mod, dist, req, note in MODS:
    spec = importlib.util.find_spec(mod)
    state = "OK" if spec else ("MANQUE" if req else "absent")
    print(f"  {mod:28} {state:8} {str(ver(dist) or '-'):12} {note}")

# robot_hat / pidog / vilib : test d'import dans un sous-processus, depuis /tmp,
# avec contournement de /proc/device-tree (specifique Raspberry Pi)
CODE = r'''
import os, tempfile, warnings
os.chdir(tempfile.gettempdir())
_real = os.listdir
if not os.path.isdir("/proc/device-tree/"):
    os.listdir = lambda p=".": [] if p == "/proc/device-tree/" else _real(p)
import importlib
m = importlib.import_module("{mod}")
print("importe:", getattr(m, "__file__", "?"), getattr(m, "__version__", ""))
'''
print()
for mod, dist in (("robot_hat", "robot-hat"), ("pidog", "pidog"), ("vilib", "vilib")):
    v = ver(dist) or ver(mod)
    spec = importlib.util.find_spec(mod)
    if not spec:
        print(f"  {mod:10} MANQUE (pip: {dist})")
        continue
    r = subprocess.run([sys.executable, "-c", CODE.format(mod=mod)],
                       capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir())
    last_err = (r.stderr.strip().splitlines() or [""])[-1]
    if r.returncode == 0:
        warns = [l for l in r.stderr.splitlines() if "UserWarning" in l or "missing python module" in l]
        print(f"  {mod:10} installe v{v}, import OK" + (f"  (avertissement: {warns[0].strip()[:110]})" if warns else ""))
    else:
        print(f"  {mod:10} installe v{v}, import ECHEC: {last_err[:140]}")
EOF
for PY in "${PYS[@]}"; do
  echo "-----"
  (cd /tmp && "$PY" -I /tmp/check_pidog_py.py 2>&1)
done
rm -f /tmp/check_pidog_py.py

echo
echo "=============== 4. PAQUETS APT ==============="
for p in python3-lgpio liblgpio1 i2c-tools espeak libsdl2-dev libsdl2-mixer-dev portaudio19-dev sox libsox-fmt-mp3 \
         libttspico-utils python3-opencv opencv-data ffmpeg libzbar0 python3-pyqt5 python3-opengl python3-flask \
         raspi-config python3-picamera2 rpicam-apps python3-libcamera; do
  if dpkg -s "$p" >/dev/null 2>&1; then printf "  %-24s installe\n" "$p"
  else
    avail=$(apt-cache policy "$p" 2>/dev/null | awk '/Candidate:/{print $2}')
    if [ -n "$avail" ] && [ "$avail" != "(none)" ]; then printf "  %-24s MANQUE (disponible)\n" "$p"
    else
      case "$p" in
        raspi-config|python3-picamera2|rpicam-apps|python3-libcamera)
          printf "  %-24s absent (paquet Raspberry Pi OS : normal sous WSL/Ubuntu)\n" "$p";;
        *) printf "  %-24s MANQUE et introuvable (essayez: sudo apt update)\n" "$p";;
      esac
    fi
  fi
done

echo
echo "=============== 5. MATERIEL (attendu absent sous WSL) ==============="
for f in /proc/device-tree /dev/i2c-1 /dev/gpiochip0 /dev/spidev0.0 /dev/video0; do
  [ -e "$f" ] && echo "  present : $f" || echo "  absent  : $f"
done
grep -qi microsoft /proc/version && echo "  -> sous WSL, le code qui commande les servos/capteurs doit tourner sur le Raspberry Pi."

echo
echo "=============== 6. FICHIERS DU PROJET ==============="
echo "Contenu de $(pwd):"
ls -la | head -40
[ -d /opt/vilib ] && echo "  /opt/vilib : present" || echo "  /opt/vilib : absent"
find . -maxdepth 3 -name '.lgd-nfy*' 2>/dev/null | sed 's/^/  fichier lgpio residuel: /'
echo "Exemples PiDog trouves :"
find "$HOME" -maxdepth 4 -type d -name examples -path '*pidog*' 2>/dev/null | head -5 | sed 's/^/  /'

echo
echo "Fin de la verification."
