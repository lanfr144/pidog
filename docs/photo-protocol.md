# Photo protocol (TG-53)

Goal: training data and a test set the model never saw, taken like the demo. Objects only, never people.

## Set-up
- Plain, light, matt background (a sheet of white or grey paper); no pattern, no shadow of a person.
- Same light as the demo room; take some photos with another light on purpose (lamp on and off).
- Camera at the height and distance of the dog's camera (to measure: about 30-40 cm from the object, dog sitting).
- One object at a time. No hand in the picture if it can be avoided. No faces, no screens showing people, no readable names or addresses on labels.

## What to photograph
- The active labels of `.env` (default 3: `paper_cardboard`, `glass`, `pmc`; `python3 scripts/check_prereqs.py` lists them).
- About 50 photos per label (more for a very varied category). Count different OBJECTS, not only angles: at least 10 objects per label, 3 to 5 photos each (different side, rotation, position).
- Ambiguous objects (greasy pizza box, drink carton, dirty paper): label them by the bin they belong to in the sorting guide the teacher gives; if you cannot decide, do not photograph them. The dog only reports a bin and a probability, so no further rule is needed.
- The test set (`test_photos/`) is made only of your own webcam photos. Photos from the sorting company (`data/raw_external/`, with their licence text) are extra training data, like RealWaste and TrashNet (`scripts/fetch_datasets.py`, prefixes `rw-`, `tn-`). Own photos get the prefix `own-` in the object name if they ever mix with those.

## File names
`data/raw/<label>/<label>_<object>_<nnn>.jpg` - for example `vert_bottle-green_003.jpg`. Resolution 640x480 or more, JPEG.
The `<object>` part is how the split knows two photos show the same object.

## After the session
1. `python3 scripts/check_no_people.py data/raw`, then look at every flagged photo and at a contact sheet of the others (TG-56).
2. `python3 scripts/split_dataset.py` -> `data/train/<label>/`, `test_photos/<label>/` (the test set, about a fifth, never trained on) and `data/split.json` with the count per label (TG-55). It is repeatable (`--seed`).
3. Commit `data/split.json` only; photos stay out of Git (`.gitignore`).
