# CLAUDE.md

> Fichier lu à chaque session. Garde-le court (< 100 lignes) : chaque ligne doit changer le comportement de Claude. Si une règle n'a jamais servi, supprime-la.

## Projet
- **Nom** : PiDog Recycling Helper (BTS Applied AI, ADOAI2 ; étudiant lanfr144, prof M. Roth)
- **Objectif** : une caméra montre un déchet, le classifieur donne sa classe et une probabilité ; si elle atteint le seuil, le chien tourne la tête vers le bon bac, dit son nom et remue la queue, sinon il penche la tête (« pas sûr »). Objets seulement, jamais de personnes.
- **Stack** : Python 3.13 (`.venv313` via uv ; le 3.12 système marche aussi), Flask, onnxruntime, OpenCV, Pillow ; chien = Raspberry Pi 5 (Debian 13, pidog, robot_hat, vilib) ; WSL2 Ubuntu ; Docker `python:3.13-slim` ; Git `github.com/lanfr144/pidog` ; Taiga.
- **Structure clé** : `src/pidog_recycling/` (config), `src/pidog_app/` (application, simulateur), `scripts/` (outils PC et chien), `tests/`, `specs/` (spec.md, plan.md, tasks.md), `docs/`, `labels.json` (catalogue des classes), `.env` / `.env.example`.
- **Bacs** : `BINS=blue=paper+cardboard,white=glass,yellow=plastic+metal` dans `.env` (un bac = une couleur + une ou plusieurs classes ; le classifieur apprend les classes ; classe sans bac = « pas sûr » ; carton va avec papier s'il n'y a pas de bac carton).
- **Notation** (guide de l'enseignant, `docs/teacher/`) : spec 4 + données/classifieur 4 + application 7 + démo 5 = 20.

## Commandes essentielles
- Installer : `uv venv --python 3.13 .venv313 && uv pip install --python .venv313/bin/python -r requirements-dev.txt`
- Tests : `PYTHONPATH=src .venv313/bin/python -m unittest discover -s tests -t .` ; un fichier : `... -m unittest tests.test_config`
- Contrôles : `python3 scripts/check_env_sync.py`, `python3 scripts/check_secrets.py`, `python3 scripts/check_prereqs.py`
- Photos du chien : `./scripts/dog_photos.sh <classe> <objet> 4` ; tête : `scripts/dog_head.py --pitch -15 --go` (sur le chien)
- Chien : `./todo_wsl.sh copy|camera|check`, `./scripts/monday.sh dog` ; Docker : `docker build -t pidog .`

Lance toujours les tests et `check_env_sync` / `check_secrets` avant de déclarer une tâche terminée.

## Conventions
- Code, commentaires, spec et docs : anglais ; réponses à l'utilisateur : français
- Livraison : un patch `sprint1_fixNN.patch` vérifié par `git apply --check` dans un clone propre + tests, déposé dans `Topic2_pidog`
- Commits (règle TG-27, depuis le 2026-12-11) : `TG-<ref> fixNN: message`, par exemple `TG-159 fix32: dog_hello tested` ; `<ref>` = numéro de la tâche Taiga ; les anciens commits `fixNN:` restent tels quels ; modifications minimales, un sujet par patch
- Limites matérielles (guide) : vitesse ≤ 60, tête yaw ±35, pitch ±20 ; 3 à 6 bacs sur le chien

## Règles critiques (ne jamais enfreindre)
- Ne jamais committer `.env`, clés, jetons, logs du chien ; tout affichage passe par `scripts/infra_guard.py --filter` ; jamais de PASSWORD/PASSWD dans `.env`
- Ne jamais copier `.env` sur le chien ni afficher clés ou adresses privées dans le chat
- **Servo grillé (signalé par le propriétaire le 2026-12-10, patte arrière gauche, servo du bas près du pied, débranché) : les pattes ne bougent JAMAIS.** Aucun script ne doit les commander : ni marche, ni `do_action`, `legs_move`, `set_pose`, `stop_and_lie`, ni `Pidog()` (son initialisation envoie des angles aux pattes, vérifié dans `pidog.py`). Seuls la tête, la queue (`scripts/dog_parts.py`, `robot_hat.Robot`), la voix (`mpg123`) et la caméra servent ; `create_pidog()` refuse le vrai `Pidog()` sans `PIDOG_LEGS_OK=1` ; `tests/test_no_legs.py` le vérifie. Si le chien doit être couché ou déplacé, le propriétaire le fait à la main
- Ne faire bouger le chien qu'avec le « go » explicite du propriétaire, `PIDOG_STATUS=available` **et le propriétaire debout à côté du chien** (jamais par ssh ou VPN seul, même si le drapeau dit `available`) ; arrêter Buddy avant. En fin de tour : `Ctrl+C`, le propriétaire vérifie à l'œil que le chien est couché (guide de l'énoncé), et écrit dans le README ce qui a été testé. Le servo est annoncé réparé (2026-12-29, non vérifié, test TG-60 le 2027-01-04) : les pattes ne bougent toujours pas
- Le LLM externe (Claude) n'est qu'un secours (objets seulement, jamais de personnes) ; la démo tourne avec le serveur de l'école seul : `DEMO=1` + `LLM_PROVIDER=school` + `EXTERNAL_LLM_API_KEY` vide (règle du professeur, 2026-12-10)
- **Demander ce qu'on ne sait pas** : état d'une tâche, valeur, chemin, intention. Ne jamais partir sur une supposition ; poser la question (`AskUserQuestion`) avant d'agir, et ne pas cocher une tâche dont on n'a pas la preuve
- Commandes données à l'utilisateur : toujours dans le répertoire de référence `project_directory` (ici `pidog`), avec ce gabarit ; jamais de `exit` dans un terminal interactif (il se ferme) ; rien ne se lance si on n'est pas dans `pidog` :
  ```bash
  pwd | grep -Eq '/pidog(/|$)' && [ -f "${PWD%%/pidog*}/pidog/CLAUDE.md" ] && {
  cd "${PWD%%/pidog*}/pidog" &&
  commande1 &&
  commande2 &&
  echo "ok" || echo "erreur ret=$?"
  } || echo "Pas dans pidog"
  ```
  (`/mnt/d/pidog` = données, sans `CLAUDE.md` : refusé ; sur le chien le dossier de référence est `projects/lanfr144`, jamais `~/pidog` = bibliothèque SunFounder)
- **Taiga** : si Taiga est utilisé, export tous les jours (`scripts/taiga_daily.sh`, Windows Task Scheduler 08:00, 12:00, 20:00, voir `docs/taiga-backup.md`) ; le nom contient le numéro du jour de la semaine 0..6 (`date +%w`, 0 = dimanche) : 7 versions `taiga_<0..6>` dans `$DATA_DIR/taiga_backup/`, hors Git. Le token reste dans `.env`, jamais dans la tâche planifiée
- Demander avant toute action irréversible ; en cas de doute sur le périmètre, poser une question

## Pièges connus
- Miniforge n'a pas `cv2` : utiliser `/usr/bin/python3` ou `.venv313`
- `.env` est lu par le shell (`set -a; . ./.env`) : pas de `;` ni d'espaces dans les valeurs ; une variable déjà exportée l'emporte sur `.env` (`unset` ou nouveau terminal)
- Disque `/mnt/d` : les liens WSL s'affichent à 0 Ko sous Windows (`--copy`), `copy2` y échoue (`copyfile`)
- `git filter-repo` réécrit les adresses IP privées : les tests construisent leurs IP à l'exécution
- Le chien et le serveur LLM de l'école ne sont joignables qu'à l'école ; ssh par clé à phrase secrète : `ssh-add` d'abord

## Mémoire et compaction
- Règles permanentes : ce fichier ; état de la tâche, décisions, TODO : `NOTES.md` (réécrit, jamais accumulé) ; détails longs : `docs/`, `specs/`
- À la compaction, **conserver** : objectif et critères de réussite, décisions (une ligne + raison), chemins exacts des fichiers, erreurs non résolues, commandes qui marchent, prochaines étapes dans l'ordre
- **Supprimer** : sorties brutes et logs traités, contenu complet des fichiers lus, tentatives abandonnées, politesses
- Une tâche = une session (`/clear` entre deux sujets) ; compacter vers 60 % du contexte avec `/compact <ce qu'il faut garder>`
- Avant une longue pause, mettre à jour `NOTES.md` : Objectif, Fait, Reste à faire (par priorité), Pièges ; à la reprise, le lire en premier
- Pour explorer beaucoup de fichiers, déléguer à un sous-agent et ne garder que sa conclusion

## Façon de travailler
1. Explorer avant de modifier (lire le vrai dépôt GitHub) ; ce qu'on ne trouve pas, on le demande 2. Plan court au-delà de 3 fichiers 3. Petites étapes vérifiables 4. Vérifier (tests, relecture du diff) 5. Résumer en 2-3 lignes

## Style de réponse
- Concis et direct, pas de récapitulatif de ce qui vient d'être fait
- Cite les fichiers avec `chemin:ligne` ; signale hypothèses et incertitudes (ex. sens du pitch de la tête, non testé)

## Références (chargées à la demande)
- Spécification : `specs/spec.md` (version courante v2.7) ; plan : `specs/plan.md` ; tâches : `specs/tasks.md`
- Photos : `docs/photo-protocol.md` ; chien : `docs/environment-dog.md` ; PC : `docs/environment-pc.md`
