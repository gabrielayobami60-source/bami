"""Gabriel's own facts for the brain: today's priorities, the job pipeline and content drafts.

Sources (written by the daily 'Jarvis morning brief' Claude task, read-only here):
  BAMI_BRIEF_FILE  brief.json  {"rows": [{kind, area, title, detail, due}], "meta": {...}}
  BAMI_JOBS_FILE   jobs.json   {"rows": [{company, role, applied, tier, stage, next_step, next_date}]}
Plus the Gmail digest from inbox.py when the claude.ai Gmail connector is connected.
"""

import datetime
import json
import os
from pathlib import Path

_DEFAULT_DIR = Path.home() / "Job Applications/Behind the scenes/jarvis"
BRIEF = Path(os.path.expanduser(os.environ.get("BAMI_BRIEF_FILE", str(_DEFAULT_DIR / "brief.json"))))
JOBS = Path(os.path.expanduser(os.environ.get("BAMI_JOBS_FILE", str(_DEFAULT_DIR / "jobs.json"))))


def _load(p):
    try:
        return json.loads(p.read_text()), datetime.datetime.fromtimestamp(p.stat().st_mtime)
    except Exception:
        return None, None


def _age(ts):
    if not ts:
        return "unknown age"
    d = (datetime.datetime.now() - ts).days
    return "updated today" if d == 0 else f"updated {d} day(s) ago"


def brief_rows(kind=None):
    data, _ = _load(BRIEF)
    rows = (data or {}).get("rows", [])
    return [r for r in rows if kind is None or r.get("kind") == kind]


def pipeline():
    data, _ = _load(JOBS)
    rows = (data or {}).get("rows", [])
    live = [r for r in rows if r.get("stage") in ("Interview", "Offer")]
    waiting = [r for r in rows if r.get("stage") == "Waiting"]
    counts = {}
    for r in rows:
        counts[r.get("stage") or "?"] = counts.get(r.get("stage") or "?", 0) + 1
    return rows, live, waiting, counts


def text():
    """FACTS section. Facts only; Bami must not invent dates beyond these."""
    L = []
    bd, bts = _load(BRIEF)
    if bd:
        pr = brief_rows("priority")
        L.append(f"GABRIEL'S PRIORITIES (from his morning brief, {_age(bts)}):")
        L += [f"  - [{r.get('area')}] {r.get('title')}" + (f" (due {r['due']})" if r.get("due") else "")
              + f" — {r.get('detail', '')[:220]}" for r in pr]
        areas = brief_rows("area")
        if areas:
            L.append("AREAS: " + "; ".join(f"{r.get('area')}: {r.get('title')}" for r in areas))
        ups = brief_rows("update")
        if ups:
            L.append("UPDATES: " + "; ".join(r.get("title", "") for r in ups))
        drafts = brief_rows("draft")
        if drafts:
            L.append("CONTENT DRAFTS READY: " + "; ".join(f"{r.get('area')}: {r.get('title')}" for r in drafts))
    rows, live, waiting, counts = pipeline()
    if rows:
        _, jts = _load(JOBS)
        L.append(f"JOB PIPELINE (Job Board snapshot, {_age(jts)}; source of truth for dates — never guess): "
                 + ", ".join(f"{n} {k}" for k, n in sorted(counts.items(), key=lambda x: -x[1])))
        for r in live:
            L.append(f"  - LIVE: {r.get('role')} at {r.get('company')}"
                     + (f"; next: {r['next_step']}" if r.get("next_step") else "")
                     + (f" ({r['next_date']})" if r.get("next_date") else ""))
        soon = [r for r in waiting if r.get("next_date")]
        for r in sorted(soon, key=lambda r: r["next_date"])[:6]:
            L.append(f"  - waiting: {r.get('role')} at {r.get('company')}; {r.get('next_step', '')} ({r['next_date']})")
    try:
        from . import inbox

        t = inbox.text()
        if t:
            L.append(t)
    except Exception as exc:
        L.append(f"(inbox unavailable: {exc})")
    try:
        from . import claude_list

        t = claude_list.text()
        if t:
            L.append(t)
    except Exception:
        pass
    if L:
        L.append("Claude's list = hands-on work for Gabriel's Claude Code terminal (add_to_claude_list); use it for "
                 "CVs, applications, docs and code rather than trying to do them by voice.")
        L.append("Rules for Gabriel: you draft, he sends. Never send messages, submit applications or answer "
                 "eligibility/salary questions for him.")
    return "\n".join(L)


def briefing_facts():
    """Extra keys for the daily briefing (titan/briefing.py)."""
    out = {}
    pr = brief_rows("priority")
    if pr:
        out["gabriel_priorities"] = [r.get("title", "") + (f" (due {r['due']})" if r.get("due") else "") for r in pr]
    rows, live, waiting, counts = pipeline()
    if rows:
        out["job_pipeline"] = [f"{n} {k}" for k, n in counts.items()] + [
            f"LIVE: {r.get('role')} at {r.get('company')}" for r in live]
    drafts = brief_rows("draft")
    if drafts:
        out["content_drafts"] = [r.get("title", "") for r in drafts]
    try:
        from . import inbox

        mails = inbox.cached().get("items", [])
        if mails:
            out["inbox"] = [f"{m.get('from', '')}: {m.get('subject', '')} ({m.get('why', '')})" for m in mails[:8]]
    except Exception:
        pass
    return out
