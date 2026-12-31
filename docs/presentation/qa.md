# Likely questions and where the answer is (for you, not for the AI)

| Question | Short answer | Where |
|---|---|---|
| Why MobileNetV3-Small? | small and fast on the Pi CPU (6 ms), pre-trained so a few thousand photos are enough; the Pi has onnxruntime but no PyTorch | `scripts/train.py`, `docs/reports/algo_comparison.md` |
| Did you try other algorithms? | classic features + SVM and a frozen CNN + SVM, on the same photos: [result of the run] | `scripts/compare_algos.py` |
| Why not train on all the photos, test photos included? | then there is no honest measure; the test set must stay unseen. After the choice, a final model could use everything, but its numbers would come from the earlier run | `docs/manual-setup.md` section 4 |
| Is it overfitting? | the model is not tuned on the test photos; the gap between public photos and the dog camera is a domain gap (other camera, light, angle), not overfitting to the test | README "Test report" |
| What is the limit and why 0.80? | below it the dog says "not sure"; lower limits answer more but put more objects in the wrong bin (about 17 % at 0.40 on the first model) | `specs/spec.md` section 7 |
| Where does the head angle come from? | one yaw per bin, calibrated where the bins stand on the day | `docs/day-one.md` D2 |
| What happens when the dog is wrong? | the page lets me correct it; the photo goes to `data/corrections/` and the next training reads it | `docs/manual-use.md` |
| Which line moves a motor? | `scripts/dog_parts.py`, called only by `DogActuator`; no `Pidog()`, the legs are never commanded; tested by `tests/test_no_legs.py` | `docs/demo.md` map |
| Why do the legs not move? | a leg servo was damaged on 2026-12-10; it was repaired later; the guide does not require the legs | `specs/spec.md` section 11 |
| What do you do with the photos of the company? | trained locally under the agreement, never in Git, never shown, never sent to an AI service | `docs/datasets.md` |
| What does not work? | honest limits slide and README | README |
| What would you improve? | more own photos at the dog's height, a limit per class, bins recognised by colour | `docs/presentation/slides.md` slide 6 |
