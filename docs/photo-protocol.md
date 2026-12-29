# Photo protocol (TG-53)

Goal: training data and a test set the model never saw, taken like the demo. Objects only, never people.

## Set-up
- Plain, light, matt background (a sheet of white or grey paper); no pattern, no shadow of a person.
- Same light as the demo room; take some photos with another light on purpose (lamp on and off).
- Camera at the height and distance of the dog's camera (to measure: about 30-40 cm from the object, dog sitting).
- One object at a time. No hand in the picture if it can be avoided. No faces, no screens showing people, no readable names or addresses on labels.

## What to photograph
- The active classes of `.env` (default 5 classes in 3 bins: `paper` and `cardboard` (blue), `glass` (white), `plastic` and `metal` (yellow); `python3 scripts/check_prereqs.py` lists bins and classes). Photograph the CLASS, not the bin: `scripts/dog_photos.sh cardboard milk-carton 3`. An object that fits no class (food, textile, a toy...) is not photographed for training; keep a few to test the "not sure" answer, never in a class folder.
- About 50 photos per class (more for a very varied category). Count different OBJECTS, not only angles: at least 10 objects per class, 3 to 5 photos each (different side, rotation, position).
- Ambiguous objects (greasy pizza box, drink carton, dirty paper): label them by the class (and so the bin) they belong to in the sorting guide the teacher gives; if you cannot decide, do not photograph them. The dog only reports a bin and a probability, so no further rule is needed.
- The test set (`test_photos/`) is made only of your own photos taken with the dog camera (`scripts/dog_photos.sh`, 640x480). Photos from the sorting company (`data/raw_external/`, with their licence text) are extra training data, like RealWaste and TrashNet (`scripts/fetch_datasets.py`, prefixes `rw-`, `tn-`). Own photos get the prefix `own-` in the object name if they ever mix with those.

## File names
`data/raw/<label>/<label>_<object>_<nnn>.jpg` - for example `glass_bottle-green_003.jpg`. Resolution 640x480 or more, JPEG.
The `<object>` part is how the split knows two photos show the same object.

## Taking the photos with the dog camera (640 x 480)
For one object at a time, the dog only uses its camera (no movement):

```bash
scripts/pidog_status.sh set available                 # the dog can be reached; ssh key loaded (ssh-add)
./todo_wsl.sh copy                                    # once: todo_pidog.sh goes to the dog
./scripts/dog_photos.sh glass bottle-green 4          # 4 photos of ONE object: label, object name, count
./scripts/dog_photos.sh pmc can-cola 4 --dry-run      # only shows the file names
scripts/pidog_status.sh set unavailable
```

Between two photos, turn the object (another side, another position); press Enter to take a photo, `q` to stop. The photos are
saved as `data/raw/<label>/<label>_<object>_<nnn>.jpg` (numbering continues if the object already has photos). Look at each photo,
then follow "After the session".

## Photos taken with a phone (fast way)
Put the pictures in folders named by class and object (the file names do not matter), on a plain background, the object whole and alone:

```
phone_photos/glass/jar-pickles/IMG_0012.jpg ...      (about 5 photos per object, other side or rotation each time)
phone_photos/metal/can-cola/IMG_0101.jpg ...
```

```bash
python3 scripts/import_phone_photos.py phone_photos          # dry run: the list, nothing written
python3 scripts/import_phone_photos.py phone_photos --go     # copies to data/raw/<class>/<class>_ph-<object>_<nnn>.jpg
/usr/bin/python3 scripts/check_no_people.py data/raw         # objects only, never people
python3 scripts/split_dataset.py                             # split by object (train / test_photos)
```

The script turns each picture upright, removes its metadata (location, camera, date), reduces it to 800 pixels on the long side and never
overwrites. `phone_photos/` stays outside Git (add it to `.gitignore` if it is inside the repo: `data/` already is ignored).
Phone photos train the model; the test that counts is the one with the dog camera (`scripts/dog_photos.sh`).

## After the session
1. `/usr/bin/python3 scripts/check_no_people.py data/raw` (the system Python has OpenCV; the miniforge one does not), then look at every flagged photo and at a contact sheet of the others (TG-56).
2. `python3 scripts/split_dataset.py` -> `data/train/<label>/`, `test_photos/<label>/` (the test set, about a fifth, never trained on) and `data/split.json` with the count per label (TG-55). It is repeatable (`--seed`).
3. Commit `data/split.json` only; photos stay out of Git (`.gitignore`).

## Head pose of the dog while taking photos

The camera is on the head. For a horizontal view hold the head with the script (head only, the legs never move), in a normal ssh session on the dog, with Buddy stopped:

```bash
cd ~/projects/lanfr144 && sudo -v && python3 dog_head.py --pitch -15 --go     # Enter ends it
```

Measured by the owner on 2026-12-11: `--pitch -15` gives a horizontal camera. In a second window on the PC: `./scripts/dog_photos.sh <class> <object> 4` (an object name uses a-z, 0-9 and `-`). Photos of an empty scene or of an object that is not a waste are not training photos: delete them.

## Photos named by object, sorted afterwards (sort_photos.py)

Photos taken without a class (`soda-can_1.jpg`, `newspaper_3.jpg`, in `test_photos/dog_cam/` after `./todo_wsl.sh fetch`) are filed into
`data/raw/<class>/<class>_<object>_<nnn>.jpg` with `python3 scripts/sort_photos.py soda-can=metal newspaper=paper --go` (dry run without `--go`;
copies, the originals stay). The class of each object is decided by the owner with the sorting guide of the teacher; an object that is not named is
left alone. Then `/usr/bin/python3 scripts/check_no_people.py data/raw` and `python3 scripts/split_dataset.py --dry-run`.

