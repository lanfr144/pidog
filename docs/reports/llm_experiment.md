# LLM experiment: school model school-fast - 2026-12-17

Photos: 56.

Accuracy: **0.929**. Share of "not sure" answers: 0.143 (among the photos of bin classes: 0.000).

| class | photos | precision | recall | specificity | F1 |
|---|---|---|---|---|---|
| paper | 9 | 0.900 | 1.000 | 0.979 | 0.947 |
| cardboard | 10 | 1.000 | 0.900 | 1.000 | 0.947 |
| glass | 10 | 0.909 | 1.000 | 0.978 | 0.952 |
| plastic | 9 | 0.800 | 0.889 | 0.957 | 0.842 |
| metal | 8 | 1.000 | 1.000 | 1.000 | 1.000 |
| inconnu | 10 | 1.000 | 0.800 | 1.000 | 0.889 |

Confusion matrix (rows = true class, columns = answer):

| true \ answer | paper | cardboard | glass | plastic | metal | inconnu |
|---|---|---|---|---|---|---|
| paper | 9 | 0 | 0 | 0 | 0 | 0 |
| cardboard | 1 | 9 | 0 | 0 | 0 | 0 |
| glass | 0 | 0 | 10 | 0 | 0 | 0 |
| plastic | 0 | 0 | 1 | 8 | 0 | 0 |
| metal | 0 | 0 | 0 | 0 | 8 | 0 |
| inconnu | 0 | 0 | 0 | 2 | 0 | 8 |

Photos sent: 60; answered: 56; failed calls: 4; answers with no class: 0.

## Same photos, local model (limit 0.80)

Accuracy: **0.167**; share of "not sure": 1.000.

## Comparison

| | accuracy |
|---|---|
| school model school-fast | 0.929 |
| local MobileNetV3-Small | 0.167 |
