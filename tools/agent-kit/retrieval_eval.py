#!/usr/bin/env python3
"""retrieval_eval.py: runs the retrieval evals of agents/tech-maintainer/evals/retrieval.yaml.

For each real message it runs the entity hook and compares the nodes it gives with the nodes
a good run opens. A case passes when every expected node is given and nothing else is.
Prints one line per failed case and the score; exits 1 below the bar.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOOK = os.path.join(ROOT, ".claude", "hooks", "entity-context.py")
CASES = os.path.join(ROOT, "agents", "tech-maintainer", "evals", "retrieval.yaml")


def given(said):
    out = subprocess.run([sys.executable, HOOK], input=json.dumps({"prompt": said}),
                         capture_output=True, text=True).stdout
    nodes, ambiguous = set(), []
    for line in out.splitlines():
        if not line.startswith("- "):
            continue
        if "more than one node" in line:
            ambiguous.append(line[2:].split(":")[0])
        else:
            nodes.add(line.rsplit("data/", 1)[-1].rsplit(".md", 1)[0])
    return nodes, ambiguous


def load(path):
    """The cases file is plain: `bar:`, then `- said: "..."` followed by `expect: [a, b]`."""
    import re
    data, cases = {"bar": 0.85}, []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        m = re.match(r"^bar:\s*([\d.]+)", line)
        if m:
            data["bar"] = float(m.group(1))
        m = re.match(r'^\s*-\s*said:\s*"(.*)"\s*$', line)
        if m:
            cases.append({"said": m.group(1)})
        m = re.match(r"^\s*expect:\s*\[(.*)\]\s*$", line)
        if m and cases:
            cases[-1]["expect"] = [x.strip() for x in m.group(1).split(",") if x.strip()]
    data["cases"] = cases
    return data


def main():
    if not os.path.isfile(CASES):
        print("retrieval: no cases yet (add agents/tech-maintainer/evals/retrieval.yaml: `bar: 0.85`, then "
              "`- said: \"a real message\"` + `expect: [people/some-slug]` per case)")
        sys.exit(0)
    data = load(CASES)
    cases, ok = data["cases"], 0
    if not cases:
        print("retrieval: the cases file is empty")
        sys.exit(0)
    for c in cases:
        exp = set(c.get("expect") or [])
        got, amb = given(c["said"])
        if got == exp and not amb:
            ok += 1
            continue
        miss, extra = sorted(exp - got), sorted(got - exp)
        print(f"FAIL  {c['said'][:70]!r}\n      missing {miss} extra {extra} ambiguous {amb}")
    score = ok / len(cases)
    print(f"retrieval: {ok}/{len(cases)} cases pass ({score:.0%}), bar {data['bar']:.0%}")
    sys.exit(0 if score >= data["bar"] else 1)


if __name__ == "__main__":
    main()
