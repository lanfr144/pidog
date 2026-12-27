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
folders, a `crab-*` crop, a `.zip` or a `.cache` is ever tracked. Ask the company for the licence text and put its wording here before
the final report; until then the data are used for the experiment only and the report states the source (CRAB, Luxembourg).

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

