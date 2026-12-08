#!/usr/bin/env python3
"""Is the LLM reachable? Tests the school server and the external fallback and writes the flag file LLM_STATUS.

The school server sits behind the school firewall: from home it answers nothing. This script says it in one screen:

    python3 scripts/check_llm.py                 # tests school and external, writes LLM_STATUS (school result)
    python3 scripts/check_llm.py --provider school
    python3 scripts/check_llm.py --provider external
    python3 scripts/check_llm.py --no-write      # do not touch LLM_STATUS

For each server: 1. list of models (GET /models)  2. a text question  3. a vision question (a small red square is sent;
the answer must contain "rouge" or "red").  LLM_STATUS = available when the school text question works, else unavailable.
Reads .env itself (no need to source it). Keys are never printed. Exit 0 = the route chosen by LLM_PROVIDER works, 1 = it does not.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import socket
import struct
import sys
import urllib.error
import urllib.request
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
TIMEOUT = 25


def red_square_png(size: int = 32) -> bytes:
    """A small red PNG made with the standard library only."""
    row = b"\x00" + b"\xff\x00\x00" * size
    raw = row * size

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def load_env() -> dict:
    """The environment, completed with the names missing from it that .env defines."""
    import infra_guard
    env = dict(infra_guard.read_env(ROOT / ".env"))
    env.update({k: v for k, v in os.environ.items() if v != "" or k not in env})
    return env


def call(base: str, path: str, key: str, payload: dict | None = None):
    """Return (status, parsed json or None, error text). The key is removed from every error text."""
    req = urllib.request.Request(base.rstrip("/") + path, method="POST" if payload is not None else "GET",
                                 data=json.dumps(payload).encode() if payload is not None else None)
    req.add_header("Content-Type", "application/json")
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read()
            return resp.status, json.loads(body or b"null"), ""
    except urllib.error.HTTPError as exc:
        return exc.code, None, f"HTTP {exc.code}"
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError, ValueError) as exc:
        text = str(getattr(exc, "reason", exc))
        return 0, None, (text.replace(key, "***") if key else text)


def reason(status: int, err: str) -> str:
    if status in (401, 403):
        return "key refused (wrong or expired key)"
    if status == 404:
        return "address answers but the path is wrong (does the address end with /v1 ?)"
    if status == 429:
        return "too many requests (rate limit)"
    if status:
        return err
    low = err.lower()
    if "timed out" in low:
        return "no answer (timeout): firewall? are you outside the school network?"
    if "name or service not known" in low or "nodename" in low or "temporary failure" in low:
        return "address not found (DNS): outside the school network?"
    return f"not reachable: {err}"


def answer_text(data) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
        return content if isinstance(content, str) else json.dumps(content)
    except (KeyError, IndexError, TypeError):
        return ""


def check_server(name: str, base: str, key: str, model_fast: str, model_general: str = "", say=print) -> dict:
    """Run the three tests. Returns {'models': bool, 'text': bool, 'vision': bool, 'detail': str}."""
    res = {"models": False, "text": False, "vision": False, "detail": ""}
    if not base:
        res["detail"] = "address not set in .env"
        say(f"  {name}: {res['detail']}")
        return res
    if not key:
        res["detail"] = "key not set in .env"
        say(f"  {name}: {res['detail']}")
        return res
    status, data, err = call(base, "/models", key)
    if status == 200 and isinstance(data, dict):
        ids = [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict)]
        res["models"] = True
        say(f"  {name}: models        OK   ({len(ids)} models; {model_fast!r} {'present' if model_fast in ids else 'NOT in the list'})")
    else:
        res["detail"] = reason(status, err)
        say(f"  {name}: models        FAIL {res['detail']}")
        if status == 0:
            return res
    status, data, err = call(base, "/chat/completions", key, {
        "model": model_fast, "max_tokens": 30, "messages": [{"role": "user", "content": "Reply with the single word OK."}]})
    text = answer_text(data)
    res["text"] = status == 200 and bool(text.strip())
    say(f"  {name}: text question {'OK   ' + repr(text.strip()[:30]) if res['text'] else 'FAIL ' + reason(status, err)}")
    if not res["text"]:
        res["detail"] = res["detail"] or reason(status, err)
        return res
    image = "data:image/png;base64," + base64.b64encode(red_square_png()).decode()
    # the fast model first, then the general one (a model that thinks first needs many tokens before it answers)
    tries = [(model_fast, 300)] + ([(model_general, 2000)] if model_general and model_general != model_fast else [])
    for model, tokens in tries:
        status, data, err = call(base, "/chat/completions", key, {
            "model": model, "max_tokens": tokens, "messages": [{"role": "user", "content": [
                {"type": "text", "text": "What colour is this picture? One word."},
                {"type": "image_url", "image_url": {"url": image}}]}]})
        text = answer_text(data)
        res["vision"] = status == 200 and any(w in text.lower() for w in ("red", "rouge"))
        if res["vision"]:
            res["vision_model"] = model
            say(f"  {name}: vision question OK   with {model!r} ({text.strip()[:30]!r})")
            break
        say(f"  {name}: vision question FAIL with {model!r}: " + (reason(status, err) if status != 200 else f"answer {text.strip()[:40]!r} (expected red/rouge)"))
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", choices=("school", "external", "both"), default="both")
    ap.add_argument("--no-write", action="store_true", help="do not write LLM_STATUS")
    a = ap.parse_args(argv)
    from pidog_recycling import config
    env = load_env()
    school = external = None
    print("LLM check (keys are never printed)")
    if a.provider in ("school", "both"):
        school = check_server("school  ", env.get("SCHOOL_BASE_URL", ""), env.get("SCHOOL_API_KEY", ""),
                              env.get("AI_MODEL_FAST") or "school-fast", env.get("AI_MODEL_GENERAL") or "")
    if a.provider in ("external", "both"):
        external = check_server("external", (env.get("EXTERNAL_LLM_BASE_URL") or "").rstrip("/"), env.get("EXTERNAL_LLM_API_KEY", ""),
                                env.get("EXTERNAL_LLM_MODEL_FAST") or "mistral-small-latest",
                                env.get("EXTERNAL_LLM_MODEL_GENERAL") or "")
    if school is not None and not a.no_write and a.provider in ("school", "both"):
        state = "available" if school["text"] else "unavailable"
        (ROOT / "LLM_STATUS").write_text(state + "\n", encoding="utf-8")
        print(f"\nLLM_STATUS = {state}")
    provider = (env.get("LLM_PROVIDER") or "auto").lower()
    school_ok = bool(school and school["text"])
    ext_ok = bool(external and external["text"])
    if school is None:   # judged without the school test: use the flag
        school_ok = config.read_llm_status(ROOT) == "available" and bool(env.get("SCHOOL_BASE_URL"))
    route = config.llm_route(provider, "available" if school_ok else "unavailable", bool(env.get("SCHOOL_BASE_URL")),
                             bool(env.get("EXTERNAL_LLM_BASE_URL") and env.get("EXTERNAL_LLM_API_KEY")))
    usable = route == "school" and school_ok or route == "external" and (ext_ok if external is not None else True)
    print(f"LLM_PROVIDER={provider}  ->  route now: {route}" + ("" if usable else "   (NOT working)"))
    return 0 if usable else 1


if __name__ == "__main__":
    sys.exit(main())
