#!/usr/bin/env python3
"""Export the Taiga project to Git: docs/taiga/*.json, docs/taiga/backlog.md and specs/tasks.md.

Only the Python standard library is used. Read-only: it never changes anything in Taiga.
Settings from the environment (.env sourced): TAIGA_URL, TAIGA_PROJECT, and either TAIGA_TOKEN
or TAIGA_USER + TAIGA_PASSWORD. Secrets are never printed or written.

    set -a; . ./.env; set +a
    python3 scripts/export_taiga.py                 # export
    python3 scripts/export_taiga.py --from-json docs/taiga    # rebuild the .md files from the saved JSON (no network)
Then:  git add docs/taiga specs/tasks.md && git commit -m "TG-26 Taiga export"
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = {  # file name -> API path (project filter added)
    "milestones": "/milestones?project={p}",
    "epics": "/epics?project={p}",
    "userstories": "/userstories?project={p}",
    "tasks": "/tasks?project={p}",
    "wiki": "/wiki?project={p}",
}


# ------------------------------------------------------------------ network
def api(base: str, path: str, token: str, body: dict | None = None):
    req = urllib.request.Request(
        base.rstrip("/") + "/api/v1" + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", "x-disable-pagination": "True",
                 **({"Authorization": f"Bearer {token}"} if token else {})},
        method="POST" if body is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def get_token(base: str) -> str:
    token = os.environ.get("TAIGA_TOKEN", "")
    if token:
        return token
    user, password = os.environ.get("TAIGA_USER", ""), os.environ.get("TAIGA_PASSWORD", "")
    if not (user and password):
        sys.exit("Set TAIGA_TOKEN, or TAIGA_USER and TAIGA_PASSWORD, in .env (names only are in .env.example).")
    return api(base, "/auth", "", {"type": "normal", "username": user, "password": password})["auth_token"]


def fetch_all(base: str, project: str) -> dict:
    token = get_token(base)
    data = {name: api(base, path.format(p=project), token) for name, path in RESOURCES.items()}
    # the list endpoint of user stories has no description: fetch each story once
    data["userstories"] = [api(base, f"/userstories/{u['id']}", token) for u in data["userstories"]]
    data["tasks"] = [api(base, f"/tasks/{t['id']}", token) for t in data["tasks"]]
    return data


# ------------------------------------------------------------------ files
def save_json(data: dict, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in data.items():
        content = sorted(content, key=lambda x: x.get("ref", x.get("id", 0))) if isinstance(content, list) else content
        (folder / f"{name}.json").write_text(json.dumps(content, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                             encoding="utf-8")


def load_json(folder: Path) -> dict:
    return {name: json.loads((folder / f"{name}.json").read_text(encoding="utf-8")) for name in RESOURCES}


# ------------------------------------------------------------------ markdown
def _status(item: dict) -> str:
    return (item.get("status_extra_info") or {}).get("name", "?")


def render_backlog(data: dict) -> str:
    """docs/taiga/backlog.md: everything, sprint by sprint, with points and status."""
    tasks_by_story: dict = {}
    for t in data["tasks"]:
        tasks_by_story.setdefault(t.get("user_story"), []).append(t)
    stories = sorted(data["userstories"], key=lambda u: u["ref"])
    out = ["# Backlog (exported from Taiga; do not edit by hand)\n"]
    sprints = sorted(data["milestones"], key=lambda m: m.get("estimated_start") or "")
    groups = [(m["name"], f"{m.get('estimated_start')} to {m.get('estimated_finish')}", m["id"]) for m in sprints]
    groups.append(("No sprint", "", None))
    for name, dates, mid in groups:
        group = [u for u in stories if u.get("milestone") == mid]
        if not group:
            continue
        pts = sum(u.get("total_points") or 0 for u in group)
        out.append(f"\n## {name}" + (f" ({dates})" if dates else "") + f" - {len(group)} stories, {pts:g} points\n")
        for u in group:
            out.append(f"\n### #{u['ref']} {u['subject']}  [{_status(u)}, {u.get('total_points') or 0:g} pts]\n")
            if u.get("description"):
                out.append(u["description"].strip() + "\n")
            for t in sorted(tasks_by_story.get(u["id"], []), key=lambda t: t["ref"]):
                out.append(f"- [{'x' if (t.get('status_extra_info') or {}).get('is_closed') else ' '}] #{t['ref']} {t['subject']}")
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def render_tasks_md(data: dict) -> str:
    """specs/tasks.md: the work list, one check box per task, ordered by sprint (generated, do not edit)."""
    tasks_by_story: dict = {}
    for t in data["tasks"]:
        tasks_by_story.setdefault(t.get("user_story"), []).append(t)
    stories = sorted(data["userstories"], key=lambda u: u["ref"])
    out = ["# Tasks (generated from the Taiga export by scripts/export_taiga.py; commit `TG-<ref> text`)\n",
           "Rule: change `spec.md` first, then `plan.md` and this list, then the code.\n"]
    for m in sorted(data["milestones"], key=lambda m: m.get("estimated_start") or ""):
        group = [u for u in stories if u.get("milestone") == m["id"]]
        if not group:
            continue
        out.append(f"\n## {m['name']} ({m.get('estimated_start')} to {m.get('estimated_finish')})\n")
        for u in group:
            out.append(f"\n**TG-{u['ref']}** {u['subject']} ({u.get('total_points') or 0:g} pts)\n")
            for t in sorted(tasks_by_story.get(u["id"], []), key=lambda t: t["ref"]):
                closed = (t.get("status_extra_info") or {}).get("is_closed")
                out.append(f"- [{'x' if closed else ' '}] TG-{t['ref']} {t['subject']}")
    return "\n".join(out).rstrip() + "\n"


def write_markdown(data: dict, root: Path = ROOT) -> None:
    (root / "docs" / "taiga").mkdir(parents=True, exist_ok=True)
    (root / "specs").mkdir(exist_ok=True)
    (root / "docs" / "taiga" / "backlog.md").write_text(render_backlog(data), encoding="utf-8")
    (root / "specs" / "tasks.md").write_text(render_tasks_md(data), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-json", metavar="FOLDER", help="rebuild the .md files from saved JSON, no network")
    args = ap.parse_args()
    if args.from_json:
        data = load_json(Path(args.from_json))
    else:
        base = os.environ.get("TAIGA_URL", "${TAIGA_URL}")
        data = fetch_all(base, os.environ.get("TAIGA_PROJECT", "20"))
        save_json(data, ROOT / "docs" / "taiga")
    write_markdown(data)
    print(f"{len(data['userstories'])} stories, {len(data['tasks'])} tasks -> docs/taiga/ and specs/tasks.md")


if __name__ == "__main__":
    main()
