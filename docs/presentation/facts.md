# Facts for the slides (the only source of numbers)

Status date: 2026-12-31. A line marked **TO UPDATE** changes after the dog tests of 2027-01-04/05 and the second training: update it before giving this file to an AI.
Sources are files of the repository. Nothing here was measured on the dog moving: the dog is at the school until 2027-01-04.

## 1. The classifier (source: README "Test report", `docs/reports/model_comparison.md`)
| Item | Value | Status |
|---|---|---|
| Model | MobileNetV3-Small pre-trained on ImageNet, fine-tuned, ONNX | final unless the second model is better |
| Classes | paper, cardboard, glass, plastic, metal, plus `inconnu` (not sure) | fixed |
| Bins | blue = paper + cardboard; white = glass; yellow = plastic + metal | fixed |
| Speed on the Pi | 6 ms per photo | measured |
| Confidence limit | 0.80 (a limit per class is planned) | **TO UPDATE** |
| Public photos (validation, 1456 photos) | accuracy 0.840; "not sure" 0.392; accuracy of the sure answers 0.980 | measured, old model |
| Dog camera (46 photos, few objects) | accuracy 0.217; "not sure" 0.674; accuracy of the sure answers 0.667 | measured, old model, **TO UPDATE** |
| Probability calibration | temperature 0.78; calibration error 0.040 -> 0.008 | measured; limits from it not adopted |

## 2. Data
| Item | Value | Status |
|---|---|---|
| Public sets | RealWaste (4752 photos, CC BY 4.0), TrashNet (2527 photos, MIT) | fixed |
| Own photos | dog camera: 46 photos so far; phone photos at the dog's height: **TO UPDATE** (target 50 per class) | **TO UPDATE** |
| Test split | by object, about one fifth kept aside, never trained on | fixed |
| Sorting company (CRAB) | photos used for training under an agreement (reported signed, signed copy not yet seen); **never shown**; a model trained with them may run on the dog and in the demo but never leaves the school (owner, 2026-12-31) | **TO UPDATE**: which model runs in the demo (with or without CRAB) |
| Second company (about 2000 photos) | not received; terms awaited; same handling as CRAB until written down | **TO UPDATE** |

## 3. Other algorithms (source: `docs/reports/algo_comparison.md`)
First signal on public TrashNet photos only (515 held-out photos; the classic methods had fewer training photos than the real model, which is a handicap for them):
| Candidate | best guess accuracy |
|---|---|
| fine-tuned MobileNetV3-Small (the project's model) | 0.924 |
| classic features (colour, HOG) + SVM | 0.682 |
| frozen CNN + SVM | **TO UPDATE** (needs torch, run on the PC) |
The run on all public photos and on the dog photos is **TO UPDATE** (`./scripts/monday.sh algos`).

## 4. School LLM (source: `docs/reports/llm_experiment*.md`)
| Item | Value | Status |
|---|---|---|
| school-fast on 59 public photos | accuracy 0.915 (one photo without answer) | measured 2026-12-17 on public photos; to redo |
| school-general | series to redo (the first run answered 16 of 60 photos) | **TO UPDATE** (`./scripts/monday.sh llm`) |
| Same series on the dog photos | **TO UPDATE** | **TO UPDATE** |

## 5. Comparison with the other student
| Item | Value |
|---|---|
| Other student's accuracy on the same test photos | **[TO FILL]** |
| Why the difference (data, model, camera, limit) | **[TO FILL]** |
Method to agree with the other student before the demo: the same test photos for both models.

## 6. The application and the process
| Item | Value | Source |
|---|---|---|
| Unit tests | 269 + the new ones, all pass on the PC without the dog | `docs/validation.md` |
| Spec-driven | specs approved by the teacher before the code (spec v2.6 accepted, 3.5/4); spec changes before code changes | `specs/spec.md` section 16 |
| Legs | never move (one leg servo damaged, repaired later, not used); head, tail, voice, camera only | `specs/spec.md` section 11 |
| Safety | speed at most 60, head yaw -35..35, pitch -20..20, owner next to the dog, dog lying down at the end of a turn | `specs/spec.md` section 11 |
| Page | video, decision with the percentage, head drawing, log, correction of a wrong answer (the photo goes to the training data), reset | `docs/manual-use.md` |
| Acknowledgement sentence | "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg." | the agreement |
