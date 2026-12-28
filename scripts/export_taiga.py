#!/usr/bin/env python3
"""Export the Taiga project to Git: docs/taiga/*.json, docs/taiga/backlog.md and specs/tasks.md.

Only the Python standard library is used. Read-only: it never changes anything in Taiga.
Settings from the environment (.env sourced): TAIGA_URL, TAIGA_PROJECT, TAIGA_TOKEN.
No password is ever read from a file or from .env: without TAIGA_TOKEN the script asks for the
token at the terminal (hidden input). Secrets are never printed or written.

    set -a; . ./.env; set +a
    python3 scripts/export_taiga.py                 # export
    python3 scripts/export_taiga.py --from-json docs/taiga    # rebuild the .md files from the saved JSON (no network)
    python3 scripts/export_taiga.py --backup-dir ~/pidog_data/taiga_backup   # daily backup, see scripts/taiga_daily.sh
Then:  git add docs/taiga specs/tasks.md && git commit -m "TG-26 Taiga export"
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import ssl
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import infra_guard  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SSL_CONTEXT = None  # set by --insecure: the Taiga certificate is not checked (it expired on 2026-12-26, owner's decision 2026-12-27)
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
    with urllib.request.urlopen(req, timeout=30, context=SSL_CONTEXT) as resp:
        return json.load(resp)


def insecure_context():
    """TLS without certificate check, for the Taiga server whose certificate expired. Only used when --insecure is given."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def get_token(base: str) -> str:
    token = os.environ.get("TAIGA_TOKEN", "").strip().strip("\"'")      # localStorage.token is copied with its quotes
    if token:
        return token
    if not sys.stdin.isatty():
        sys.exit("Set TAIGA_TOKEN in .env (copy it from the browser: localStorage.token), or run the script in a terminal.")
    import getpass
    token = getpass.getpass("Taiga token (input hidden, not stored): ").strip().strip("\"'")
    if not token:
        sys.exit("No token given.")
    return token


def scrub_data(data):
    """Replace the real addresses, accounts and secrets of .env by ${NAME} in every text of the export."""
    values = infra_guard.sensitive_values({**infra_guard.read_env(ROOT / ".env"),
                                           **{k: v for k, v in os.environ.items() if k in infra_guard.SENSITIVE and v}})
    def walk(x):
        if isinstance(x, str):
            return infra_guard.scrub(x, values)
        if isinstance(x, list):
            return [walk(i) for i in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x
    return walk(data)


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


def backup_folder(base: Path, today: datetime.date | None = None) -> Path:
    """Folder of the daily backup: taiga_<d>, d = day of the week 0..6 (0 = Sunday, like `date +%w`).
    Seven folders are kept; each one is overwritten a week later."""
    today = today or datetime.date.today()
    return Path(base) / f"taiga_{today.strftime('%w')}"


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


def load_checks(root: Path = ROOT) -> dict:
    path = root / "specs" / "checks.json"
    if not path.is_file():
        return {}
    return {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def render_tasks_md(data: dict, checks: dict | None = None) -> str:
    """specs/tasks.md: the work list, one check box per task with its check, ordered by sprint (generated, do not edit)."""
    checks = checks or {}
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
                check = checks.get(str(t["ref"]), "(check to write at the start of its sprint)")
                out.append(f"- [{'x' if closed else ' '}] TG-{t['ref']} {t['subject']}\n  Check: {check}")
    return "\n".join(out).rstrip() + "\n"


def missing_checks(data: dict, checks: dict, up_to_sprint: str | None = None) -> list:
    """Tasks of the stories of the given sprints (all if None) that have no check."""
    ms = {m["id"]: m for m in data["milestones"]}
    story_ms = {u["id"]: u.get("milestone") for u in data["userstories"]}
    out = []
    for t in data["tasks"]:
        m = ms.get(story_ms.get(t.get("user_story")))
        if up_to_sprint and (not m or m["name"] > up_to_sprint):
            continue
        if str(t["ref"]) not in checks:
            out.append(t["ref"])
    return sorted(out)


def write_markdown(data: dict, root: Path = ROOT) -> None:
    (root / "docs" / "taiga").mkdir(parents=True, exist_ok=True)
    (root / "specs").mkdir(exist_ok=True)
    (root / "docs" / "taiga" / "backlog.md").write_text(render_backlog(data), encoding="utf-8", newline="\n")
    (root / "specs" / "tasks.md").write_text(render_tasks_md(data, load_checks(root)), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-json", metavar="FOLDER", help="rebuild the .md files from saved JSON, no network")
    ap.add_argument("--backup-dir", metavar="FOLDER",
                    help="daily backup: write only the JSON into FOLDER/taiga_<0..6>/ (day of the week); touches nothing in the repository")
    ap.add_argument("--insecure", action="store_true", help="do not check the TLS certificate of the Taiga server (expired certificate)")
    ap.add_argument("--missing-checks", metavar="SPRINT", help="list tasks without a check up to this sprint name, e.g. 'Sprint 1', no network")
    args = ap.parse_args()
    if args.insecure:
        global SSL_CONTEXT
        SSL_CONTEXT = insecure_context()
        print("WARNING: the certificate of the Taiga server is not checked")
    if args.missing_checks:
        data = load_json(ROOT / "docs" / "taiga")
        print(missing_checks(data, load_checks(), args.missing_checks + "\uffff") or "every task has a check")
        return
    if args.backup_dir:
        base = os.environ.get("TAIGA_URL", "")
        if not base:
            sys.exit("Set TAIGA_URL in .env (address of the Taiga server).")
        # fetch everything first: if the network or the token fails, the previous copy of that weekday is kept
        data = scrub_data(fetch_all(base, os.environ.get("TAIGA_PROJECT", "20")))
        folder = backup_folder(Path(args.backup_dir).expanduser())
        save_json(data, folder)
        print(f"{datetime.datetime.now():%Y-%m-%d %H:%M} backup: {len(data['userstories'])} stories, {len(data['tasks'])} tasks -> {folder.name}")
        return
    if args.from_json:
        data = load_json(Path(args.from_json))
    else:
        base = os.environ.get("TAIGA_URL", "")
        if not base:
            sys.exit("Set TAIGA_URL in .env (address of the Taiga server).")
        data = scrub_data(fetch_all(base, os.environ.get("TAIGA_PROJECT", "20")))
        save_json(data, ROOT / "docs" / "taiga")
    write_markdown(data)
    print(f"{len(data['userstories'])} stories, {len(data['tasks'])} tasks -> docs/taiga/ and specs/tasks.md")


if __name__ == "__main__":
    main()
