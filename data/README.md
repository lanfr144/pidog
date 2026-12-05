# Data (photos are NOT in Git)

```
data/raw/<label>/<label>_<object>_<nnn>.jpg   our own photos (labels: bleu, vert, jaune, noir)
data/raw_external/                            photos from the sorting company (keep their licence text next to them)
data/train/<label>/                           made by scripts/split_dataset.py (copies); the test set goes to test_photos/<label>/
data/split.json                               the only file here that is committed: seed, counts, test objects
```

Rules: objects only, never people (`scripts/check_no_people.py`, then look by eye); the test set uses our own webcam
photos taken like the demo; one physical object is either in train or in test, never both. See docs/photo-protocol.md.
