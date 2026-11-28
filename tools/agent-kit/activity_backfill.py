#!/usr/bin/env python3
"""activity_backfill.py: rebuild from git the activities no agent wrote (agents/README.md, "The activity log").

For every agent, every non-merge commit that touched agents/<slug>/ outside log/ must be covered by an
activity: its hash is mentioned in one of the agent's activities, or its time falls inside an
activity's window (started_at to ended_at, or to the end of that day when ended_at is unknown, with
30 minutes of slack either side). The commits left over are grouped per day (local zone, or AGENT_OS_TZ) into one
file per agent per day, `source: reconstructed-from-git`, `backfilled: true`, with what git knows
(time, author, message, files) and UNKNOWN for everything else.

Idempotent: a reconstructed file lists its commits, so a second run finds them covered and writes
nothing. Later commits of a day that already has an untouched reconstructed file are added to it;
once a person has edited that file (its intent is no longer UNKNOWN) a new file is written instead.

No agent is report-only here (REPORT_ONLY is empty); nothing before FLOOR (2026-11-25) is rebuilt.

    python3 tools/agent-kit/activity_backfill.py                 # all agents, write
    python3 tools/agent-kit/activity_backfill.py --dry-run       # report only
    python3 tools/agent-kit/activity_backfill.py --agent fitness-coach --dry-run
    python3 tools/agent-kit/activity_backfill.py --json          # machine-readable summary

Exit 0 always unless the arguments are wrong; the summary says what was written and what is still uncovered.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import activity_lib as L  # noqa: E402

ROOT = L.ROOT
REPORT_ONLY = set()
# The standard started here on 2026-11-24 (agents/README.md): earlier work is in git and memory, not rebuilt.
FLOOR = "2026-11-25"
MARK = "reconstructed-from-git"


def person(email, name, cache={}):
    if email not in cache:
        p = L.person_by_email(email)
        cache[email] = f"[[{p}]]" if p else name
    return cache[email]


def other_agents(sha, slug, cache={}):
    """The other agents whose folders the same commit changed (a cross-agent commit, e.g. a standard change)."""
    if sha not in cache:
        names = (L.git("show", "--name-only", "--format=", sha) or "").split("\n")
        cache[sha] = sorted({n.split("/")[1] for n in names if n.startswith("agents/") and n.count("/") >= 2})
    return [a for a in cache[sha] if a != slug and not a.startswith("_")]


def render(slug, day, commits):
    first, last = commits[0], commits[-1]
    authors = []
    for c in commits:
        a = person(c["email"], c["author"])
        if a not in authors:
            authors.append(a)
    files = []
    for c in commits:
        for f in c["files"]:
            if f not in files:
                files.append(f)
    lines = []
    fields = [
        ("type", "activity"), ("intent", "UNKNOWN"), ("requested_by", "UNKNOWN"), ("done_by", "UNKNOWN"),
        ("user", "UNKNOWN"), ("project", "UNKNOWN"), ("started_at", "UNKNOWN"), ("ended_at", "UNKNOWN"),
        ("duration_active", "UNKNOWN"), ("tokens_in", "UNKNOWN"), ("tokens_out", "UNKNOWN"),
        ("outcome", "UNKNOWN"), ("status", "UNKNOWN"), ("source", MARK), ("backfilled", "true"),
        ("day", day), ("first_commit_at", L.iso(first["at"])), ("last_commit_at", L.iso(last["at"])),
        ("commit_authors", authors), ("commits", [c["sha"][:9] for c in commits]), ("files_touched", files[:60]),
    ]
    for k, v in fields:
        L.set_field(lines, k, v)
    body = [f"\n# {slug}, work committed on {day} (reconstructed from git)\n",
            "Rebuilt by `tools/agent-kit/activity_backfill.py` from the commits below, because no activity",
            "covered them. Only what git records is stated: who asked, why, how long it took and how it ended are",
            "UNKNOWN. Whoever knows replaces an UNKNOWN with the fact; the backfill never touches an edited file.\n",
            "## Ask\n\nUNKNOWN\n", "## Done\n",
            "Commits that changed the agent's folder (time in the local zone, author, message as written):\n"]
    for c in commits:
        others = other_agents(c["sha"], slug)
        also = f" (the same commit also changed {len(others)} other agent folder(s): {', '.join(others)})" if others else ""
        body.append(f"- `{c['sha'][:9]}` {L.rome(c['at']).strftime('%H:%M')} {c['author']}: {c['subject']}{also}")
    body += ["", "## Decisions\n\nUNKNOWN\n", "## Open\n\nUNKNOWN\n", "## Links\n",
             "Commits and files in `commits` and `files_touched` above" + (f" ({len(files)} files, first 60 listed)." if len(files) > 60 else ".")]
    return L.dump(lines, "\n".join(body) + "\n")


def untouched(path):
    fm, _, _ = L.read(path)
    return str(fm.get("source") or "") == MARK and L.is_empty(fm.get("intent")) and L.is_empty(fm.get("outcome"))


def backfill(slug, since=None, write=True):
    commits = L.agent_commits(slug, since)
    gaps = L.uncovered(slug, commits)
    by_day = {}
    for c in gaps:
        by_day.setdefault(L.rome(c["at"]).strftime("%Y-%m-%d"), []).append(c)
    written = []
    for day, cs in sorted(by_day.items()):
        if not write:
            continue
        folder = os.path.join(ROOT, "agents", slug, "log", "activities", day[:4], day[5:7])
        existing = [p for p in L.activity_files(slug) if os.path.basename(p).startswith(day + "_")
                    and os.path.basename(p).endswith("_reconstructed-from-git.md") and untouched(p)]
        if existing:
            p = existing[0]
            old = L.read(p)[0]
            prior = set(L.A.as_list(old.get("commits")))
            allc = [c for c in L.agent_commits(slug, since=day) if c["sha"][:9] in prior or c in cs]
            allc = [c for c in allc if L.rome(c["at"]).strftime("%Y-%m-%d") == day]
        else:
            p = os.path.join(folder, f"{day}_{L.rome(cs[0]['at']).strftime('%H%M')}_reconstructed-from-git.md")
            n = 2
            while os.path.exists(p):
                p = os.path.join(folder, f"{day}_{L.rome(cs[0]['at']).strftime('%H%M')}_reconstructed-from-git-{n}.md")
                n += 1
            allc = cs
        if not allc:
            continue
        os.makedirs(folder, exist_ok=True)
        text = render(slug, day, allc)
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(p + ".tmp", p)
        written.append(os.path.relpath(p, ROOT))
    return {"agent": slug, "commits": len(commits), "uncovered": len(gaps), "days": len(by_day),
            "written": written, "report_only": not write,
            "uncovered_commits": [f"{c['sha'][:9]} {L.rome(c['at']).strftime('%Y-%m-%d %H:%M')} {c['subject'][:70]}" for c in gaps]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--agent", action="append", help="only this agent (repeatable)")
    ap.add_argument("--since", help="only commits since this date, e.g. 2026-11-01 (default: all history)")
    ap.add_argument("--dry-run", action="store_true", help="report, write nothing")
    ap.add_argument("--include-report-only", action="store_true", help="also write for report-only agents (none here)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    known = L.agents()
    slugs = a.agent or known
    bad = [s for s in slugs if s not in known]
    if bad:
        ap.error(f"unknown agent(s): {', '.join(bad)}")
    since = max(a.since or FLOOR, FLOOR)
    res = []
    for s in slugs:
        write = not a.dry_run and (s not in REPORT_ONLY or a.include_report_only)
        try:
            res.append(backfill(s, since, write))
        except Exception as e:  # one agent's failure never stops the others
            res.append({"agent": s, "error": str(e)})
    if a.json:
        print(json.dumps(res, indent=1, ensure_ascii=False))
        return 0
    for r in res:
        if "error" in r:
            print(f"{r['agent']}: error {r['error']}")
            continue
        tag = " (dry run)" if a.dry_run else (" (report only)" if r["report_only"] else "")
        print(f"{r['agent']}: {r['commits']} commit(s), {r['uncovered']} uncovered on {r['days']} day(s), "
              f"{len(r['written'])} file(s) written{tag}")
        if r["report_only"] and not a.dry_run:
            for c in r["uncovered_commits"][:20]:
                print(f"  uncovered  {c}")
    left = sum(r.get("uncovered", 0) for r in res if r.get("report_only"))
    print(f"activity_backfill: {sum(len(r.get('written', [])) for r in res)} file(s) written, "
          f"{left} commit(s) left uncovered" + (" (dry run)" if a.dry_run else " in report-only agents"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
