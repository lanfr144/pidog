# Model comparison - 2026-12-27

Limit of the decision rule: 0.80.

## Provisional validation, public photos (clean photos, NOT the test)

1456 photos: cardboard 173, glass 184, inconnu 359, metal 240, paper 219, plastic 281

| model | accuracy | not sure | accuracy of the sure answers | macro F1 |
|---|---|---|---|---|
| old | 0.840 | 0.392 | 0.980 | 0.858 |
| all | 0.834 | 0.398 | 0.981 | 0.854 |

Recall per class:

| model | paper (219) | cardboard (173) | glass (184) | plastic (281) | metal (240) | inconnu (359) |
|---|---|---|---|---|---|---|
| old | 0.836 | 0.855 | 0.755 | 0.762 | 0.762 | 0.992 |
| all | 0.795 | 0.827 | 0.799 | 0.783 | 0.729 | 0.992 |

## CRAB validation crops (plastic and metal only, other kind of photos)

800 photos: metal 400, plastic 400

| model | accuracy | not sure | accuracy of the sure answers | macro F1 |
|---|---|---|---|---|
| old | 0.087 | 0.828 | 0.507 | 0.160 |
| all | 0.868 | 0.085 | 0.948 | 0.906 |

Recall per class:

| model | plastic (400) | metal (400) |
|---|---|---|
| old | 0.085 | 0.090 |
| all | 0.892 | 0.843 |

## Own photos of the dog camera (the real target)

46 photos: cardboard 11, glass 3, metal 6, paper 14, plastic 12

| model | accuracy | not sure | accuracy of the sure answers | macro F1 |
|---|---|---|---|---|
| old | 0.217 | 0.674 | 0.667 | 0.393 |
| all | 0.239 | 0.717 | 0.846 | 0.435 |

Recall per class:

| model | paper (14) | cardboard (11) | glass (3) | plastic (12) | metal (6) |
|---|---|---|---|---|---|
| old | 0.214 | 0.182 | 0.000 | 0.167 | 0.500 |
| all | 0.214 | 0.000 | 0.000 | 0.583 | 0.167 |
