#!/usr/bin/env python3
"""Experiment of the report (TG-94, TG-95): ask the school vision model to sort the same photos as the local classifier.

    python3 scripts/llm_classify.py --csv models/validation.csv --limit 10     # 10 photos per class from the provisional validation (public photos)
    python3 scripts/llm_classify.py --folder test_photos --limit 20           # the real test photos (own photos of the dog), later
    python3 scripts/llm_classify.py --csv models/validation.csv --dry-run      # list what would be sent, call nothing
    python3 scripts/llm_classify.py ... --model school-general --provider school

The photo is shrunk (512 px, JPEG) and sent with a short instruction; the answer must be ONE word among the classes of models/classes.json
(`inconnu` = none of them). An answer that contains no class counts as `inconnu` and is counted as "unparsed". When models/recycling.onnx
exists the local model is run on the same photos and both accuracies are written side by side in docs/reports/llm_experiment.md.
Every answer is kept in <data-dir>/llm/answers_<provider>_<model>.csv (outside Git). A second run asks ONLY the photos without an answer yet
(failed calls: the school server drops some), and `--replay` rebuilds the report from the kept answers without any server, e.g. with a
better local model later. Default provider: the school server (the school server is the only one allowed on demo day; the external LLM is allowed for tests, and
this experiment is a test). Keys are never printed. Exit 0 = done, 1 = more than a third of the calls failed, 2 = something to fix first.
"""
from __future__ import annotations

import argparse
import base64
import io
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import check_llm  # noqa: E402
import evaluate  # noqa: E402
from pidog_recycling import dataset, metrics  # noqa: E402

PROMPT = ("You sort waste for recycling. The picture shows ONE object. Answer with exactly one word, the class of the object, "
          "chosen from: {classes}. Use 'inconnu' when the object is none of the others (food, textile, plants, mixed trash) or when "
          "you are not sure. No other text.")


def parse_answer(text, classes, unsure="inconnu"):
    """(class, parsed): the class named first in the answer; no class named = unsure and parsed False."""
    low = (text or "").lower()
    best = None
    for c in classes:
        m = re.search(rf"(?<![a-zà-ÿ]){re.escape(c.lower())}(?![a-zà-ÿ])", low)
        if m and (best is None or m.start() < best[0]):
            best = (m.start(), c)
    return (best[1], True) if best else (unsure, False)


def picture_block(path, style):
    from PIL import Image
    img = Image.open(path).convert("RGB")
    img.thumbnail((512, 512))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode()
    if style == "anthropic":
        return {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": b64}}
    return {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + b64}}


RETRY = (0, 429, 500, 502, 503, 504)


def ask(path, classes, base, key, model, style, call, tokens, sleep=time.sleep):
    chat = "/messages" if style == "anthropic" else "/chat/completions"
    payload = {"model": model, "max_tokens": tokens, "messages": [{"role": "user", "content": [
        {"type": "text", "text": PROMPT.format(classes=", ".join(classes))}, picture_block(path, style)]}]}
    for attempt in range(5):
        status, data, err = call(base, chat, key, payload, style=style)
        text = check_llm.answer_text(data) if status == 200 else ""
        if status == 200 and text.strip():
            break
        if status == 200 or status not in RETRY:
            break
        sleep(3 * (attempt + 1))
    return text, status, err


def load_answers(path):
    import csv
    if not Path(path).is_file():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["path"]: (r["true"], r["answer"], r["parsed"] == "1") for r in csv.DictReader(f)}


def save_answers(path, rows):
    import csv
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["path", "true", "answer", "parsed"])
        for p, (t, a, ok) in rows.items():
            w.writerow([p, t, a, "1" if ok else "0"])


def main(argv=None, call=check_llm.call, sleep=time.sleep):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--folder")
    ap.add_argument("--csv")
    ap.add_argument("--data-dir", default=os.environ.get("DATA_DIR", "~/pidog_data"))
    ap.add_argument("--limit", type=int, default=10, help="photos per class (0 = all)")
    ap.add_argument("--provider", choices=["school", "external"], default="school")
    ap.add_argument("--model", help="default AI_MODEL_FAST (school) or EXTERNAL_LLM_MODEL_FAST")
    ap.add_argument("--classes", default=str(ROOT / "models" / "classes.json"))
    ap.add_argument("--onnx", default=str(ROOT / "models" / "recycling.onnx"))
    ap.add_argument("--out", default=str(ROOT / "docs" / "reports" / "llm_experiment.md"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--tokens", type=int, help="max answer tokens (default 300 for the fast model, 2000 for the others: a model that thinks first returns an empty answer when 300 are used up by the thinking)")
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between two photos (the school server limits the rate)")
    ap.add_argument("--replay", action="store_true", help="no server: rebuild the report from the kept answers of this provider and model")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if bool(a.folder) == bool(a.csv):
        print("STOP: give exactly one of --folder or --csv", file=sys.stderr)
        return 2
    import json
    if not Path(a.classes).is_file():
        print(f"STOP: {a.classes} not found. Train first: scripts/train.py", file=sys.stderr)
        return 2
    classes = json.loads(Path(a.classes).read_text(encoding="utf-8"))["classes"]
    if a.folder:
        items, _ = evaluate.items_from_folder(a.folder, classes)
    else:
        items = evaluate.items_from_csv(a.csv, a.data_dir)
    items = [(str(p), c) for p, c in items if Path(p).is_file()]
    items = dataset.cap_per_class(items, a.limit, a.seed)
    if not items:
        print("STOP: no photos found.", file=sys.stderr)
        return 2
    print(f"{len(items)} photos: {dataset.count(items)}")
    env = check_llm.load_env()
    if a.provider == "school":
        base, key = env.get("SCHOOL_BASE_URL", ""), env.get("SCHOOL_API_KEY", "")
        model, style = a.model or env.get("AI_MODEL_FAST") or "school-fast", "openai"
        tokens = a.tokens or (300 if model == (env.get("AI_MODEL_FAST") or "school-fast") else 2000)
    else:
        if (env.get("DEMO") or "0").strip() == "1":
            print("STOP: DEMO=1, no external LLM on demo day.", file=sys.stderr)
            return 2
        base, key = env.get("EXTERNAL_LLM_BASE_URL", ""), env.get("EXTERNAL_LLM_API_KEY", "")
        model = a.model or env.get("EXTERNAL_LLM_MODEL_FAST") or ""
        style, tokens = check_llm.api_style(base, env.get("EXTERNAL_LLM_API_STYLE", "")), a.tokens or 300
    answers_file = Path(a.data_dir).expanduser() / "llm" / f"answers_{a.provider}_{re.sub(r'[^A-Za-z0-9._-]', '_', model)}.csv"
    kept = load_answers(answers_file)
    todo = [(p, c) for p, c in items if p not in kept]
    if a.dry_run:
        print(f"[DRY] would ask {a.provider} model {model!r} {len(todo)} times ({len(items) - len(todo)} answers already kept), nothing sent")
        return 0
    if not a.replay:
        if not base or not key or not model:
            print(f"STOP: {a.provider} address, key or model is not set in .env.", file=sys.stderr)
            return 2
    elif todo:
        print(f"replay: {len(todo)} photos have no kept answer and are left out")
    true, pred, unparsed, failed = [], [], 0, 0
    for i, (path, c) in enumerate(items, 1):
        if path in kept:
            t, label, parsed = kept[path]
            unparsed += not parsed
            true.append(t)
            pred.append(label)
            continue
        if a.replay:
            continue
        text, status, err = ask(path, classes, base, key, model, style, call, tokens, sleep)
        if status != 200 or not text.strip():
            failed += 1
            print(f"  {i}/{len(items)} call failed ({check_llm.reason(status, err) or 'no answer, HTTP ' + str(status)})")
            continue
        label, parsed = parse_answer(text, classes)
        unparsed += not parsed
        kept[path] = (c, label, parsed)
        save_answers(answers_file, kept)
        true.append(c)
        pred.append(label)
        print(f"  {i}/{len(items)} true {c:<10} answer {label:<10}" + ("" if parsed else f" (no class in {text.strip()[:30]!r})"))
        sleep(a.delay)
    if not true:
        print("STOP: no answer at all. At school? python3 scripts/check_llm.py says if the server is reachable.", file=sys.stderr)
        return 1
    if failed:
        print(f"\n{failed} photo(s) without answer: run the same command again, only those are asked.")
    res = metrics.summary(true, pred, classes)
    lines = [evaluate.render(res, classes, f"LLM experiment: {a.provider} model {model} - {time.strftime('%Y-%m-%d')}", 0.0, {}).replace(" Limit: 0.00.", ""),
             f"Photos chosen: {len(items)}; answered: {len(true)}; without answer: {len(items) - len(true)}; answers with no class: {unparsed}.", ""]
    local_acc = None
    if Path(a.onnx).is_file():
        default, thresholds = evaluate.thresholds_from_env()
        answered = [(p, c) for (p, c) in items if p in kept]
        lres, _, _ = evaluate.run(evaluate.load_session(a.onnx), answered, classes, default, thresholds)
        local_acc = lres["accuracy"]
        lines += [f"## Same photos, local model (limit {default:.2f})", "", f"Accuracy: **{evaluate.fmt(local_acc)}**; share of \"not sure\": {evaluate.fmt(lres['not_sure_share'])}.", ""]
    lines += ["## Comparison", "", "| | accuracy |", "|---|---|", f"| {a.provider} model {model} | {evaluate.fmt(res['accuracy'])} |"]
    if local_acc is not None:
        lines.append(f"| local MobileNetV3-Small | {evaluate.fmt(local_acc)} |")
    text = "\n".join(lines) + "\n"
    print("\n" + text)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(f"report: {out}")
    return 1 if failed > len(items) / 3 else 0


if __name__ == "__main__":
    sys.exit(main())
