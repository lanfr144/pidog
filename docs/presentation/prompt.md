# Prompt to paste (then attach `slides.md` and `facts.md`)

You are helping a BTS student (Applied AI, Luxembourg) build the slides for a **5-minute** live demo of a school project: a PiDog robot dog that looks at a piece of
rubbish, names its kind with a probability, and, if it is sure enough, turns its head to the right bin, says the bin's name and wags its tail; if not sure it tilts
its head and says so. A web page shows the video, the decision and a log, and lets a human correct a wrong answer. The audience is the teacher, who grades:
the spec-driven process, the data and the classifier, the working application, and the clarity of the demo and the honesty of the limits.

Build the deck from the attached `slides.md` (structure, times, speaker notes) and `facts.md` (the only source of numbers).

Hard rules:
1. **Use only numbers that are in `facts.md`.** If a number is marked TO UPDATE or is missing, put the placeholder `[TO FILL]` on the slide; never guess or round up.
2. Keep the honest limits slide. Do not make the results sound better than they are (the model is weak on the dog's own camera: say it).
3. Put this sentence on the last slide, exactly: "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."
4. Do **not** generate or insert pictures of people, of CRAB data, of waste photos from public datasets, or logos. Use diagrams, tables, big numbers and short text.
   Leave a clearly marked empty frame `[SCREENSHOT OF THE PAGE]` where a screenshot of the web page goes.
5. Maximum 8 slides, at most 35 words of body text per slide, a table or a diagram where it helps. Large readable type (at least 24 pt).
6. Language of the slides: English. Speaker notes: English, short sentences, in the first person.
7. Do not add the legs: the dog's legs do not move (a servo was damaged); say it on the limits slide, as in `slides.md`.

Deliver: (a) the deck as a file I can open and edit (.pptx or Google Slides), (b) the speaker notes per slide with the time budget, (c) a list of every number on the
slides with the line of `facts.md` it comes from, so that I can check it.
