#!/usr/bin/env python3
"""orbit_scan.py: what the nightly orbit has to look at, over the last N days.

The memory orbit (agents/README.md, "The orbit"). It reads every
file dated in the window (data/interactions/**/<date>*.md, data/interactions/_me/, data/events/,
every agent's log/activities/) and reports, per file:

  unlinked   a node the text names (same matcher as .claude/hooks/entity-context.py) that the file
             does not link yet: the orbit links it, forward here, reverse by lint --fix.
  ambiguous  a name shared by several nodes: the orbit reads the context and links the right one,
             or leaves it.
  unknown    a capitalised name that appears in 2+ files of the window and has no row in
             data/aliases.tsv: an alias to add to an existing node, or a gap (`gaps.py`),
             never a node invented from a first name.

It also lists the nodes born in the window (git: added under data/<node dir>/), each with the
files of the window that name it and do not link it yet: "a new node with no links is not done".

Read-only: it writes nothing. The routine does the writing with tools/graph.py and the lint.

    python3 tools/agent-kit/orbit_scan.py              # last 7 days
    python3 tools/agent-kit/orbit_scan.py --days 3 --json
"""
import argparse
import collections
import datetime
import json
import os
import re
import subprocess
import sys
from importlib.machinery import SourceFileLoader

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EC = SourceFileLoader("entity_context", os.path.join(ROOT, ".claude", "hooks", "entity-context.py")).load_module()
sys.path.insert(0, os.path.join(ROOT, "tools"))
from graph import NODE_DIRS  # noqa: E402

DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")
CAP = re.compile(r"\b([A-ZÀ-Ý][a-zà-ÿ]{2,}(?:\s+[A-ZÀ-Ý][a-zà-ÿ]{2,})?)\b")
# capitalised words that are not names: sentence openers, days, months, tools
NOT_NAMES = set("""
The This That What When Where Who Why How And But For With From Into Then There They Their Each Every
Claude Grok Notion Gmail Google Calendar Drive WhatsApp Telegram Fireflies Slack GitHub
Vercel Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June
July August September October November December
Ask Done Decisions Open Links None Current Log Notes Agreements Life App Body Sessions Who What Today
""".split())


def window_files(days):
    today = datetime.date.today()
    since = today - datetime.timedelta(days=days)
    out = []
    roots = [os.path.join(ROOT, "data", "interactions"), os.path.join(ROOT, "data", "events")]
    roots += [os.path.join(ROOT, "agents", a, "log", "activities") for a in sorted(os.listdir(os.path.join(ROOT, "agents")))]
    for r in roots:
        for dp, _, fs in os.walk(r):
            for f in fs:
                m = DATE.search(f)
                if f.endswith(".md") and m:
                    try:
                        d = datetime.date.fromisoformat(m.group(1))
                    except ValueError:
                        continue
                    if since <= d <= today:
                        out.append(os.path.join(dp, f))
    return sorted(out)


def links_in(text):
    return {x.strip().split("/")[-1] for x in re.findall(r"\[\[([^\]|#]+)", text)}


def new_nodes(days):
    out = subprocess.run(["git", "-C", ROOT, "log", f"--since={days} days ago", "--diff-filter=A", "--name-only",
                          "--format="] + [f"data/{d}" for d in NODE_DIRS], capture_output=True, text=True).stdout
    return sorted({l.strip() for l in out.splitlines() if l.strip().endswith(".md")})


def scan(days):
    idx = EC.load()
    known = {n for n in idx}
    files = window_files(days)
    report, caps = [], collections.defaultdict(set)
    texts = {}
    for p in files:
        text = open(p, encoding="utf-8", errors="ignore").read()
        texts[p] = text
        found, amb = EC.match(text, idx)
        linked = links_in(text)
        unlinked = sorted(f"{said} -> {path}" for path, said in found.items()
                          if os.path.basename(path)[:-3] not in linked)
        for m in CAP.finditer(re.sub(r"\[\[[^\]]*\]\]|`[^`]*`|https?://\S+", " ", text)):
            name = m.group(1)
            if name.split()[0] in NOT_NAMES or EC.norm(name) in known or EC.norm(name.split()[0]) in known:
                continue
            caps[name].add(p)
        if unlinked or amb:
            report.append({"file": os.path.relpath(p, ROOT), "unlinked": unlinked,
                           "ambiguous": {k: [os.path.basename(x)[:-3] for x in v] for k, v in amb.items()}})
    unknown = {n: sorted(os.path.relpath(p, ROOT) for p in ps) for n, ps in caps.items() if len(ps) >= 2}
    born = []
    for rel in new_nodes(days):
        slug = os.path.basename(rel)[:-3]
        if not os.path.exists(os.path.join(ROOT, rel)):
            continue
        names = [n for n, paths in idx.items() if any(p.endswith("/" + slug + ".md") for p in paths)]
        missing = []
        for p, text in texts.items():
            if slug in links_in(text):
                continue
            norm = " " + EC.norm(text) + " "
            if any(len(n) > 3 and f" {n} " in norm for n in names):
                missing.append(os.path.relpath(p, ROOT))
        born.append({"node": rel, "named_but_not_linked_in": missing})
    return {"days": days, "files": len(files), "per_file": report, "unknown_names": unknown, "new_nodes": born}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = scan(a.days)
    if a.json:
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return
    print(f"orbit scan: {r['files']} files in the last {r['days']} days")
    for f in r["per_file"]:
        print(f"\n{f['file']}")
        for u in f["unlinked"]:
            print(f"  unlinked   {u}")
        for k, v in f["ambiguous"].items():
            print(f"  ambiguous  {k}: {', '.join(v[:5])}")
    if r["unknown_names"]:
        print("\nnames with no node or alias, in 2+ files:")
        for n, ps in sorted(r["unknown_names"].items(), key=lambda x: -len(x[1]))[:40]:
            print(f"  {n} ({len(ps)}): {', '.join(ps[:3])}")
    if r["new_nodes"]:
        print("\nnodes born in the window:")
        for b in r["new_nodes"]:
            tail = ", ".join(b["named_but_not_linked_in"][:5]) or "linked everywhere it is named"
            print(f"  {b['node']}: {tail}")


if __name__ == "__main__":
    main()
