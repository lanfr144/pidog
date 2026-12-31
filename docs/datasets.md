# Public datasets used for training

The photos of these datasets are **never stored in Git** (size, and the rights stay with their authors). They are downloaded
by a script into the folder `DATA_DIR` of `.env` (default `~/pidog_data`, outside the Git folder):

```bash
set -a; . ./.env; set +a
python3 scripts/fetch_datasets.py --dry-run     # shows what is missing, writes nothing
python3 scripts/fetch_datasets.py               # downloads what is missing (about 730 MB), builds the manifest
python3 scripts/fetch_datasets.py --remap       # after a change of LABELS: no download, new labels only
```

The script refuses a `DATA_DIR` inside the Git folder unless Git ignores it, and `tests/test_fetch_datasets.py` fails if a
photo prefixed `tn-` or `rw-`, or a `.zip`, is ever tracked by Git. A downloaded zip is deleted after extraction.

## Sources and licences

| | RealWaste (prefix `rw-`) | TrashNet (prefix `tn-`) |
|---|---|---|
| Authors | Sam Single, Saeid Iranmanesh, Raad Raad (2023) | Gary Thung and Mindy Yang (Stanford, 2016) |
| Licence | **CC BY 4.0** (https://creativecommons.org/licenses/by/4.0/): reuse allowed, **credit required** | **MIT** (https://github.com/garythung/trashnet/blob/master/LICENSE): reuse allowed, keep the notice |
| Page | https://archive.ics.uci.edu/dataset/908/realwaste | https://github.com/garythung/trashnet |
| DOI / reference | https://doi.org/10.24432/C5SS4G (UCI Machine Learning Repository) | Yang, M., Thung, G.: Classification of Trash for Recyclability Status, Stanford CS229 project, 2016 |
| File used | `https://archive.ics.uci.edu/static/public/908/realwaste.zip` (about 689 MB) | `https://raw.githubusercontent.com/garythung/trashnet/master/data/dataset-resized.zip` |
| Photos | 4752, 9 classes, 524 x 524 | 2527, 6 classes, 512 x 384 |
| Classes (photos) | cardboard 461, food organics 411, glass 420, metal 790, miscellaneous trash 495, paper 500, plastic 921, textile trash 318, vegetation 436 | cardboard 403, glass 501, metal 410, paper 594, plastic 482, trash 137 |

Each source folder receives a `LICENCE.txt` with the same information, and `manifest.csv` (columns `source, source_class, file,
label, licence`) records the licence of every photo. Check the licence text on the page before the final report: this table
is a summary written on 2026-12-06.

## Where the photos go

```
$DATA_DIR/external/realwaste/<class>/rw-<name>.jpg
$DATA_DIR/external/trashnet/<class>/tn-<name>.jpg
$DATA_DIR/external/manifest.csv            source class -> label of the ACTIVE set (empty = no bin)
$DATA_DIR/external/labelled/<label>/...    links, for the training (Windows Explorer shows a link from WSL as 0 bytes: the real photos are in trashnet/ and realwaste/; `--remap --copy` makes real copies)
```

Photos taken with the dog camera (prefix `own-`) are the **test set** and are never mixed with these. Photos that belong
to no active label are not used for training; they test the "not sure" answer.

## Text to use in the report and in the application

> Training data: RealWaste (Single, Iranmanesh and Raad, 2023, UCI Machine Learning Repository,
> https://doi.org/10.24432/C5SS4G, CC BY 4.0) and TrashNet (Yang and Thung, Stanford, 2016, MIT licence,
> https://github.com/garythung/trashnet). Photos were resized and relabelled by the project; the labels of the project are
> not those of the authors. Own photos taken with the dog camera are used for the test only.

## Limits to remember

- Both datasets were photographed in other places and lighting than the classroom: the model must be checked on own photos.
- A bag or a plastic film is not PMC in Luxembourg and TrashNet/RealWaste do not say so; drink cartons are absent.
- RealWaste photos come from a landfill, TrashNet photos have a plain white background: neither looks like the dog camera.

## CRAB photos (sorting company): NOT in Git

The sorting company CRAB gave a dataset of packaging (`valor_10`): 21 classes, polygon labels (YOLO segmentation), `config.yaml`, `labels.zip`,
`train_part1..6.zip` (3,097 images: 793 real photographs in parts 1 to 4, 2,304 synthetic 640x640 renderings in parts 5 and 6) and
`val.zip` (775 images). **The licence does not allow it in Git**: the zips live in `data/crab/` (ignored by Git, like `data/*`), the
crops made from them in `$DATA_DIR/crab_crops/` (outside the repository, also ignored). `tests/test_crab.py` fails if a file of these
folders, a `crab-*` crop, a `.zip`, a `.cache` or a file of `models/all/` is ever tracked.

### The Data Use Agreement (CRAB Traceability Systems S.à r.l., Luxembourg, represented by Dr. Jeff Mangers)

**Update 2026-12-31:** the **signed copy was read** (`C:\temp\CRAB_DataUseAgreement_FrancoisLange.pdf`, one page): CRAB signed on 19.12.2026; the student wrote "read and approved" and signed, with the date **18/12/2027**, which looks like a slip for 2026 (a 2027 date would be after the end of the Term, 30.09.2027): ask CRAB by e-mail to confirm 2026 or to note the correction. The fields are filled in (programme, project title "PiDog Recycling Helper", term until 30.09.2027); the clauses are the same as in the draft below. The model may be trained with the CRAB photos and they must not leak. About 2000 more photos will come from **another company**: not covered by this agreement, handled like the CRAB data until its own terms are written down.

The clauses below are those of the **draft of 2026-12-17**, unchanged in the signed copy (`CRAB_DataUseAgreement_FrancoisLange.pdf`, kept by the owner, not in Git; the signed copy holds the owner's home address: it is never copied into the repository). In the draft seen on 2026-12-29 the fields
[BTS programme], [address], [Project title] and [30.09.2027] are still in brackets and **neither party has signed**: it must be completed and signed
(student: "read and approved") before the data are used again. What it asks, in short (the text of the agreement is the reference):

| Clause | What it means for this project |
|---|---|
| 1 Permitted use | The data only for this project. **A model trained on them may only be used in the project**; any other use, publication or commercial exploitation of the data or of such a model needs CRAB's written consent. |
| 2 Ownership | The data stay CRAB's property. |
| 3 Confidentiality | The student is the only person who may access the data: not shared with teachers, fellow students or the school; **not uploaded to public repositories, dataset platforms or AI services that may reuse them (GitHub, Kaggle, Roboflow Universe, Hugging Face...)** without CRAB's written consent; stored only on password-protected devices or accounts the student controls. |
| 4 Acknowledgement | The sentence below in the final work and in every presentation; **single images are shown only with CRAB's approval** (e-mail); a copy of the final work goes to CRAB. |
| 5 Personal data | A person, a name or an address in a picture: do not use it, tell CRAB, delete the picture. |
| 6 Deletion | At the end of the term (30.09.2027 at the latest) or when CRAB asks: delete all copies, backups included, and confirm by e-mail. |

> Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg.

What this changes in the repository: the zips, the crops and **the model trained with them (`models/all/`, `models/dog/`) are not in Git**; the
README, the report and the slides carry the sentence and show no CRAB image. **Decision of the owner, 2026-12-31:** a model trained with the CRAB photos may run on the dog
and in the demo but never leaves the school (spec 12). It is put in `models/dog/` (`recycling.onnx`, `classes.json`, ignored by Git); `todo_wsl.sh copy` and
`app-copy` copy it from there when both files are present. `models/recycling.onnx` is tracked and stays trained without them. The photos and crops are never on the dog.
The weights are deleted with the data at the end of the term.



Incident of 2026-12-27: the weights `models/all/` were pushed once to the public repository by mistake (no CRAB image was ever pushed). They were removed from the
tree on 2026-12-29 and then **erased from the whole history** (`git filter-repo --path models/all --invert-paths`, forced push); the history was rewritten, so
every commit hash of before that date changed. The weights stay on the owner's PC only. CRAB is informed. Still open, to ask CRAB by e-mail: whether the
names of the 21 classes in `src/pidog_recycling/crab.py` and this file may stay public.

Where the data may be (check each one at the end of the term and before any computer leaves your hands): the zips in `data/crab/` and the crops in `$DATA_DIR/crab_crops/`
(the WSL of the new PC), nothing else. Not in Downloads, not in OneDrive, not in a backup or a copy of an old PC, not on the dog, not in a chat.

What the data bring and do not bring:

| | |
|---|---|
| Classes of this project covered | `plastic` (about 9,500 objects) and `metal` (about 8,100). **No paper, cardboard or glass.** |
| Not used | `beverage_carton_composite` (1,745): no carton class here, the sorting guide of the teacher decides; `bag_plastic_packaging` (7) and `wrapper_composite` (2). The table is `DEFAULT_MAP` in `src/pidog_recycling/crab.py`. |
| Kind of photos | belts, floors and gardens (real) and Blender-like renderings (synthetic). Neither looks like the dog camera: the model must be checked on own photos. |
| One crop per object | the polygon gives a bounding box, the crop is the square around it (+10 %), at most 256 px; objects smaller than 40 px are dropped. A crop can show a part of a neighbour (label noise). |

Two models are trained and compared (`scripts/train.py --out models/old` = public and own photos only; `--out models/all --extra-dir
$DATA_DIR/crab_crops/train` = the same plus the crops), then `scripts/compare_models.py` writes `docs/reports/model_comparison.md`
(provisional validation, CRAB validation crops, own photos). The new data are optional: the application uses the model chosen from that
report (copy its two files to `models/recycling.onnx` and `models/classes.json`).

