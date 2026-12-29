#!/usr/bin/env python3
"""Change Taiga from a plan file: close tasks, add comments, create tasks. Dry run unless --go.

    set -a; . ./.env; set +a
    python3 scripts/taiga_update.py docs/taiga_updates/2026-12-27.json            # dry run: says what it WOULD do, changes nothing
    python3 scripts/taiga_update.py docs/taiga_updates/2026-12-27.json --go       # really changes Taiga
    ... --insecure       # the Taiga certificate is not checked (it expired on 2026-12-26); use it only on the school network

Plan file (JSON):  {"id": "2026-12-27", "close": {"112": "comment", ...}, "comment": {"95": "comment", ...}, "unblock": {"60": "comment", ...},
                    "create": [{"story": 61, "subject": "...", "description": "...", "close": false}]}
- `close`: the task gets the first closed status of the project, with the comment in its history. A task that is already closed is left alone.
- `comment`: only a comment, the status does not change.
- `unblock`: removes the "blocked" flag and its note, with the comment in the history; the status does not change. A task that is not blocked is left alone.
- `create`: a new task in the user story with that ref (`close: true` = created closed).
Settings from the environment: TAIGA_URL, TAIGA_PROJECT, TAIGA_TOKEN (the token is asked at the terminal if empty). Nothing secret is printed.
Each step is recorded in a state file (default $DATA_DIR/taiga_update_state.json), so running the same plan twice does not repeat a comment or
create a task twice. The plan only contains references (TG-<ref>), never an address or a key.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_taiga  # noqa: E402


def request(base, path, token, method="GET", body=None):
    req = urllib.request.Request(
        base.rstrip("/") + "/api/v1" + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "x-disable-pagination": "True", "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30, context=export_taiga.SSL_CONTEXT) as resp:
        return json.load(resp)


class Plan:
    def __init__(self, data):
        self.id = str(data.get("id") or "")
        if not self.id:
            raise ValueError("the plan needs an id")
        self.close = {str(k): str(v) for k, v in (data.get("close") or {}).items()}
        self.comment = {str(k): str(v) for k, v in (data.get("comment") or {}).items()}
        self.unblock = {str(k): str(v) for k, v in (data.get("unblock") or {}).items()}
        self.create = list(data.get("create") or [])
        both = (set(self.close) & set(self.comment)) | (set(self.unblock) & (set(self.close) | set(self.comment)))
        if both:
            raise ValueError(f"tasks in close, comment and unblock at once: {sorted(both)}")
        for c in self.create:
            if not c.get("story") or not c.get("subject"):
                raise ValueError("each created task needs a story ref and a subject")


def reason_of(exc):
    """Why a call failed, short and without any secret: the HTTP code and the message of the Taiga server when it gives one."""
    if isinstance(exc, urllib.error.HTTPError):
        try:
            data = json.loads(exc.read().decode("utf-8", "replace"))
            msg = str(data.get("_error_message") or data.get("detail") or "")[:100]
        except (OSError, ValueError, AttributeError):
            msg = ""
        return f"{exc.code} ({msg})" if msg else exc.code
    return "certificate refused: add --insecure" if "CERTIFICATE" in str(exc).upper() else type(exc).__name__


def load_state(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def run(plan, base, project, token, go, state_path, call=request, out=print):
    """Returns (done, skipped, failed) counts. `call(base, path, token, method, body)` is the HTTP function (replaced in tests)."""
    state = load_state(state_path)
    done_keys = set(state.get(plan.id, []))
    done = skipped = failed = 0
    closed_status = None

    def remember(key):
        done_keys.add(key)
        if go:
            state[plan.id] = sorted(done_keys)
            Path(state_path).parent.mkdir(parents=True, exist_ok=True)
            Path(state_path).write_text(json.dumps(state, indent=1), encoding="utf-8")

    def get_closed_status():
        nonlocal closed_status
        if closed_status is None:
            statuses = call(base, f"/task-statuses?project={project}", token)
            closed = [s for s in statuses if s.get("is_closed")]
            if not closed:
                raise RuntimeError("this project has no closed task status")
            closed_status = sorted(closed, key=lambda s: s.get("order", 0))[0]["id"]
        return closed_status

    def task(ref):
        return call(base, f"/tasks/by_ref?ref={ref}&project={project}", token)

    steps = [("close", r, t) for r, t in sorted(plan.close.items(), key=lambda x: int(x[0]))]
    steps += [("unblock", r, t) for r, t in sorted(plan.unblock.items(), key=lambda x: int(x[0]))]
    steps += [("comment", r, t) for r, t in sorted(plan.comment.items(), key=lambda x: int(x[0]))]
    steps += [("create", str(i), c) for i, c in enumerate(plan.create)]
    for kind, ref, payload in steps:
        key = f"{kind}:{ref}"
        label = f"TG-{ref}" if kind != "create" else f"new task '{payload['subject'][:50]}'"
        if key in done_keys:
            out(f"skip   {kind:7} {label}: already done by this plan")
            skipped += 1
            continue
        try:
            if kind == "create":
                story = call(base, f"/userstories/by_ref?ref={payload['story']}&project={project}", token)
                body = {"project": int(project), "user_story": story["id"], "subject": payload["subject"],
                        "description": payload.get("description", "")}
                if payload.get("close"):
                    body["status"] = get_closed_status()
                out(f"{'create' if go else 'WOULD create'} {label} in TG-{payload['story']}" + (" (closed)" if payload.get("close") else ""))
                if go:
                    call(base, "/tasks", token, "POST", body)
                remember(key)
                done += 1
                continue
            t = task(ref)
            is_closed = bool((t.get("status_extra_info") or {}).get("is_closed"))
            if kind == "close" and is_closed:
                out(f"skip   close   {label}: already closed in Taiga")
                skipped += 1
                remember(key)
                continue
            if kind == "unblock" and not t.get("is_blocked"):
                out(f"skip   unblock {label}: not blocked in Taiga")
                skipped += 1
                remember(key)
                continue
            body = {"version": t["version"], "comment": payload}
            if kind == "close":
                body["status"] = get_closed_status()
            if kind == "unblock":
                body.update({"is_blocked": False, "blocked_note": ""})
            out(f"{kind if go else 'WOULD ' + kind:8} {label} [{t.get('subject', '')[:60]}]")
            if go:
                call(base, f"/tasks/{t['id']}", token, "PATCH", body)
            remember(key)
            done += 1
        except (urllib.error.URLError, KeyError, RuntimeError, ValueError) as exc:
            out(f"FAILED {kind:7} {label}: {reason_of(exc)}")
            failed += 1
    out(f"{'done' if go else 'dry run'}: {done} step(s), {skipped} skipped, {failed} failed" + ("" if go else "  (nothing was changed; add --go)"))
    return done, skipped, failed


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--go", action="store_true", help="really change Taiga (without it: dry run)")
    ap.add_argument("--insecure", action="store_true", help="do not check the TLS certificate of the Taiga server (expired certificate)")
    ap.add_argument("--state", default=os.path.join(os.path.expanduser(os.environ.get("DATA_DIR", "~/pidog_data")), "taiga_update_state.json"))
    a = ap.parse_args(argv)
    try:
        plan = Plan(json.loads(Path(a.plan).read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        print("STOP: plan file:", exc)
        return 2
    if a.insecure:
        export_taiga.SSL_CONTEXT = export_taiga.insecure_context()
        print("WARNING: the certificate of the Taiga server is not checked")
    base = os.environ.get("TAIGA_URL", "")
    if not base:
        print("STOP: set TAIGA_URL in .env (address of the Taiga server).")
        return 2
    token = export_taiga.get_token(base)
    done, skipped, failed = run(plan, base, os.environ.get("TAIGA_PROJECT", "20"), token, a.go, a.state)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
