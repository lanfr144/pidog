# Slide plan - 5 minutes

Total: 5:00. The live demo is the dog; slides 1, 2 and 8 are short. **Slide 3 is the live demo marker.**
Fallback if the dog fails: the same page on the PC in simulation (`CAMERA=folder GESTURE=sim`), then the video of a good pass. Say so in one sentence, do not apologise.

| # | Time | Slide | Purpose |
|---|---|---|---|
| 1 | 0:00-0:15 | Title and goal | what it does in one sentence |
| 2 | 0:15-0:40 | How it works | three layers: camera, classifier, gesture |
| 3 | 0:40-3:10 | **LIVE DEMO** | items the dog has never seen; "not sure"; a correction in the page |
| 4 | 3:10-3:40 | Training | data, model, honest test |
| 5 | 3:40-4:00 | Results | the numbers, public photos against the dog camera |
| 6 | 4:00-4:20 | What I would improve | the weak point and the next steps |
| 7 | 4:20-4:45 | Comparison | with the other student and with the school LLM |
| 8 | 4:45-5:00 | Limits and thanks | honest limits, the acknowledgement sentence, questions |

## 1. Title and goal (0:00-0:15)
On the slide:
- Title: **PiDog Recycling Helper**
- Subtitle: a robot dog that points to the right recycling bin
- Name, course (Applied AI, ADOAI2), date 2027-01-07
Notes: "A camera looks at one piece of rubbish. A classifier says what it is and how sure it is. If it is sure enough, the dog turns its head to the bin, says its name and wags its tail. Now, live."

## 2. How it works (0:15-0:40)
On the slide: a diagram of three boxes in a row, **Camera** -> **Classifier** -> **Gesture**, with under each its two versions:
- Camera: dog camera / webcam / folder of photos
- Classifier: ONNX model, picture in, class and probability out
- Gesture: dog (head, voice, tail) / simulation `[SIM]`
Below: "If p >= limit: head to the bin, voice, tail. Else: head tilt, 'not sure'." and the three bins: blue (paper, cardboard), white (glass), yellow (plastic, metal).
Notes: "Each layer has a real and a simulated version, chosen by one setting, so the same code runs on my laptop and on the dog. A small web page shows the video, the decision and a log, and lets me correct a wrong answer."

## 3. LIVE DEMO (0:40-3:10)
On the slide: just the words **LIVE DEMO** and, small, `[SCREENSHOT OF THE PAGE]` as backup.
Script (`docs/demo.md`):
1. 0:40 the teacher's items, one by one: the dog says the bin; read the label and the percentage on the page.
2. 2:00 an unclear item: below the limit the dog tilts its head and says it is not sure; correct it in the page, the photo goes to `data/corrections/`.
3. 2:45 `Esc` or the reset button: head and tail back to the centre.
Notes: say what the page shows before each item ("paper, 96 %"), and say it out loud when the dog is wrong or unsure: that is part of the demo.

## 4. Training (3:10-3:40)
On the slide:
- Data: public photos (RealWaste, TrashNet) + my own photos + photos of a sorting company (numbers only; never shown)
- Model in the demo: **[TO FILL: with or without the company's photos]**
- Model: MobileNetV3-Small (ImageNet), fine-tuned, exported to ONNX: 6 ms per photo on the Pi
- Test: photos the model never saw, split **by object**, not by photo
- 5 classes + "not sure" (`inconnu`), limit 0.80
Notes: "I trained on the laptop, because the dog has no PyTorch. The test set is kept aside and split by object, so the model never sees another photo of an object it is tested on."

## 5. Results (3:40-4:00)
On the slide: a table with two rows and a big number each (see `facts.md`, section 1):
- Public photos: accuracy, share of "not sure", accuracy of the sure answers
- Photos of the dog's own camera: the same three numbers, **[TO UPDATE after 2027-01-05]**
Notes: "On clean public photos it works. On the camera of the dog it is much weaker, because the photos do not look alike: angle, light, blur. I report both."

## 6. What I would improve (4:00-4:20)
On the slide (3 lines):
- More photos from the dog's own camera, at its height, with varied objects
- A limit per class, chosen on those photos
- Compare other algorithms on the same photos (result in `facts.md`, section 3)
Notes: "The weak point is the gap between public photos and the dog's camera. More own photos is the first thing I would do."

## 7. Comparison (4:20-4:45)
On the slide: a table, one row per classifier, one column for the accuracy on the same test photos: my model, the other student's model **[TO FILL]**, the school LLM (`school-fast`, `school-general`) **[TO UPDATE]**.
Notes: "The Student Guide asks to compare the two accuracies and explain the difference. [Explain: data, model, camera, limit.] I also asked the school model to sort the same photos; it is a big model, so it is a ceiling, not a competitor."

## 8. Limits and thanks (4:45-5:00)
On the slide:
- Honest limits: the legs do not move (a servo was damaged: head, tail and voice only); one object at a time on a plain background about 35 cm away; weak on objects unlike the training photos; bin angles calibrated on the day
- Last line, exactly: "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."
- Public data: RealWaste (CC BY 4.0), TrashNet (MIT)
- Questions
Notes: say the acknowledgement sentence out loud once. "The README lets someone else run the project and lists what does not work."
