# Request for Gemini (paste this; attach or paste `slides.md`, `slides.fr.md` and `facts.md`)

Use Gemini in Google Slides ("Help me create a presentation") or the Gemini app. If it cannot read attachments, paste the **text of the three files** after the request, one under the other, each with its file name as a title.
Do **not** give it `qa.md`, `.env`, any photo, any model file or the CRAB agreement. Run the request **twice** if it can only make one deck at a time: once for English, once for French.

---

You are helping a BTS student (Applied AI, Luxembourg) build the slides for a **5-minute** live demo of a school project: a PiDog robot dog that looks at a piece of
rubbish, names its kind with a probability, and, if it is sure enough, turns its head to the right bin, says the bin's name and wags its tail; if not sure it tilts
its head and says so. A web page shows the video, the decision and a log, and lets a human correct a wrong answer. The teacher grades the spec-driven process,
the data and the classifier, the working application, and the clarity of the demo and the honesty about the limits.

Create **two Google Slides decks**: "PiDog demo (EN)" from the text of `slides.md`, and "PiDog demo (FR)" from the text of `slides.fr.md`. Same 8 slides, same numbers, same layout in both.
Put each slide's speaker notes in the speaker-notes field. `facts.md` is the **only** source of numbers.

Rules:
1. Use only numbers that are in `facts.md`. Where a number is marked TO UPDATE, or is missing, write `[TO FILL]` (French: `[À REMPLIR]`). Never guess, round or invent a figure.
2. Keep the honest-limits slide; do not make the results sound better than they are.
3. The last slide carries, **exactly in English in both decks**: "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."
   In the French deck add the French translation in smaller type under it, as in `slides.fr.md`.
4. **Generate no image at all**: no picture of people, of waste, of a robot dog, of a logo, no stock photo. Use shapes, simple diagrams, tables and big numbers only.
   Leave a labelled empty frame `[SCREENSHOT OF THE PAGE]` (French: `[CAPTURE DE LA PAGE]`) where a screenshot goes.
5. At most 8 slides, at most 35 words of body text per slide, type of at least 24 pt, high contrast, one simple theme, the same in both decks.
6. Write nothing about keys, passwords, network addresses, accounts or school servers.
7. The dog's legs do not move (a servo was damaged); say so on the limits slide as in the plan.

Then give me: (a) the links of the two decks, (b) for each deck a table "number on the slide -> line of `facts.md`", (c) a list of every placeholder left.
