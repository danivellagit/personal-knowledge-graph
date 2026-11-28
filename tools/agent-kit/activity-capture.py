#!/usr/bin/env python3
"""activity-capture.py: Stop / SessionEnd hook. Writes the activity of every agent a Claude Code session worked as.

A session with no active agent that wrote into more than
three agents' folders is a maintenance pass on the standard (the keeper), not those agents' work: no
activity is written for them.

agents/README.md, "The activity log": every agent keeps log/activities/. This hook makes sure no session that
worked as an agent ends without one, so the log never depends on an agent remembering to write it.

1. Which agents: the router's active agent for the session (.claude/state/<session>.json, written by
   agent-router.py), plus every agent whose folder agents/<slug>/ the session wrote to (Write, Edit,
   MultiEdit, NotebookEdit, or a commit made in the session that touched the folder).
2. One activity per agent per session, keyed by `source_session`. The Stop event fires at the end of
   every turn, so the same file is upserted each time with the cumulative numbers.
3. What it fills, from the transcript and git: done_by, user (git user.email matched to a person
   node), started_at / ended_at, duration_active (gaps over 10 min excluded), tokens_in / tokens_out
   (measured: input + cache reads + cache writes, and output, each API message counted once), model,
   source, source_session, links (the session's commits), files_touched. `intent`, `requested_by`,
   `outcome` and the body sections stay UNKNOWN until the agent writes them.
4. Never overwrites a hand-filled field: a value is only written when it is missing, empty or
   UNKNOWN, or when it is still the exact value this hook wrote on its previous run (kept in the
   gitignored .claude/state/activity-capture/). Lists only grow.
5. If the agent wrote its own activity in this session (a Write under its log/activities/), the hook
   fills that file instead of creating a second one, and removes its own auto file if it is still
   untouched and was never committed.
6. Never blocks: every failure exits 0.

The transcript parsing comes from the old telemetry hook (".claude/hooks/activity-capture 2.py",
removed 2026-11-17), with the token formula of skills/orbita/scan_sessions.py.

    echo '{"session_id": "...", "transcript_path": "..."}' | python3 tools/agent-kit/activity-capture.py
"""
import json
import os
import re
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import activity_lib as L  # noqa: E402

A = L.A
ROOT = L.ROOT
GAP = 600  # seconds: a pause longer than this is not active time (agents/README.md, "The activity log")
EDIT_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
COMMIT_LINE = re.compile(r"\[[^\]\s]+(?: \(root-commit\))? ([0-9a-f]{7,40})\]")
STATE = os.path.join(ROOT, ".claude", "state", "activity-capture")


def parse_transcript(path, known):
    """Timestamps, token totals, models, files written under agents/<slug>/, commit hashes seen."""
    ts, seen = [], set()
    tin = tout = 0
    models, files, shas = [], {}, set()
    agent_re = re.compile(r"(?:^|/)agents/(" + "|".join(map(re.escape, known)) + r")/(.+)$") if known else None
    with open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            if not isinstance(o, dict):
                continue
            t = L.parse_ts(o.get("timestamp"))
            if t:
                ts.append(t)
            msg = o.get("message") if isinstance(o.get("message"), dict) else {}
            u = msg.get("usage") or {}
            key = (msg.get("id"), o.get("requestId"))
            if u and (key == (None, None) or key not in seen):
                seen.add(key)
                tin += sum(int(u.get(k, 0) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                tout += int(u.get("output_tokens", 0) or 0)
            if msg.get("model") and not str(msg["model"]).startswith("<"):
                models.append(msg["model"])
            content = msg.get("content")
            for part in content if isinstance(content, list) else []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("name") in EDIT_TOOLS and agent_re:
                    fp = str((part.get("input") or {}).get("file_path") or (part.get("input") or {}).get("notebook_path") or "")
                    m = agent_re.search(fp)
                    if m:
                        files.setdefault(m.group(1), [])
                        rel = f"agents/{m.group(1)}/{m.group(2)}"
                        if rel not in files[m.group(1)]:
                            files[m.group(1)].append(rel)
                if part.get("type") == "tool_result":
                    c = part.get("content")
                    text = c if isinstance(c, str) else " ".join(x.get("text", "") for x in c if isinstance(x, dict)) if isinstance(c, list) else ""
                    shas.update(COMMIT_LINE.findall(text))
    ts.sort()
    model = next((m for m in models if m), "")
    active = sum((ts[i] - ts[i - 1]).total_seconds() for i in range(1, len(ts))
                 if (ts[i] - ts[i - 1]).total_seconds() <= GAP)
    return {"start": ts[0] if ts else None, "end": ts[-1] if ts else None, "active_min": round(active / 60),
            "tokens_in": tin, "tokens_out": tout, "model": model, "files": files, "shas": shas}


def session_commits(slug, info, email):
    """Commits of this session that touched agents/<slug>/: hashes printed by `git commit` in the transcript,
    plus commits by the user's email inside the session's time window."""
    out = []
    if info["start"] and info["end"]:
        since = L.iso(info["start"] - timedelta(minutes=1))
        until = L.iso(info["end"] + timedelta(minutes=2))
        args = ["log", "--all", "--no-merges", "--format=%H", f"--since={since}", f"--until={until}"]
        if email:
            args.append(f"--author={email}")
        for sha in (L.git(*args, "--", f"agents/{slug}") or "").split():
            out.append(sha)
    for short in info["shas"]:
        full = (L.git("rev-parse", "--verify", "--quiet", short + "^{commit}") or "").strip()
        if full and full not in out and (L.git("show", "--name-only", "--format=", full) or "").find(f"agents/{slug}/") >= 0:
            out.append(full)
    return [s[:9] for s in out]


def load_state(sid):
    try:
        return json.load(open(os.path.join(STATE, re.sub(r"[^A-Za-z0-9-]", "", sid) + ".json")))
    except Exception:
        return {}


def save_state(sid, state):
    try:
        os.makedirs(STATE, exist_ok=True)
        json.dump(state, open(os.path.join(STATE, re.sub(r"[^A-Za-z0-9-]", "", sid) + ".json"), "w"), indent=1)
    except Exception:
        pass


BODY = """
# Session {sid8}, {slug} (captured automatically)

Written by `tools/agent-kit/activity-capture.py` at the end of the session. The agent, or the
person who ran it, replaces each UNKNOWN below with what is known; the hook never overwrites it.

## Ask

UNKNOWN

## Done

UNKNOWN

## Decisions

UNKNOWN

## Open

UNKNOWN

## Links

See `links` (commits) and `files_touched` above.
"""


def new_file(slug, sid, start):
    d = L.rome(start)
    folder = os.path.join(ROOT, "agents", slug, "log", "activities", d.strftime("%Y"), d.strftime("%m"))
    os.makedirs(folder, exist_ok=True)
    p = os.path.join(folder, f"{d.strftime('%Y-%m-%d_%H%M')}_session-{re.sub(r'[^a-z0-9]', '', sid.lower())[:8]}.md")
    if not os.path.exists(p):
        lines = []
        for k in ("type", "intent", "requested_by", "done_by", "user", "project", "started_at", "ended_at",
                  "duration_active", "tokens_in", "tokens_out", "outcome", "status", "source", "source_session"):
            L.set_field(lines, k, "activity" if k == "type" else "UNKNOWN")
        L.set_field(lines, "capture", "auto-hook")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(L.dump(lines, BODY.format(sid8=sid[:8], slug=slug)))
    return p


def untouched_auto(p):
    """The hook's own file, never edited by hand (intent and the body still as written) and never committed."""
    fm, text, _ = L.read(p)
    if fm.get("capture") != "auto-hook" or not L.is_empty(fm.get("intent")) or not L.is_empty(fm.get("outcome")):
        return False
    if "## Ask\n\nUNKNOWN\n\n## Done\n\nUNKNOWN" not in text:
        return False
    return not (L.git("ls-files", "--", os.path.relpath(p, ROOT)) or "").strip()


def capture(event):
    sid = str(event.get("session_id") or "")
    tpath = event.get("transcript_path")
    if not sid or not tpath or not os.path.isfile(tpath):
        return
    known = L.agents()
    info = parse_transcript(tpath, known)
    if not info["start"]:
        return
    slugs = list(info["files"])
    act = None
    for state_dir in {A.STATE_DIR, os.path.join(ROOT, ".claude", "state")}:
        A.STATE_DIR = state_dir
        act = A.get_active(sid) or act
    if not act and len(slugs) > 3:
        return  # the keeper changed the standard across agents: not their work
    if act in known and act not in slugs:
        slugs.append(act)
    if not slugs:
        return  # brain mode, and no agent folder touched: no agent worked in this session
    email = (L.git("config", "user.email") or "").strip()
    person = L.person_by_email(email)
    state = load_state(sid)
    for slug in slugs:
        commits = session_commits(slug, info, email)
        touched = info["files"].get(slug, [])
        own = [f for f in touched if f.startswith(f"agents/{slug}/log/activities/") and L.ACT_NAME.match(os.path.basename(f))
               and os.path.isfile(os.path.join(ROOT, f))]
        auto = [p for p in L.find_by_session(slug, sid) if L.read(p)[0].get("capture") == "auto-hook"]
        hand = [os.path.join(ROOT, f) for f in own if os.path.join(ROOT, f) not in auto]
        values = {"done_by": L.agent_node(slug), "user": f"[[{person}]]" if person else "",
                  "requested_by": "[[_me]]",  # one user here: a Claude Code session is the owner's
                  "source": "claude-code", "source_session": sid, "model": info["model"]}
        session_wide = {"started_at": L.iso(info["start"]), "ended_at": L.iso(info["end"]),
                        "duration_active": f"{info['active_min']}min",
                        "tokens_in": info["tokens_in"], "tokens_out": info["tokens_out"]}
        lists = {"links": commits, "files_touched": [f for f in touched if "/log/activities/" not in f]}
        if hand:
            for p in auto:
                if untouched_auto(p):
                    os.remove(p)
            targets = hand
            if len(hand) == 1 and len(slugs) == 1:
                values.update(session_wide)  # one activity for the whole session: the session's numbers are its own
            else:
                values.update({"session_" + k: v for k, v in session_wide.items()})
        else:
            targets = auto or [new_file(slug, sid, info["start"])]
            values.update(session_wide if len(slugs) == 1 else {**{k: session_wide[k] for k in ("started_at", "ended_at", "duration_active")},
                                                                **{"session_" + k: session_wide[k] for k in ("tokens_in", "tokens_out")},
                                                                "session_shared_with": ", ".join(s for s in slugs if s != slug)})
        for p in targets:
            key = os.path.relpath(p, ROOT)
            state[key] = {**state.get(key, {}), **L.merge_fields(p, values, lists, state.get(key))}
    save_state(sid, state)


def main():
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if isinstance(event, dict):
        capture(event)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never block a session
        print(f"(activity-capture skipped: {e})", file=sys.stderr)
    sys.exit(0)
