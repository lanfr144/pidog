#!/usr/bin/env python3
"""Does the school text-to-speech give WAV, MP3 or both? Decides VOICE_AUDIO_FORMAT.

    python3 scripts/check_tts.py                # asks the server for a sentence in wav and in mp3
    python3 scripts/check_tts.py --out ~/voice  # keep the files (default: $DATA_DIR/voice_test, else a temporary folder)
    python3 scripts/check_tts.py --text "Bac blanc, Verre" --voice female-french

For each format the answer must really be an audio file of that format (header checked), not an error text.
Result: the format to write in .env (WAV preferred: aplay exists on every Raspberry Pi OS). Then listen to the files on the PC.
The key is never printed. Exit 0 = at least one format works, 1 = none.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def looks_like(fmt: str, data: bytes) -> bool:
    if fmt == "wav":
        return data[:4] == b"RIFF" and data[8:12] == b"WAVE"
    if fmt == "mp3":
        return data[:3] == b"ID3" or (len(data) > 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0)
    return False


def fix_wav_header(data: bytes) -> bytes:
    """The school TTS streams its WAV: the RIFF and data sizes are 0xFFFFFFFF / 0x7FFFFFFF. aplay and sox accept that, the Windows player and
    many tools do not. Return the same audio with the two sizes set to the real ones (data of another kind is returned unchanged)."""
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return data
    pos, size = 12, len(data)
    while pos + 8 <= size:
        cid, clen = data[pos:pos + 4], int.from_bytes(data[pos + 4:pos + 8], "little")
        if cid == b"data":
            real = size - (pos + 8)
            if clen == real and int.from_bytes(data[4:8], "little") == size - 8:
                return data
            out = bytearray(data)
            out[4:8] = (size - 8).to_bytes(4, "little")
            out[pos + 4:pos + 8] = real.to_bytes(4, "little")
            return bytes(out)
        pos += 8 + clen + (clen & 1)
    return data


def normalize_wav(data: bytes, peak: float = 0.95) -> bytes:
    """Make a 16-bit PCM WAV louder: gain so that its loudest sample reaches `peak` of full scale (never lower than 1). The school voice peaks
    at 0.3-0.6, which is quiet on the small speaker of the dog. Other data, or a file already loud enough, is returned unchanged."""
    import array
    import sys
    if len(data) < 44 or data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return data
    fmt = data.find(b"fmt ")
    dat = data.find(b"data")
    if fmt < 0 or dat < 0 or int.from_bytes(data[fmt + 8:fmt + 10], "little") != 1 or int.from_bytes(data[fmt + 22:fmt + 24], "little") != 16:
        return data
    body = array.array("h")
    raw = data[dat + 8:]
    raw = raw[:len(raw) - (len(raw) % 2)]
    body.frombytes(raw)
    if sys.byteorder == "big":
        body.byteswap()
    top = max((abs(x) for x in body), default=0)
    if top == 0 or top >= 0.93 * 32767 * peak / 0.95:
        return data
    gain = peak * 32767 / top
    out = array.array("h", (max(-32768, min(32767, int(round(x * gain)))) for x in body))
    if sys.byteorder == "big":
        out.byteswap()
    return data[:dat + 8] + out.tobytes() + data[dat + 8 + len(raw):]


def request(base: str, key: str, model: str, voice: str, text: str, fmt: str):
    body = json.dumps({"model": model, "voice": voice, "input": text, "response_format": fmt}).encode()
    req = urllib.request.Request(base.rstrip("/") + "/audio/speech", data=body, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, resp.read(), ""
    except urllib.error.HTTPError as exc:
        return exc.code, b"", exc.read()[:200].decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, TimeoutError) as exc:
        return 0, b"", str(getattr(exc, "reason", exc)).replace(key, "***")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="folder for the test files")
    ap.add_argument("--text", default="Bac bleu, Papier-carton")
    ap.add_argument("--voice")
    a = ap.parse_args(argv)
    import infra_guard
    env = dict(infra_guard.read_env(ROOT / ".env"))
    env.update({k: v for k, v in os.environ.items() if v != "" or k not in env})
    base, key = env.get("SCHOOL_BASE_URL", ""), env.get("SCHOOL_API_KEY", "")
    if not base or not key:
        print("SCHOOL_BASE_URL or SCHOOL_API_KEY is not set in .env: stop.")
        return 1
    model = env.get("AI_MODEL_TTS") or "school-tts"
    voice = a.voice or env.get("AI_TTS_VOICE") or "male-french"
    data_dir = (env.get("DATA_DIR") or "").strip()
    out = Path(a.out).expanduser() if a.out else (Path(data_dir).expanduser() / "voice_test" if data_dir else Path(tempfile.mkdtemp(prefix="voice_test_")))
    out.mkdir(parents=True, exist_ok=True)
    ok = []
    print(f"TTS check: model {model}, voice {voice}, text {a.text!r}")
    for fmt in ("wav", "mp3"):
        status, data, err = request(base, key, model, voice, a.text, fmt)
        if status == 200 and looks_like(fmt, data):
            path = out / f"test.{fmt}"
            path.write_bytes(data)
            ok.append(fmt)
            print(f"  {fmt}: OK    {len(data)} bytes -> {path}")
        elif status == 200:
            print(f"  {fmt}: FAIL  the answer is not a real {fmt} file (first bytes {data[:8]!r}): the server ignores the format")
        else:
            print(f"  {fmt}: FAIL  " + (f"HTTP {status} {err}".strip() if status else f"not reachable: {err}"))
    if not ok:
        print("\nNo format works. Outside the school network? (python3 scripts/check_llm.py says it.)")
        return 1
    best = "wav" if "wav" in ok else ok[0]
    print(f"\nWrite in .env:  VOICE_AUDIO_FORMAT={best}")
    print("On the dog the player must exist: aplay for wav, mpg123 for mp3 (scripts/monday.sh dog checks both).")
    print("Listen to the files on the PC and tell if the voice and the pronunciation are good.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
