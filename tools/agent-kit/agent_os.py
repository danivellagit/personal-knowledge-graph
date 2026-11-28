"""agent_os.py: shared helpers for the agent router and the activity capture.

Reads agents/<slug>/AGENT.md manifests and keeps the active agent per Claude Code session in
.claude/state/<session_id>.json (gitignored). Standard library only.
"""
import fnmatch
import json
import os
import re
import sys

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STATE_DIR = os.path.join(ROOT, ".claude", "state")


def read_event():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}


def A_list(v):
    return v if isinstance(v, list) else ([v] if v else [])


def _scalar(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("\"'") for x in v[1:-1].split(",") if x.strip()]
    return v.strip("\"'")


def parse_frontmatter(text):
    """YAML subset: key: value, key: [a, b], key: > block, and one level of nesting
    (indented 'sub: value' or '- item' lines under a bare 'key:')."""
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    data, body = {}, m.group(2)
    lines = m.group(1).split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].split(" #")[0].rstrip()
        i += 1
        if not line.strip() or line.startswith(" "):
            continue
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if val in (">", "|"):
            block = []
            while i < len(lines) and (lines[i].startswith(" ") or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            data[key] = " ".join(b for b in block if b)
        elif val:
            data[key] = _scalar(val)
        else:
            items, sub = [], {}
            while i < len(lines) and (lines[i].startswith(" ") or not lines[i].strip()):
                s = lines[i].split(" #")[0].strip()
                i += 1
                if not s:
                    continue
                if s.startswith("- ") and sub:
                    last = list(sub)[-1]
                    sub[last] = A_list(sub[last]) + [s[2:].strip().strip("\"'")]
                elif s.startswith("- "):
                    items.append(s[2:].strip().strip("\"'"))
                elif ":" in s:
                    k, _, v = s.partition(":")
                    sub[k.strip()] = _scalar(v) if v.strip() else []
            data[key] = sub if sub else items
    return data, body


def load_manifests():
    out = {}
    adir = os.path.join(ROOT, "agents")
    for slug in sorted(os.listdir(adir)) if os.path.isdir(adir) else []:
        p = os.path.join(adir, slug, "AGENT.md")
        if slug.startswith("_") or not os.path.isfile(p):
            continue
        meta, body = parse_frontmatter(open(p, encoding="utf-8").read())
        if not meta.get("context"):
            continue  # only agents with a context manifest take part in routing
        meta["_slug"], meta["_body"], meta["_path"] = slug, body, p
        out[slug] = meta
    return out


def state_path(session_id):
    return os.path.join(STATE_DIR, re.sub(r"[^A-Za-z0-9-]", "", session_id or "none") + ".json")


def get_active(session_id):
    try:
        return json.load(open(state_path(session_id))).get("agent")
    except Exception:
        return None


def set_active(session_id, slug):
    os.makedirs(STATE_DIR, exist_ok=True)
    p = state_path(session_id)
    if slug is None:
        if os.path.exists(p):
            os.remove(p)
        return
    json.dump({"agent": slug}, open(p, "w"))


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def user_slug():
    """One user in this repo: the owner, whose node is data/_me.md."""
    return "_me"


def slugs(v):
    return [re.sub(r"^\[\[|\]\]$", "", s.strip()) for s in as_list(v) if s and s.strip()]


def role_of(m, user):
    """manager, user, or "" when the person is not listed on the agent."""
    if user and user in slugs(m.get("manager") or m.get("owner")):
        return "manager"
    if user and user in slugs(m.get("users") or m.get("operators")):
        return "user"
    return ""


def path_allowed(rel_path, globs):
    rel_path = rel_path.lstrip("./")
    for g in globs:
        g = g.rstrip("/")
        if rel_path == g or rel_path.startswith(g + "/") or fnmatch.fnmatch(rel_path, g):
            return True
    return False
