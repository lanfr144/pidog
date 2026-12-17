# LLM experiment: school model school-general - 2026-12-17

Photos: 18.

Accuracy: **1.000**. Share of "not sure" answers: 0.222 (among the photos of bin classes: 0.000).

| class | photos | precision | recall | specificity | F1 |
|---|---|---|---|---|---|
| paper | 3 | 1.000 | 1.000 | 1.000 | 1.000 |
| cardboard | 1 | 1.000 | 1.000 | 1.000 | 1.000 |
| glass | 4 | 1.000 | 1.000 | 1.000 | 1.000 |
| plastic | 2 | 1.000 | 1.000 | 1.000 | 1.000 |
| metal | 4 | 1.000 | 1.000 | 1.000 | 1.000 |
| inconnu | 4 | 1.000 | 1.000 | 1.000 | 1.000 |

Confusion matrix (rows = true class, columns = answer):

| true \ answer | paper | cardboard | glass | plastic | metal | inconnu |
|---|---|---|---|---|---|---|
| paper | 3 | 0 | 0 | 0 | 0 | 0 |
| cardboard | 0 | 1 | 0 | 0 | 0 | 0 |
| glass | 0 | 0 | 4 | 0 | 0 | 0 |
| plastic | 0 | 0 | 0 | 2 | 0 | 0 |
| metal | 0 | 0 | 0 | 0 | 4 | 0 |
| inconnu | 0 | 0 | 0 | 0 | 0 | 4 |

Photos sent: 60; answered: 18; failed calls: 42; answers with no class: 0.

## Same photos, local model (limit 0.80)

Accuracy: **0.167**; share of "not sure": 1.000.

## Comparison

| | accuracy |
|---|---|
| school model school-general | 1.000 |
| local MobileNetV3-Small | 0.167 |
