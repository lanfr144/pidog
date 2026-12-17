# LLM experiment: school model school-fast - 2026-12-17

Photos: 59.

Accuracy: **0.915**. Share of "not sure" answers: 0.136 (among the photos of bin classes: 0.000).

| class | photos | precision | recall | specificity | F1 |
|---|---|---|---|---|---|
| paper | 10 | 0.900 | 0.900 | 0.980 | 0.900 |
| cardboard | 10 | 0.900 | 0.900 | 0.980 | 0.900 |
| glass | 10 | 0.909 | 1.000 | 0.980 | 0.952 |
| plastic | 10 | 0.818 | 0.900 | 0.959 | 0.857 |
| metal | 10 | 1.000 | 0.900 | 1.000 | 0.947 |
| inconnu | 9 | 1.000 | 0.889 | 1.000 | 0.941 |

Confusion matrix (rows = true class, columns = answer):

| true \ answer | paper | cardboard | glass | plastic | metal | inconnu |
|---|---|---|---|---|---|---|
| paper | 9 | 1 | 0 | 0 | 0 | 0 |
| cardboard | 1 | 9 | 0 | 0 | 0 | 0 |
| glass | 0 | 0 | 10 | 0 | 0 | 0 |
| plastic | 0 | 0 | 1 | 9 | 0 | 0 |
| metal | 0 | 0 | 0 | 1 | 9 | 0 |
| inconnu | 0 | 0 | 0 | 1 | 0 | 8 |

Photos chosen: 60; answered: 59; without answer: 1; answers with no class: 0.

## Same photos, local model (limit 0.80)

Accuracy: **0.153**; share of "not sure": 1.000.

## Comparison

| | accuracy |
|---|---|
| school model school-fast | 0.915 |
| local MobileNetV3-Small | 0.153 |
