"""Gmail digest through the claude.ai Gmail connector (read-only), the same way Titan reads Google Calendar.

Runs in the background at most every BAMI_INBOX_MINUTES (default 30) so asking Bami never waits on it.
If the connector is not connected, it reports that once and Bami says so instead of guessing.
"""

import json
import os
import re
import subprocess
import threading
import time
from pathlib import Path

EVERY = 60 * int(os.environ.get("BAMI_INBOX_MINUTES", "30"))
_STATE = {"at": 0.0, "data": {"ok": False, "items": [], "error": "not checked yet"}, "busy": False}
_LOCK = threading.Lock()

PROMPT = (
    "Using the Gmail tools (read-only: search and read only, never send, draft, label or delete), look at my inbox "
    "for the last 3 days. Pick the emails that matter to a job seeker and builder: interview invites, recruiter "
    "replies, rejections, application updates, anything needing a reply or with a deadline. Skip newsletters, "
    "promotions and job alerts. Reply with ONLY a JSON array, no prose, max 10 items: "
    '[{"from":str,"subject":str,"date":"YYYY-MM-DD","why":"one short reason it matters","needs_reply":bool}]. '
    "If there are none, reply []. If the Gmail tools are not available or not authorised, reply exactly: NOT_AUTHORISED"
)


def _fetch():
    env = dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    r = subprocess.run(
        ["claude", "-p", PROMPT, "--model", "haiku", "--no-session-persistence", "--setting-sources", "project",
         "--disable-slash-commands", "--allowedTools", "mcp__claude_ai_Gmail", "--permission-mode", "default",
         "--output-format", "text"],
        capture_output=True, text=True, timeout=180, cwd=str(Path(__file__).resolve().parent), env=env,
    )
    out = (r.stdout or "").strip()
    if not out or "NOT_AUTHORISED" in out:
        return {"ok": False, "items": [], "error": "Gmail not connected: connect Gmail at claude.ai → Settings → Connectors"}
    m = re.search(r"\[.*\]", out, re.S)
    if not m:
        return {"ok": False, "items": [], "error": "inbox reply was not JSON"}
    return {"ok": True, "items": json.loads(m.group(0))}


def _refresh():
    try:
        data = _fetch()
    except Exception as exc:
        data = {"ok": False, "items": [], "error": f"inbox check failed: {exc}"}
    with _LOCK:
        _STATE.update(at=time.time(), data=data, busy=False)


def cached():
    """Latest digest; starts a background refresh when stale. Never blocks."""
    with _LOCK:
        stale = time.time() - _STATE["at"] > EVERY
        if stale and not _STATE["busy"]:
            _STATE["busy"] = True
            threading.Thread(target=_refresh, daemon=True).start()
        return _STATE["data"]


def text():
    d = cached()
    if not d.get("ok"):
        return f"INBOX: {d.get('error')}"
    items = d.get("items", [])
    if not items:
        return "INBOX (Gmail, last 3 days): nothing important."
    return "INBOX (Gmail, last 3 days, important only):\n" + "\n".join(
        f"  - {m.get('date', '')} {m.get('from', '')}: {m.get('subject', '')} — {m.get('why', '')}"
        + (" [needs reply]" if m.get("needs_reply") else "")
        for m in items
    )
