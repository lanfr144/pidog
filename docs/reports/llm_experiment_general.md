# LLM experiment: school model school-general - 2026-12-17

Photos: 16.

Accuracy: **1.000**. Share of "not sure" answers: 0.188 (among the photos of bin classes: 0.000).

| class | photos | precision | recall | specificity | F1 |
|---|---|---|---|---|---|
| paper | 4 | 1.000 | 1.000 | 1.000 | 1.000 |
| cardboard | 2 | 1.000 | 1.000 | 1.000 | 1.000 |
| glass | 3 | 1.000 | 1.000 | 1.000 | 1.000 |
| plastic | 2 | 1.000 | 1.000 | 1.000 | 1.000 |
| metal | 2 | 1.000 | 1.000 | 1.000 | 1.000 |
| inconnu | 3 | 1.000 | 1.000 | 1.000 | 1.000 |

Confusion matrix (rows = true class, columns = answer):

| true \ answer | paper | cardboard | glass | plastic | metal | inconnu |
|---|---|---|---|---|---|---|
| paper | 4 | 0 | 0 | 0 | 0 | 0 |
| cardboard | 0 | 2 | 0 | 0 | 0 | 0 |
| glass | 0 | 0 | 3 | 0 | 0 | 0 |
| plastic | 0 | 0 | 0 | 2 | 0 | 0 |
| metal | 0 | 0 | 0 | 0 | 2 | 0 |
| inconnu | 0 | 0 | 0 | 0 | 0 | 3 |

Photos chosen: 60; answered: 16; without answer: 44; answers with no class: 0.

## Same photos, local model (limit 0.80)

Accuracy: **0.188**; share of "not sure": 1.000.

## Comparison

| | accuracy |
|---|---|
| school model school-general | 1.000 |
| local MobileNetV3-Small | 0.188 |
