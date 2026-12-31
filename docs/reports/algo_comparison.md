# Comparison of classifiers

Same photos for every candidate. Limit for the "with limit" columns: 0.80. Training photos: 2012 public + 0 own (weight 5.0) + 0 extra. Numbers only: no photo and no path in this file.

Public sources present on this machine: trashnet (the real model was trained on realwaste and trashnet).

## Test: public validation (held out) (515 photos)

| candidate | best guess | with limit | not sure | sure answers right | wrong bin (of all) | ms per photo here |
|---|---|---|---|---|---|---|
| onnx | 0.924 | 0.808 | 0.216 | 0.973 | 0.021 | 5.6 |
| classic-svm | 0.682 | 0.357 | 0.672 | 0.953 | 0.016 | 6.8 |

Recall per class (the best guess without limit is not used here: this is the decision with the limit):

| candidate | paper | cardboard | glass | plastic | metal | inconnu |
|---|---|---|---|---|---|---|
| onnx | 0.850 | 0.941 | 0.730 | 0.698 | 0.774 | 0.958 |
| classic-svm | 0.449 | 0.518 | 0.180 | 0.267 | 0.204 | 0.958 |

## Not run

- nothing

## What it would take on the dog

- onnx: runs on the dog today (onnxruntime, about 6 ms per photo on the Pi)
- classic-svm: OpenCV features run on the dog; the SVM would have to be exported to numpy (the Pi has no scikit-learn)

Training time of the SVMs (seconds, this machine): classic-svm 25.

## How to read it

- "with limit" is the share of right answers when a "not sure" answer counts as a miss (except for an object that belongs to no bin); "best guess" ignores the limit.
- A candidate is better only if it is better on the photos of the dog camera, not only on the public photos: the public photos come from other cameras.
- "Wrong bin" counts the sure answers that are wrong: this is what a visitor sees as a mistake. "Not sure" is a safe answer that costs a second try.
- The onnx model was trained on public photos of both datasets; if only one dataset is on the machine the SVMs get fewer photos than it did (a handicap for them).
- The decision (which model goes on the dog) is written in the README only after the run on the dog photos.
