"""Claude's list: hands-on jobs Bami files for Gabriel's Claude Code terminal to pick up.

Stored as a plain checklist in the briefs folder (briefs/claude-list.md), so both sides can read it:
Bami adds and lists items by voice; Claude Code reads it at the start of a session (via the bami MCP tools or the
file itself), does the work, and marks items done.
"""

import datetime
import re
import threading

from titan import config
from titan.tools import ToolError, tool

PATH = config.BRIEFS_DIR / "claude-list.md"
_LOCK = threading.Lock()
HEADER = "# Claude's list\n\nHands-on jobs for Gabriel's Claude Code terminal. Bami adds them; Claude does them and ticks them off.\n\n"


def _read():
    try:
        return PATH.read_text()
    except OSError:
        return HEADER


def items(include_done=False):
    out = []
    for line in _read().splitlines():
        m = re.match(r"- \[( |x)\] (.*)$", line)
        if m and (include_done or m.group(1) == " "):
            out.append({"done": m.group(1) == "x", "text": m.group(2)})
    return out


@tool(
    "add_to_claude_list",
    "Put a hands-on job on Claude's list, for {OWNER}'s Claude Code terminal to do next time he opens it "
    "(CVs, applications, cover letters, code, docs, research write-ups). Use when {OWNER} says 'put on Claude's list', "
    "'give this to Claude' or similar. Write the job clearly enough to do without asking: what, for which company/role/link, by when.",
    {"job": {"type": "string"}, "due": {"type": "string", "description": "optional YYYY-MM-DD"}},
    ["job"],
    kind="local",
)
def add_to_claude_list(job, due=""):
    job = " ".join(str(job).split())[:1200]
    if not job:
        raise ToolError("empty job")
    stamp = datetime.date.today().isoformat()
    line = f"- [ ] {job} (added {stamp}" + (f", due {due}" if due else "") + ")\n"
    with _LOCK:
        text = _read()
        PATH.parent.mkdir(parents=True, exist_ok=True)
        PATH.write_text(text + ("" if text.endswith("\n") else "\n") + line)
    return f"On Claude's list: {job}"


@tool("claude_list", "Show the open jobs on Claude's list (and recently finished ones if asked).",
      {"include_done": {"type": "boolean"}}, [], kind="read")
def claude_list(include_done=False):
    its = items(include_done)
    if not its:
        return "Claude's list is empty."
    return "\n".join(("[done] " if i["done"] else "[open] ") + i["text"] for i in its)


@tool("claude_list_done", "Tick off a job on Claude's list once it is finished. `match` = a few words from the job.",
      {"match": {"type": "string"}, "note": {"type": "string", "description": "optional: what was done / where"}},
      ["match"], kind="local")
def claude_list_done(match, note=""):
    with _LOCK:
        lines = _read().splitlines()
        hits = [i for i, l in enumerate(lines) if l.startswith("- [ ] ") and match.lower() in l.lower()]
        if len(hits) != 1:
            raise ToolError(f"{len(hits)} open jobs match '{match}'; be more specific")
        i = hits[0]
        lines[i] = lines[i].replace("- [ ] ", "- [x] ", 1) + (f" — done {datetime.date.today().isoformat()}"
                                                              + (f": {note}" if note else ""))
        PATH.write_text("\n".join(lines) + "\n")
    return "Ticked off: " + lines[i][6:]


def text():
    its = items()
    if not its:
        return ""
    return "CLAUDE'S LIST (hands-on jobs waiting for Gabriel's Claude Code terminal):\n" + "\n".join(
        f"  - {i['text']}" for i in its[:10])
