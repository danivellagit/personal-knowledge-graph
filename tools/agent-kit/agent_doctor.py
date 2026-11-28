#!/usr/bin/env python3
"""agent_doctor.py: checks every agent in agents/ against the Agent OS standard (agents/README.md).

Per agent:
  error  a folder or file of the skeleton is missing (the 13 entries, each folder with its README)
  error  something extra at the root of the agent
  error  a required manifest field is missing (name, persona, level, manager, users, when,
         runtimes, writes, context.always), or `name` is not the folder
  error  memory.md over 15 KB (run tools/memory_compact.py <agent>)
  error  no row in the agents table of agents/README.md
  warn   memory.md over 8 KB
  warn   memory.md missing while memory-skeleton/memory.md exists (the agent is not created yet)
  warn   a routine file without `activations`
  warn   no launcher skills/<agent>/SKILL.md
  warn   commits of the agent since the standard started (2026-11-25) that no activity covers
         (run tools/agent-kit/activity_backfill.py)
Exit 1 on any error.

    python3 tools/agent-kit/agent_doctor.py [--quiet]
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import activity_lib as L  # noqa: E402

A = L.A
ROOT = L.ROOT
FLOOR = "2026-11-25"
SKELETON = ["AGENT.md", "memory.md", "rules.md", "memory/README.md", "routines/README.md", "log/README.md",
            "log/activities/README.md", "workspace/README.md", "lessons/README.md", "evals/README.md",
            "domain/README.md", "playbook/README.md", "playbook/principles/README.md",
            "playbook/processes/README.md", "playbook/procedures/README.md", "router/README.md", "tools/README.md"]
ROOT_OK = {"AGENT.md", "memory.md", "memory-skeleton", "rules.md", "memory", "routines", "log", "workspace", "lessons", "evals",
           "domain", "playbook", "router", "tools", ".DS_Store"}
REQUIRED = ["name", "persona", "level", "manager", "users", "when", "runtimes", "writes", "context"]


def check(slug):
    errs, warns = [], []
    base = os.path.join(ROOT, "agents", slug)
    for rel in SKELETON:
        if not os.path.exists(os.path.join(base, rel)):
            if rel == "memory.md" and os.path.isfile(os.path.join(base, "memory-skeleton", "memory.md")):
                warns.append("not created yet: python3 tools/agents/create_agent.py %s writes memory.md" % slug)
            else:
                errs.append(f"missing {rel}")
    extra = sorted(set(os.listdir(base)) - ROOT_OK)
    if extra:
        errs.append("extra at the root: " + ", ".join(extra))
    meta, _ = A.parse_frontmatter(open(os.path.join(base, "AGENT.md"), encoding="utf-8").read())
    for k in REQUIRED:
        if not meta.get(k):
            errs.append(f"manifest: no `{k}`")
    if meta.get("name") and meta.get("name") != slug:
        errs.append(f"manifest: name `{meta.get('name')}` is not the folder `{slug}`")
    ctx = meta.get("context") or {}
    if isinstance(ctx, dict) and not A.as_list(ctx.get("always")):
        errs.append("manifest: no `context.always`")
    mem = os.path.join(base, "memory.md")
    if os.path.isfile(mem):
        kb = os.path.getsize(mem) / 1024
        if kb > 15:
            errs.append(f"memory.md is {kb:.0f} KB: compact it (tools/memory_compact.py {slug}), then move reference sections to domain/ (--extract)")
        elif kb > 8:
            warns.append(f"memory.md is {kb:.0f} KB (target under 8)")
    rdir = os.path.join(base, "routines")
    for f in sorted(os.listdir(rdir)) if os.path.isdir(rdir) else []:
        if f.endswith(".md") and f != "README.md":
            head = open(os.path.join(rdir, f), encoding="utf-8").read(4000)
            if "\nactivations:" not in head:
                warns.append(f"routines/{f}: no `activations`")
    readme = open(os.path.join(ROOT, "agents", "README.md"), encoding="utf-8").read()
    if f"]({slug}/AGENT.md)" not in readme:
        errs.append("no row in the agents table of agents/README.md")
    if not os.path.isfile(os.path.join(ROOT, "skills", slug, "SKILL.md")):
        warns.append(f"no launcher skills/{slug}/SKILL.md")
    try:
        gaps = L.uncovered(slug, L.agent_commits(slug, FLOOR))
        if gaps:
            warns.append(f"{len(gaps)} commit(s) since {FLOOR} with no activity: python3 tools/agent-kit/activity_backfill.py")
    except Exception as e:  # git missing, shallow clone: not a reason to fail the doctor
        warns.append(f"activity coverage not checked ({e})")
    return errs, warns


def main():
    quiet = "--quiet" in sys.argv
    n_err = 0
    for slug in L.agents():
        errs, warns = check(slug)
        n_err += len(errs)
        if errs or (warns and not quiet):
            print(f"{slug}:")
            for e in errs:
                print(f"  error  {e}")
            for w in [] if quiet else warns:
                print(f"  warn   {w}")
    print(f"agent_doctor: {len(L.agents())} agents, {n_err} error(s)")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
