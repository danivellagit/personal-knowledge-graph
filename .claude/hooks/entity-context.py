#!/usr/bin/env python3
"""entity-context.py: UserPromptSubmit hook. Names the graph nodes a message talks about.

It reads data/aliases.tsv (built by
tools/agent-kit/alias_index.py), finds every person, company, place or event the message names,
and prints the path of each node, so the agent opens the right files before it answers: the
owner rule of 2026-10-23, "search the graph before answering", made into code. Grok follows the
same rule by hand with one grep on the same file (AGENTS.md).

Silent when the message names nothing. Never blocks: always exits 0.
A one-word name shared by several nodes ("Sam") is listed as ambiguous, never guessed.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INDEX = os.path.join(ROOT, "data", "aliases.tsv")
MAX_NODES = 6
MAX_WORDS = 8
# Taxonomies, not entities: a role or a bond type in a message is not a mention.
SKIP_FOLDERS = {"roles", "bonds"}
# One word that names a term, a passion or a group is a topic, not a mention ("chess", "evals").
TOPIC_FOLDERS = {"terms", "passions", "groups", "media"}
# Short or common words that are also somebody's alias: never matched alone.
COMMON = set("""
agent agents all also app apps brand brands case cases chat data deck decks design dev doc docs
email file files flow flows home just like list made make many more news next note notes ops page
pages plan play post posts product products project projects repo report sales site skill skills
team teams test tests time tool tools update user users work workflow workflows world
home office gym trip party dinner lunch evening today tomorrow yesterday box bot
""".split())


def _dict():
    try:
        return {w.strip().lower() for w in open("/usr/share/dict/words", encoding="utf-8") if len(w) > 3}
    except OSError:
        return set()


DICT = _dict()


def norm(text):
    """Lowercase, punctuation to spaces: "Meyla Y. Gungor", "SAP S/4HANA", "Yeb! Srl" match as typed."""
    return re.sub(r"[^\w@&]+", " ", text.lower()).strip()


def load():
    idx = {}
    try:
        for line in open(INDEX, encoding="utf-8"):
            if line.startswith("#") or "\t" not in line:
                continue
            name, path, folder = line.rstrip("\n").split("\t")[:3]
            if folder in SKIP_FOLDERS:
                continue
            idx.setdefault(norm(name), set()).add(path)
    except OSError:
        pass
    return idx


def match(prompt, idx, my_paths=frozenset()):
    """The nodes a text names: ({path: said}, {said: [paths]} for names shared by several nodes)."""
    prompt = re.sub(r"https?://\S+", " ", prompt)  # a link is not a mention
    tokens = norm(prompt).split()
    raw = re.sub(r"[^\w@&]+", " ", prompt).split()
    found, ambiguous, used = {}, {}, set()
    for n in range(MAX_WORDS, 0, -1):
        for i in range(len(tokens) - n + 1):
            if any(j in used for j in range(i, i + n)):
                continue
            said = " ".join(raw[i:i + n])
            phrase = " ".join(tokens[i:i + n])
            if len(phrase) < 2 or (len(phrase) < 3 and not said.isupper()) or phrase in COMMON or phrase not in idx:
                continue
            paths = idx[phrase] - my_paths
            if not paths:
                continue
            if n == 1 and len(phrase) < 4 and said.islower():
                continue
            # One word that names a theme or an industry is a topic, not a mention.
            if n == 1 and all(p.split("/")[1] in TOPIC_FOLDERS for p in paths):
                continue
            # One lowercase word that is also an English word is not a name ("catalog", "marketplace").
            if n == 1 and said.islower() and phrase in DICT:
                continue
            if len(paths) > 1:
                ambiguous[said] = sorted(paths)
            else:
                found.setdefault(next(iter(paths)), said)
            used.update(range(i, i + n))
    return found, ambiguous


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    prompt = ev.get("prompt") or ""
    if not prompt.strip() or prompt.lstrip().startswith("/"):
        return
    idx = load()
    if not idx:
        return
    my_paths = set()

    found, ambiguous = match(prompt, idx, my_paths)
    if not found and not ambiguous:
        return
    out = ["<entity-context source=\".claude/hooks/entity-context.py\">",
           "The message names these nodes of the graph. Open each one before you answer (its Current state first), then follow its links:"]
    for path, said in list(found.items())[:MAX_NODES]:
        out.append(f"- {said}: {path}")
    for said, paths in list(ambiguous.items())[:3]:
        out.append(f"- {said}: more than one node ({len(paths)}), ask or read the context: " + ", ".join(p.rsplit('/', 1)[-1][:-3] for p in paths[:5]))
    out.append("</entity-context>")
    print("\n".join(out))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
