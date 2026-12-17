#!/usr/bin/env python3
"""Make the voice files of the dog once, on the PC, with the school text-to-speech (TG-112, TG-113). No key goes to the dog.

    python3 scripts/make_voice.py                  # one file per active bin + "not sure" + "no object", in voice/
    python3 scripts/make_voice.py --dry-run        # show the sentences, call nothing
    python3 scripts/make_voice.py --lang en --out voice_en

Sentences: the speech of each bin (labels of .env BINS, e.g. "Bac bleu, papier et carton"), `unsure` = "Je ne suis pas sûr",
`none` = "Je ne vois pas d'objet". Format = VOICE_AUDIO_FORMAT of .env (wav or mp3), voice = AI_TTS_VOICE. The files are small and are kept in
Git (voice/) so that the demo does not depend on the network. Each file is checked to be a real audio file of its format.
The school WAV is streamed with unfinished sizes in its header: they are corrected when the file is written (`--repair` does it for files already
made, without any network). They are also made louder (peak 0.95): the school voice is quiet on the small speaker. Copy to the dog with `./todo_wsl.sh copy`, play with `python3 dog_say.py --go` or `dog_gesture.py --voice voice/blue.wav --go`.
Exit 0 = all files written, 1 = at least one failed, 2 = a setting is missing.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import check_tts  # noqa: E402
from pidog_recycling import config  # noqa: E402

SENTENCES = {"fr": {"unsure": "Je ne suis pas sûr", "none": "Je ne vois pas d'objet"},
             "en": {"unsure": "I am not sure", "none": "I do not see an object"}}


def sentences(env, lang):
    bins = config.build_bins(env, 35.0, ROOT)
    out = {b.id: b.speech(lang) for b in bins}
    out.update(SENTENCES[lang])
    return out


def repair(folder):
    """Set the real sizes in the header of every .wav of the folder and make it louder (peak at 0.95 of full scale). Returns 0 (or 2 when there is nothing to repair)."""
    files = sorted(Path(folder).glob("*.wav"))
    for f in files:
        data = f.read_bytes()
        fixed = check_tts.normalize_wav(check_tts.fix_wav_header(data))
        if fixed != data:
            f.write_bytes(fixed)
        print(f"  {'repaired' if fixed != data else 'already fine'}: {f.name}")
    if not files:
        print(f"no .wav file in {folder}")
    return 0 if files else 2


def main(argv=None, request=check_tts.request):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lang", choices=["fr", "en"], default="fr")
    ap.add_argument("--out", default=str(ROOT / "voice"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--repair", action="store_true", help="only correct the header of the .wav files already in --out (no network)")
    a = ap.parse_args(argv)
    if a.repair:
        return repair(Path(a.out))
    import infra_guard
    env = dict(infra_guard.read_env(ROOT / ".env"))
    env.update({k: v for k, v in os.environ.items() if v != "" or k not in env})
    fmt = (env.get("VOICE_AUDIO_FORMAT") or "wav").lower()
    todo = sentences(env, a.lang)
    for name, text in todo.items():
        print(f"{name}.{fmt}: {text}")
    if a.dry_run:
        return 0
    base, key = env.get("SCHOOL_BASE_URL", ""), env.get("SCHOOL_API_KEY", "")
    if not base or not key:
        print("SCHOOL_BASE_URL or SCHOOL_API_KEY is not set in .env: stop.")
        return 2
    model, voice = env.get("AI_MODEL_TTS") or "school-tts", env.get("AI_TTS_VOICE") or "male-french"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    bad = 0
    for name, text in todo.items():
        status, data, err = request(base, key, model, voice, text, fmt)
        if status == 200 and check_tts.looks_like(fmt, data):
            (out / f"{name}.{fmt}").write_bytes(check_tts.normalize_wav(check_tts.fix_wav_header(data)) if fmt == "wav" else data)
            print(f"  OK   {name}.{fmt} ({len(data)} bytes)")
        else:
            bad += 1
            if status == 0:
                why = f"not reachable: {err}"
            elif status != 200:
                why = f"HTTP {status} {err}".strip()
            else:
                why = f"the answer is not a real {fmt} file"
            print(f"  FAIL {name}.{fmt}: {why}")
    print(f"files in {out}" if not bad else f"{bad} file(s) failed: at school? python3 scripts/check_llm.py says if the server is reachable.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
