# Presentation kit (demo day, Thursday 2027-01-07, 5 minutes)

Markdown files to give to an AI that builds the slides. The Student Guide asks for: a live demo on items the dog has never seen, then
**1 minute** on how the classifier was trained and what would be improved, then a comparison of the two students' accuracy results.
The demo itself is live: the slides only cover the parts around it.

| File | What it is | Give it to the AI? |
|---|---|---|
| `prompt_claude.md` | the request for Claude: two .pptx decks (English and French) | yes, paste the part under the line |
| `prompt_gemini.md` | the same request for Gemini / Google Slides | yes, paste the part under the line |
| `slides.md` | the slide-by-slide plan, English, with times, on-slide text and speaker notes | yes, attach it |
| `slides.fr.md` | the same plan in French | yes, attach it |
| `facts.md` | every number with its source and its status (measured, to update) | yes, attach it |
| `qa.md` | likely questions of the teacher and where the answer is | no: for you, to rehearse |

## Which AI?

Use **one** and keep the other as a second reader.

- **First choice: Claude**, in a chat where the project is already known (or a new chat with these four files). It follows a long list of rules
  (honest limits, the acknowledgement sentence, no invented numbers) and can hand back a ready deck file (a `.pptx`) or a deck page that you can edit.
- **Second choice: Gemini in Google Slides**, if you want to edit the deck in Google Slides afterwards or want a nicer theme. Paste `prompt_gemini.md`
  and attach (or paste) the same files. Ask it **not** to generate pictures of objects or people (the Student Guide says generated images do not replace your own photos).
- Nobody has measured which one makes the better deck; this is a practical choice, not a ranking. Whichever you use, read every number against `facts.md`
  before the demo: an AI can round or invent a figure.

## Rules for what you give to an AI (CRAB agreement and project rules)

1. **No photo of CRAB** (no crop, no contact sheet), no CRAB file, no model trained on CRAB photos. Numbers about them may be written; the images may not be shown
   unless CRAB agreed by e-mail for that image.
2. The acknowledgement sentence must be on a slide (in English in both decks) and said once: *"Part of the image data used in this work was provided by CRAB Traceability Systems S.à r.l., Luxembourg."*
3. **No `.env`, no key, no token, no address of the school network or of the dog, no password.** `facts.md` and `slides.md` contain none: keep it so.
4. **No person** in any picture (objects only). Screenshots of the page are made on the day with your own objects.
5. Public datasets are credited: RealWaste (CC BY 4.0, Single et al., UCI) and TrashNet (MIT, Gary Thung and Mindy Yang). Their photos are not shown on slides.
6. Photos taken by you with the phone or by the dog camera may be shown if they show an object only.

## Steps

1. Update `facts.md` after the dog tests of 2027-01-04 and 2027-01-05 (the lines marked **TO UPDATE**), and fill in the comparison with the other student.
2. Paste the request of the AI you chose (`prompt_claude.md` or `prompt_gemini.md`), attach `slides.md`, `slides.fr.md` and `facts.md`. Both requests ask for an English deck and a French deck.
3. Read the result against `facts.md` and `qa.md`; remove anything that is not true or not yet measured.
4. Rehearse twice with the timer (`docs/demo.md`, step H). The deck has no video: the live demo is the dog, the fallback is the page in simulation
   (`CAMERA=folder GESTURE=sim`, `docs/manual-use.md`).
