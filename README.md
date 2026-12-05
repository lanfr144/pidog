# PiDog — Laboratoire de développement (WSL2) & Déploiement Raspberry Pi

Ce projet fournit un **laboratoire de développement complet pour SunFounder PiDog** (aligné avec le *PiDog Open Day — Student Guide*) permettant de :
- développer, simuler et tester la logique métier, la vision et les comportements **hors-ligne dans WSL2** (sans le robot physique) grâce à `MockPidog` et `MockVilib` ;
- interroger dynamiquement les **capacités réelles ou simulées du PiDog** avant chaque exercice afin de ne jamais envoyer une commande non supportée ;
- exécuter **exactement le même code** sur le Raspberry Pi 5 du PiDog (`AIHound`) dès qu'il est disponible.

---

## 1. Architecture du projet

```text
pidog/
├── .env                         # Configuration locale avec secrets (IGNORÉ par Git)
├── .env.example                 # Modèle de configuration commenté (SUIVI par Git)
├── .gitignore                   # Protège .env et ignore caches / .lgd-nfy*
├── pyproject.toml               # Dépendances Python & configuration pytest
├── README.md                    # Procédure complète du laboratoire
├── src/pidog_app/
│   ├── __init__.py
│   ├── capabilities.py          # Interrogation des actions, capteurs et limites du PiDog
│   ├── factory.py               # Bascule auto: Pidog/Vilib réels sur RPi, Mocks en WSL
│   ├── mock_pidog.py            # Simulation de l'API Pidog 1.4.0 (servos, capteurs, RGB, audio)
│   ├── mock_vilib.py            # Simulation de l'API Vilib 0.4.0 (caméra, couleurs, visages, QR, photos)
│   └── behaviors.py             # Comportements réutilisables (patrouille, tactile, suivi couleur)
├── examples/
│   └── demo_wsl.py              # Script de démonstration exécutable en WSL et sur Raspberry Pi
├── scripts/
│   ├── check_deployment.py      # Diagnostic complet de ce qui est installé (WSL et Raspberry Pi)
│   └── inspect_pidog.py         # Liste actions & options du PiDog (à lancer avant chaque exercice)
└── tests/
    ├── test_capabilities.py     # Tests d'interrogation des capacités du PiDog
    ├── test_deployment.py       # Tests de tout ce qui est installé (CLI, paquets, matériel RPi)
    ├── test_pidog_behaviors.py  # Tests unitaires MockPidog & comportements
    └── test_mock_vilib.py       # Tests unitaires MockVilib & suivi visuel
```

> **Pourquoi `src/pidog_app/` et pas `pidog/` ?**
> Pour ne jamais masquer la bibliothèque officielle SunFounder (`from pidog import Pidog`) lorsque le projet est déployé sur le Raspberry Pi.

---

## 2. Prérequis — Poste Windows + WSL2

### 2.1 Windows
1. **Windows 10 (2004+) ou Windows 11** avec **WSL2** activé.
2. Une distribution **Ubuntu 24.04 LTS** installée dans WSL2 (PowerShell administrateur si besoin) :
   ```powershell
   wsl --install -d Ubuntu-24.04
   ```
3. (Recommandé) **VS Code** avec les extensions *WSL* et *Remote - SSH*.

### 2.2 Paquets système dans WSL (Ubuntu 24.04)
```bash
sudo apt update
sudo apt install -y \
    git \
    curl \
    python3 \
    python3-pip \
    python3-venv \
    python3-opencv \
    openssh-client \
    rsync \
    mpg123
```

#### Prérequis système optionnels (selon les exercices)
- **QR codes (`pyzbar`)** :
  ```bash
  sudo apt install -y libzbar0
  ```
- **Audio local (TTS/STT)** :
  ```bash
  sudo apt install -y espeak sox libsox-fmt-mp3 portaudio19-dev
  ```

### 2.3 Ce qu'il NE faut PAS installer dans WSL
WSL2 tourne sur un noyau `x86_64` sans matériel Raspberry Pi (`/proc/device-tree`, `/dev/i2c*`, `/dev/spidev*`, `/dev/gpiomem*`, `/dev/gpiochip*`, `/dev/video*` absents) :
- Ne pas installer `picamera2` / `libcamera` (`libcamera` n'existe pas sur PyPI et dépend de Raspberry Pi OS).
- Ne pas exécuter `raspi-config` ni `i2samp.sh` dans WSL (uniquement sur le Raspberry Pi).

---

## 3. Mise en place du laboratoire dans WSL

### 3.1 Cloner le dépôt et installer les dépendances Python

#### Option A — Environnement virtuel dédié (recommandé)
```bash
cd ~
git clone https://github.com/lanfr144/pidog.git
cd ~/pidog

python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip

# Dépendances de base + tests + serveur IA de l'école (openai + onnxruntime) + Flask
pip install -e ".[dev,web,ai]"

# (Optionnel) Pour entraîner votre modèle image (MobileNet -> ONNX) sur le PC/WSL :
# Le Raspberry Pi possède onnxruntime + OpenCV, mais PAS PyTorch ni scikit-learn.
pip install -e ".[train]"
```

#### Option B — Python système Ubuntu (sans `.venv`)
```bash
sudo apt install -y python3-numpy python3-opencv python3-pytest python3-dotenv
# Client Python OpenAI (pour appeler le serveur IA de l'école) :
pip3 install openai --break-system-packages
```

### 3.2 Configurer `.env` à partir de `.env.example`
```bash
cp .env.example .env
```
Renseigner ensuite les valeurs dans `.env` (**fichier ignoré par Git — ne jamais le commiter ni copier une clé API dans un prompt/chat**) :

| Variable | Rôle | Exemple / Valeur attendue |
| --- | --- | --- |
| `PIDOG_HOST` | Adresse IP du PiDog | `${PIDOG_HOST}` *(donnée par le prof ou via `ip a`)* |
| `PIDOG_SSH_USER` | Identifiant SSH sur le Raspberry Pi | `${PIDOG_SSH_USER}` *(ou login fourni)* |
| `PIDOG_SSH_PASSWORD` | Mot de passe SSH *(préférer une clé SSH)* | `<mot_de_passe>` |
| `PIDOG_BASE_URL` | URL de l'interface web Buddy (port 8000) | `http://${PIDOG_HOST}:8000/` |
| `PIDOG_REMOTE_DIR` | Votre dossier personnel sur le Pi | `~/projects/<votre-nom>` |
| `CAMERA_MODE` | Source caméra (`dog`, `webcam`, `folder`) | `folder` en WSL, `dog` sur le Pi |
| `GESTURE_MODE` | Exécution gestes (`dog`, `sim`) | `sim` en WSL, `dog` sur le Pi |
| `APP_PORT` | Port de votre app web | `8101` *(étudiant 1)* ou `8102` *(étudiant 2)* |
| `CAMERA_USERNAME` / `CAMERA_PASSWORD` | Identifiants du flux/serveur caméra | `<login>` / `<mot_de_passe>` |
| `CAMERA_BASE_URL` | URL du flux / app caméra | `http://${PIDOG_HOST}:8101/` |
| `PIDOG_MAX_SPEED` | Vitesse max moteurs autorisée | `60` *(ne jamais dépasser 60)* |
| `PIDOG_HEAD_YAW_LIMIT` | Limite gauche/droite tête (°) | `35` *(plage `-35..35`)* |
| `PIDOG_HEAD_PITCH_LIMIT` | Limite haut/bas tête (°) | `20` *(plage `-20..20`)* |
| `VOICE_AUDIO_FORMAT` | Format des fichiers vocaux | `mp3` *(joué par `mpg123 -q`)* |
| `SCHOOL_API_KEY` | Clé API personnelle du serveur IA de l'école | `<clé fournie par l'enseignant>` |
| `SCHOOL_AI_BASE_URL` | Adresse du serveur IA de l'école | `${SCHOOL_BASE_URL}` |
| `OPENAI_API_KEY` / `OPENAI_BASE_URL` | Alias auto-liés aux variables `SCHOOL_*` | `${SCHOOL_API_KEY}` / `${SCHOOL_AI_BASE_URL}` |
| `AI_MODEL_FAST` | Modèle rapide (texte + vision) | `school-fast` |
| `AI_MODEL_GENERAL` | Modèle complet (prévoir `max_tokens >= 2000`) | `school-general` |
| `AI_MODEL_TTS` | Synthèse vocale (générer les MP3 sur PC) | `school-tts` |
| `AI_TTS_VOICE` | Voix TTS (`female` / `male` + langue) | `female` *(ex. `female-british-english`, `male-french`)* |
| `AI_MODEL_STT` | Reconnaissance vocale (optionnel) | `school-stt` |

### 3.3 Tester l'accès au serveur IA de l'école (depuis WSL, puis depuis le Pi)
```bash
set -a && source .env && set +a
curl -H "Authorization: Bearer $SCHOOL_API_KEY" "$SCHOOL_AI_BASE_URL/models"
```
> **Règle du cours** : appeler **uniquement** le serveur IA de l'école (`${SCHOOL_BASE_URL}`), jamais l'API publique OpenAI ni un service externe.

---

## 4. Règle avant chaque exercice : demander au PiDog ses capacités

Avant de coder ou de prompter un nouvel exercice, **interroge toujours le PiDog** pour obtenir la liste exacte des actions supportées et des périphériques/options réellement disponibles (caméra, micro, haut-parleur, ultrason, tactile, direction sonore, IMU, LEDs RGB, limites de sécurité) :

```bash
# Affichage lisible
python3 scripts/inspect_pidog.py

# Export JSON (pratique à fournir en contexte à votre assistant IA)
python3 scripts/inspect_pidog.py --json
```

Cela évite de demander au robot des mouvements inexistants, des vitesses > 60 ou des périphériques absents (ex. microphone ALSA inexistant en WSL).

### Préparation « Spec-Driven » avant le premier développement (Student Guide)
Avant de générer le code applicatif d'un projet (ex. `recycling-helper/`), prévoir :
- `specs/` : `principles.md`, `spec.md`, `plan.md`, `tasks.md` (à faire valider avant le code) ;
- `data/` (photos d'entraînement, 1 dossier par catégorie — **uniquement des objets, jamais de personnes**) ;
- `test_photos/` (~20 % des photos réservées au test, jamais vues à l'entraînement) ;
- `models/` (modèle exporté en ONNX, ex. `recycling.onnx`) ;
- `requirements.txt` et `.env.example`.

---

## 5. Vérification du laboratoire dans WSL

```bash
cd ~/pidog

# 1. Vérifier tout ce qui est installé (CLI, Python, vision, web, IA, voix, paquets SunFounder)
python3 scripts/check_deployment.py

# 2. Interroger les capacités du PiDog (mode simulation en WSL)
python3 scripts/inspect_pidog.py

# 3. Lancer la démonstration complète (MockPidog + MockVilib)
python3 examples/demo_wsl.py

# 4. Lancer toute la suite de tests (comportements + capacités + déploiement)
pytest
```

Contrôle manuel du mode :
```bash
PIDOG_MOCK=1 python3 examples/demo_wsl.py   # Force la simulation
PIDOG_MOCK=0 sudo python3 examples/demo_wsl.py  # Force le matériel réel
```

---

## 6. Préparation du Raspberry Pi (robot physique)

> **Important** : toutes les commandes de cette section s'exécutent **sur le Raspberry Pi du PiDog** (jamais dans WSL).

### 6.1 Trouver l'adresse IP du PiDog (accès direct écran + clavier + souris)
Si l'adresse IP du PiDog a changé ou n'est pas connue :
1. Brancher un **écran** (HDMI), un **clavier** et une **souris** directement sur le Raspberry Pi du PiDog.
2. Ouvrir un terminal sur le PiDog et lancer :
   ```bash
   ip a
   ```
   *(ou `hostname -I` pour afficher uniquement les adresses IPv4 actives)*
3. Relever l'adresse IP sur l'interface réseau active (généralement `wlan0` en Wi-Fi ou `eth0` en Ethernet, par ex. `${PIDOG_HOST}`) et la reporter dans `PIDOG_HOST` de votre `.env`.

### 6.2 Activer les interfaces matérielles (si Raspberry Pi neuf)
```bash
sudo raspi-config
```
Sélectionner **`3 Interface Options`**, puis activer :
1. **`SSH`** → **Yes**
2. **`I2C`** → **Yes** *(servos PWM, MCU Robot HAT, IMU SH3001, bandeau LED RGB)*
3. **`SPI`** → **Yes** *(requis par `robot-hat` / direction sonore)*

Terminer avec **`<Finish>`** et redémarrer.

### 6.3 Installer les bibliothèques officielles SunFounder (si Pi neuf)
```bash
sudo apt update
sudo apt install -y git python3-pip python3-setuptools python3-smbus mpg123

# Robot HAT (2.5.x)
git clone -b 2.5.x --depth=1 https://github.com/sunfounder/robot-hat.git ~/robot-hat
cd ~/robot-hat && sudo bash install.sh

# Vilib (installe picamera2 / libcamera sur Raspberry Pi OS)
git clone --depth=1 https://github.com/sunfounder/vilib.git ~/vilib
cd ~/vilib && sudo python3 install.py

# PiDog
git clone --depth=1 https://github.com/sunfounder/pidog.git ~/sunfounder-pidog
sudo pip3 install ~/sunfounder-pidog --break-system-packages

# Audio I2S + diagnostic matériel
sudo robot_hat speaker setup
sudo reboot
```

Après redémarrage, vérifier l'état matériel :
```bash
robot_hat doctor
robot_hat speaker test
```

---

## 7. Configuration SSH & Déploiement (WSL → Raspberry Pi)

Depuis **WSL**, une fois le Raspberry Pi allumé sur le réseau *(remplacer `<login>` et `<IP_DU_PI>`)* :

```bash
# 1. Générer une clé SSH si absente
test -f ~/.ssh/id_ed25519 || ssh-keygen -t ed25519 -C "wsl-pidog"

# 2. Copier la clé publique sur le Raspberry Pi
ssh-copy-id -i ~/.ssh/id_ed25519.pub <login>@<IP_DU_PI>

# 3. Créer l'alias SSH `pidog`
cat << 'EOF' >> ~/.ssh/config
Host pidog
    HostName <IP_DU_PI>
    User <login>
    IdentityFile ~/.ssh/id_ed25519
    ServerAliveInterval 60
EOF
chmod 600 ~/.ssh/config

# 4. Tester la connexion
ssh pidog "hostname && ip a"
```

### Déployer et exécuter sur le PiDog (dans votre créneau)
```bash
# 1. Vérifier que personne (ni Buddy) n'utilise la caméra ou les moteurs
ssh pidog "ps aux | grep -E 'main.py|app.py' | grep -v grep"
# (Si Buddy tourne, cliquer sur "Send Buddy to sleep" sur http://<IP_DU_PI>:8000)

# 2. Créer votre dossier dédié (ne jamais modifier ~/pidog-open-day ni celui du binôme)
ssh pidog "mkdir -p ~/projects/<votre-nom>/pidog"

# 3. Synchroniser votre code WSL -> Raspberry Pi
rsync -avz --exclude '.git' --exclude '.venv' --exclude '.env' --exclude '.lgd-nfy*' --exclude '__pycache__' \
    ~/pidog/ pidog:~/projects/<votre-nom>/pidog/

# 4. Première fois sur le Pi : créer le venv en héritant des paquets système (OpenCV, onnxruntime, picamera2, pidog)
ssh -t pidog "bash -lc 'cd ~/projects/<votre-nom>/pidog && python3 -m venv --system-site-packages .venv && source .venv/bin/activate && pip install -e .[dev,web]'"

# 5. Vérifier déploiement + capacités matérielles sur le Pi
ssh -t pidog "bash -lc 'cd ~/projects/<votre-nom>/pidog && source .venv/bin/activate && python3 scripts/check_deployment.py && python3 scripts/inspect_pidog.py && pytest'"
```

> **Piège critique SSH (Student Guide)** : ne jamais lancer un programme PiDog par une commande SSH non-interactive directe comme `ssh pidog "python app.py"`. Sans shell de login, `/usr/sbin` est absent du `PATH` et **les servos ne bougent pas silencieusement sans erreur**. Ouvrez toujours une session SSH interactive (`ssh pidog`) ou entourez la commande avec `bash -lc '...'`.

### Règles de sécurité matérielle
- Poser le PiDog **au sol**, jamais sur une table.
- Vitesses moteurs **`<= 60`**, angles tête **`yaw ∈ [-35, 35]`**, **`pitch ∈ [-20, 20]`**.
- À la fin de votre créneau : `Ctrl+C`, vérifier que le PiDog est **couché** (`dog.close()`), et documenter vos tests.
- Pour la voix sur le Pi : générer les MP3 sur le PC avec `school-tts` puis jouer avec `mpg123 -q fichier.mp3` (évite d'avoir à stocker une clé API sur le Pi).

---

## 8. Dépannage courant

| Symptôme | Cause | Solution |
| --- | --- | --- |
| `FileNotFoundError: '/proc/device-tree/'` dans WSL | Import direct de `robot_hat` ou `pidog` hors Raspberry Pi | Passer par `create_pidog()` dans `pidog_app.factory` |
| `ERROR: No matching distribution found for libcamera` | `libcamera` n'est pas sur PyPI (paquet Raspberry Pi OS) | Utiliser `get_vilib()` (`MockVilib`) en WSL ; `install.py` sur le Pi |
| `ModuleNotFoundError: No module named 'smbus'` | `python3-smbus` absent (`smbus2` ne suffit pas pour `rgb_strip.py`) | Sur le Pi : `sudo apt install -y python3-smbus` |
| Les servos ne bougent pas sans message d'erreur | Commande SSH une-ligne sans `/usr/sbin` dans `PATH` | Lancer dans une session `ssh pidog` normale ou avec `bash -lc '...'` |
| Vidéo noire sur le PiDog | Un autre script (`Buddy` / `app.py`) occupe déjà la caméra | Vérifier `ps aux` et mettre Buddy en veille avant de démarrer |
| `sounddevice` détecte `0` périphérique dans WSL | Pas de périphérique ALSA matériel dans WSL2 | Tester avec des fichiers `.wav`/`.mp3` ou mocks en WSL, valider sur le Pi |
| Fichiers `.lgd-nfy0` dans le dossier | FIFO résiduel créé par `lgpio` | Ignoré par `.gitignore` ; supprimable via `rm -f .lgd-nfy*` |


---


A camera looks at one object. A classifier names the bin (blue = Paper, green = Glass, yellow = PMC, black = Residual)
and a probability. If the probability reaches the limit of that bin, the dog turns its head to the bin, says its name
and wags its tail. If not, it tilts its head and says it is not sure. A web page shows the video, the decision and a log
where a human can give the right answer; corrected photos are exported for retraining. Objects only, never people.

PC version first (webcam in WSL or Docker, head turn shown on screen), then the dog.

## Where things are

| Path | What |
|---|---|
| `specs/` | `principles.md`, `spec.md`, `plan.md`, `tasks.md` (generated), weekly reviews. Spec first, then plan, then code |
| `docs/` | environment (PC, dog), Git workflow, photo protocol, Taiga export, bin photos |
| `src/pidog_recycling/` | the application (sprint 2 onward); `config.py` reads `.env` and `PIDOG_STATUS` |
| `scripts/` | `pidog_status.sh`, `export_taiga.py`, `split_dataset.py`, `check_no_people.py`, `check_prereqs.py`, `check_pidog.sh`, `dog_hello.py` |
| `tests/` | `python3 -m unittest discover -s tests -t .` |
| `labels.json` | the 4 bins: id, category, colour, first-estimate yaw, speech |

## Start

```bash
cp .env.example .env            # fill in only what you need; .env is never committed
set -a; . ./.env; set +a        # every script reads its settings from the environment
bash scripts/check_pidog.sh | tee docs/check_pidog_report.txt     # read-only check of the PC set-up
python3 scripts/check_prereqs.py                                  # prerequisites (exit code 1 if something is missing)
python3 -m unittest discover -s tests -t .                        # tests
```

Docker (PC only; the dog has no Docker): see "Run with Docker" below.

## Run with Docker (PC only)

```bash
docker compose run --rm check                     # verify all prerequisites
docker compose up app                             # CAMERA=folder works without a camera (needs app.py, sprint 2)
docker compose -f docker-compose.yml -f docker-compose.webcam.yml up app   # with the webcam
```

Webcam in WSL (PowerShell as administrator, once per plug-in): `usbipd list`, `usbipd bind --busid <BUSID>`,
`usbipd attach --wsl --busid <BUSID>`; then in WSL `ls -l /dev/video0`. If it is missing, the WSL kernel has no
UVC/V4L2 drivers: use `CAMERA=folder` meanwhile.

## Rules in one minute

- Commits: `TG-<ref> short text` (ref = Taiga number). Version tags `X.Y.Z` (1.0.0 environment, 1.1.0 spec, 1.2.0 model, 1.3.0 on the dog, 2.0.0 demo).
- All text files use LF, no CR (`.gitattributes`). Develop in WSL, in the Linux file system (not `/mnt/c`).
- No secret in Git. Everything configurable is in `.env`.
- The dog: ask the owner first; `scripts/pidog_status.sh get`; no movement without an explicit "go". Speed <= 60, yaw -35..35, pitch -20..20, dog ends lying down.
