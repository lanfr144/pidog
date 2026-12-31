# Plan des diapositives - 5 minutes (version française)

Même structure et mêmes chiffres que `slides.md` (anglais) : les chiffres viennent de `facts.md`, jamais d'ailleurs.
Total : 5:00. La démo en direct, c'est le chien ; les diapositives 1, 2 et 8 sont courtes. **La diapositive 3 est le repère de la démo en direct.**
Plan B si le chien tombe en panne : la même page sur le PC en simulation (`CAMERA=folder GESTURE=sim`), puis la vidéo d'un bon passage. Le dire en une phrase, sans s'excuser.

| # | Temps | Diapositive | But |
|---|---|---|---|
| 1 | 0:00-0:15 | Titre et objectif | ce que ça fait en une phrase |
| 2 | 0:15-0:40 | Comment ça marche | trois couches : caméra, classifieur, geste |
| 3 | 0:40-3:10 | **DÉMO EN DIRECT** | objets jamais vus par le chien ; « pas sûr » ; une correction dans la page |
| 4 | 3:10-3:40 | Entraînement | données, modèle, test honnête |
| 5 | 3:40-4:00 | Résultats | les chiffres, photos publiques contre caméra du chien |
| 6 | 4:00-4:20 | Ce que j'améliorerais | le point faible et la suite |
| 7 | 4:20-4:45 | Comparaison | avec l'autre étudiant et avec le LLM de l'école |
| 8 | 4:45-5:00 | Limites et remerciements | limites honnêtes, phrase de remerciement, questions |

## 1. Titre et objectif (0:00-0:15)
Sur la diapositive :
- Titre : **PiDog Recycling Helper**
- Sous-titre : un chien robot qui montre le bon bac de tri
- Nom, cours (IA appliquée, ADOAI2), date 2027-01-07
Notes : « Une caméra regarde un déchet. Un classifieur dit ce que c'est et avec quelle certitude. S'il est assez sûr, le chien tourne la tête vers le bac, dit son nom et remue la queue. Place à la démo. »

## 2. Comment ça marche (0:15-0:40)
Sur la diapositive : un schéma de trois boîtes **Caméra** -> **Classifieur** -> **Geste**, avec dessous leurs deux versions :
- Caméra : caméra du chien / webcam / dossier de photos
- Classifieur : modèle ONNX, photo en entrée, classe et probabilité en sortie
- Geste : chien (tête, voix, queue) / simulation `[SIM]`
Dessous : « Si p >= seuil : tête vers le bac, voix, queue. Sinon : tête penchée, "pas sûr". » et les trois bacs : bleu (papier, carton), blanc (verre), jaune (plastique, métal).
Notes : « Chaque couche existe en vrai et en simulé, choisie par un seul réglage : le même code tourne sur mon portable et sur le chien. Une petite page web montre la vidéo, la décision et un journal, et me laisse corriger une mauvaise réponse. »

## 3. DÉMO EN DIRECT (0:40-3:10)
Sur la diapositive : seulement les mots **DÉMO EN DIRECT** et, en petit, `[CAPTURE DE LA PAGE]` en secours.
Déroulé (`docs/demo.md`) :
1. 0:40 les objets du professeur, un par un : le chien dit le bac ; lire l'étiquette et le pourcentage sur la page.
2. 2:00 un objet peu clair : sous le seuil, le chien penche la tête et dit qu'il n'est pas sûr ; corriger dans la page, la photo va dans `data/corrections/`.
3. 2:45 `Échap` ou le bouton de remise à zéro : tête et queue au centre.
Notes : dire ce que la page affiche avant chaque objet (« papier, 96 % ») et le dire à voix haute quand le chien se trompe ou hésite : cela fait partie de la démo.

## 4. Entraînement (3:10-3:40)
Sur la diapositive :
- Données : photos publiques (RealWaste, TrashNet) + mes photos + photos d'une société de tri (chiffres seulement, jamais montrées)
- Modèle de la démo : **[À REMPLIR : avec ou sans les photos de la société]**
- Modèle : MobileNetV3-Small (ImageNet), affiné, exporté en ONNX : 6 ms par photo sur le Pi
- Test : photos jamais vues, séparées **par objet**, pas par photo
- 5 classes + « pas sûr » (`inconnu`), seuil 0,80
Notes : « J'ai entraîné sur le portable, car le chien n'a pas PyTorch. Le jeu de test est mis de côté, séparé par objet : le modèle ne voit jamais une autre photo d'un objet sur lequel il est testé. »

## 5. Résultats (3:40-4:00)
Sur la diapositive : un tableau de deux lignes avec un grand chiffre chacune (voir `facts.md`, section 1) :
- Photos publiques : précision, part de « pas sûr », précision des réponses sûres
- Photos de la caméra du chien : les trois mêmes chiffres, **[À METTRE À JOUR après le 2027-01-05]**
Notes : « Sur des photos publiques propres, ça marche. Sur la caméra du chien, c'est beaucoup plus faible, car les photos ne se ressemblent pas : angle, lumière, flou. Je donne les deux. »

## 6. Ce que j'améliorerais (4:00-4:20)
Sur la diapositive (3 lignes) :
- Plus de photos de la caméra du chien, à sa hauteur, avec des objets variés
- Un seuil par classe, choisi sur ces photos
- Comparer d'autres algorithmes sur les mêmes photos (résultat dans `facts.md`, section 3)
Notes : « Le point faible est l'écart entre photos publiques et caméra du chien. Plus de photos à moi, c'est la première chose que je ferais. »

## 7. Comparaison (4:20-4:45)
Sur la diapositive : un tableau, une ligne par classifieur, une colonne pour la précision sur les mêmes photos de test : mon modèle, celui de l'autre étudiant **[À REMPLIR]**, le LLM de l'école (`school-fast`, `school-general`) **[À METTRE À JOUR]**.
Notes : « Le guide demande de comparer les deux précisions et d'expliquer l'écart. [Expliquer : données, modèle, caméra, seuil.] J'ai aussi demandé au modèle de l'école de trier les mêmes photos ; c'est un gros modèle, donc un plafond, pas un concurrent. »

## 8. Limites et remerciements (4:45-5:00)
Sur la diapositive :
- Limites honnêtes : les pattes ne bougent pas (un servo a été endommagé : tête, queue et voix seulement) ; un objet à la fois sur fond uni à environ 35 cm ; faible sur des objets différents des photos d'entraînement ; angles des bacs calibrés le jour même
- Dernière ligne, **exactement en anglais** : "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."
  Dessous, en plus petit, la traduction : « Une partie des images utilisées dans ce travail a été fournie par CRAB Traceability Systems S.à r.l., Luxembourg. »
- Données publiques : RealWaste (CC BY 4.0), TrashNet (MIT)
- Questions
Notes : dire la phrase de remerciement à voix haute une fois. « Le README permet à quelqu'un d'autre de lancer le projet et liste ce qui ne marche pas. »
