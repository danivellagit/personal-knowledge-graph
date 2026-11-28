---
name: Nightly orbit
agent: tech-maintainer
slug: nightly-orbit
schedule: "30 23 * * *"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
writes: [data/ (links, aliases, places), data/_gaps/, data/aliases.tsv, agents/tech-maintainer/log/activities/]
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** The memory orbit (agents/README.md, "The orbit"): every night, improve the relations in the graph so no
markdown file is left alone. It uses `tools/agent-kit/orbit_scan.py` over the last 7 days, so a late sweep is caught.

**Steps.**
1. Arrive: `git pull --rebase --autostash origin main`, `python3 tools/lint.py | tail -2`,
   `python3 tools/agent-kit/alias_index.py`, `python3 tools/agent-kit/orbit_scan.py --days 7`.
2. Link what exists. For every `unlinked` line open the file and read the sentence; if it is that node beyond doubt, add
   the edge (an interaction: `with`, `about`, `at`, `city`; a day or an activity: a wiki-link in the body). For every
   `ambiguous` name read the context and link only when exactly one node is certain. A wrong link is worse than none.
3. Names with no node. For each `unknown` name in 2+ files: if it is an existing node under another spelling, add the
   alias to that node (through `tools/graph.py`) and link the files. A real person or place that recurs and has no node:
   create it only on the rules of LEGEND.md (full name known, a real source), never from a first name alone; otherwise
   record it in the gap register (`python3 tools/gaps.py attempt <id> -n "..."`). Never invent a surname, city or relation.
4. Nodes born in the window: link every one that files name but do not yet link.
5. Close: `python3 tools/lint.py --fix && python3 tools/lint.py` (must print `mechanical: 0`),
   `python3 tools/agent-kit/alias_index.py`, `python3 tools/agent-kit/retrieval_eval.py` (an alias that breaks it is
   reverted), `python3 tools/gaps.py sync`, `python3 tools/agent-kit/activity_backfill.py`.

**Edges** only through `tools/graph.py` (`Node.add_link`, `Node.write`); reverses through `lint.py --fix`; never
hand-edit a frontmatter link list.

**When it stays silent.** Silent unless something needs the owner: a duplicate to merge, a name only they can resolve.

**Repo.** Pulls first; commits only its own paths (`orbit: <date>, N links, N aliases, N gaps`) and pushes at the end
(agents/README.md, rule 7). Its activity goes to `agents/tech-maintainer/log/activities/YYYY/MM/`.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
