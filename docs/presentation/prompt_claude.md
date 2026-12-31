# Request for Claude (paste this, then attach `slides.md`, `slides.fr.md` and `facts.md`)

Use a new chat (or the project chat). Attach the three files. Do **not** attach `qa.md`, `.env`, any photo, any model file or the CRAB agreement.

---

You are helping a BTS student (Applied AI, Luxembourg) build the slides for a **5-minute** live demo of a school project: a PiDog robot dog that looks at a piece of
rubbish, names its kind with a probability, and, if it is sure enough, turns its head to the right bin, says the bin's name and wags its tail; if not sure it tilts
its head and says so. A web page shows the video, the decision and a log, and lets a human correct a wrong answer. The teacher grades the spec-driven process,
the data and the classifier, the working application, and the clarity of the demo and the honesty about the limits.

**Deliver two decks as editable PowerPoint files (.pptx): `PiDog_demo_EN.pptx` and `PiDog_demo_FR.pptx`.** Build the English deck from `slides.md` and the French deck from
`slides.fr.md`. Both decks have the same 8 slides, the same numbers and the same layout. Put the speaker notes of each slide into the notes field of that slide.
`facts.md` is the **only** source of numbers.

Hard rules (both decks):
1. Use only numbers that are in `facts.md`. Where a number is marked TO UPDATE, or is missing, write the placeholder `[TO FILL]` (French deck: `[À REMPLIR]`). Never guess, round up or invent.
2. Keep the honest-limits slide. Do not make the results sound better than they are: the model is weak on the dog's own camera, and the slides say so.
3. The last slide carries, **exactly in English in both decks**: "Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."
   In the French deck add the French translation in smaller type under it, as written in `slides.fr.md`.
4. Do **not** generate or insert pictures of people, of the company's data, of waste photos from public datasets, or logos. Use diagrams, tables, big numbers and short text.
   Leave a clearly marked empty frame `[SCREENSHOT OF THE PAGE]` (French deck: `[CAPTURE DE LA PAGE]`) where a screenshot goes.
5. At most 8 slides, at most 35 words of body text per slide, a table or a diagram where it helps, type of at least 24 pt, high contrast, one simple theme, the same on both decks.
6. Write nothing about keys, passwords, network addresses or school servers. Do not mention the name of any private address or account.
7. The legs of the dog do not move (a servo was damaged); say it on the limits slide as in the plan.

Before building, reply with a short list of anything in the files that is unclear or contradictory, but still build the decks (leave the placeholder where you are unsure).

When done, give me: (a) the two files, (b) for each deck a table "number on the slide -> line of `facts.md`", so that I can check every figure, (c) a list of every placeholder left.
