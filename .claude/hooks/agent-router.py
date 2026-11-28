#!/usr/bin/env python3
"""agent-router.py: UserPromptSubmit hook. Decides which agent this session is, and loads its context.

(agents/README.md, "The router and the context").

1. The message opens with an agent's call name ("Rowan, ...", "Quinn", "/fitness-coach",
   "@fitness-coach", "hey Rowan"): the session becomes that agent, and its context is printed:
   the AGENT.md body, the files in context.always and context.boot, the tree of context.index.
   A call name only counts when it opens the message and is followed by a comma, a colon, a
   question/exclamation mark or nothing: "Sam wrote to me" is about the real Sam, not
   the agent.
2. "/brain" (or "/none") drops back to no agent.
3. The session already has an agent: one reminder line.
4. No agent and no name: compare the message with each manifest's `when`. Suggest only when one
   agent clearly wins; otherwise stay silent (a silent router beats a wrong one).
Never blocks a prompt.
"""
import os
import re
import sys
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "agent-kit"))
import agent_os as A  # noqa: E402

STOP = set("""a an the and or of to in on for with off which what this that is it its his him he when use
owner owner's never always says say does not from who into about also any all own
""".split())
GREET = r"(?:hi|hey|hello|ok|so|listen)\s+"


def fold(s):
    return unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode()


def call_names(slug, m):
    names = [n.strip().lower() for n in A.as_list(m.get("names")) if n and n.strip()]
    persona = (m.get("persona") or "").split()
    if persona:
        names.append(persona[0].lower())
    return sorted({fold(n) for n in names if n}, key=len, reverse=True)


def named_agent(prompt, manifests):
    p = fold(prompt.strip())
    first = re.split(r"[\s,:]+", p, maxsplit=1)[0] if p else ""
    for slug in manifests:
        if first in (f"/{slug}", f"@{slug}", slug):
            return slug
    for slug, m in manifests.items():
        for n in call_names(slug, m):
            # a one-word name needs punctuation after it ("Sam wrote to me" is the real Sam);
            # a name of two words or more ("max ai", "let us do english") is enough on its own
            tail = r"(?:\s|[,:!?.]|$)" if " " in n else r"(?:\s*[,:!?.]|\s*$)"
            if re.match(rf"^(?:{GREET})?{re.escape(n)}{tail}", p):
                return slug
    return None


def words(text):
    return {w for w in re.findall(r"[a-zàèéìòù]{3,}", fold(text)) if w not in STOP}


def suggest(prompt, manifests):
    pw = words(prompt)
    scores = sorted(((len(pw & words(m.get("when", ""))), s) for s, m in manifests.items()), reverse=True)
    if not scores or scores[0][0] < 2:
        return None
    if len(scores) > 1 and scores[1][0] >= scores[0][0] - 1:
        return None  # two agents too close: stay silent
    return scores[0][1]


def read_rel(rel):
    p = os.path.join(ROOT, rel)
    if os.path.isfile(p):
        text = open(p, encoding="utf-8").read().strip()
        if rel.endswith("/AGENT.md"):
            return None  # the body is printed above
        return f'<file path="{rel}">\n{text}\n</file>'
    return f"(missing: {rel})"


def tree(rel):
    p = os.path.join(ROOT, rel)
    if os.path.isdir(p):
        names = sorted(n for n in os.listdir(p) if not n.startswith("."))
        return f"{rel}: " + ", ".join(names[:60])
    return f"{rel}: (not a folder)" if not os.path.exists(p) else f"{rel}: (file, read on demand)"


def load_context(m):
    ctx = m.get("context") or {}
    slug = m["_slug"]
    parts = [f'<agent name="{slug}" manifest="agents/{slug}/AGENT.md">',
             f"You are {m.get('persona') or slug} for the rest of the session. Write only where `writes` says. "
             f"At the end of the session, fill its activity in agents/{slug}/log/activities/ (agents/README.md, "
             f"\"The activity log\").",
             m["_body"].strip()]
    for rel in A.as_list(ctx.get("always")) + A.as_list(ctx.get("boot")):
        r = read_rel(rel)
        if r:
            parts.append(r)
    idx = A.as_list(ctx.get("index"))
    if idx:
        parts.append("Index (open on demand):\n" + "\n".join(tree(r) for r in idx))
    reads = A.as_list(m.get("reads"))
    if reads:
        parts.append("Search on demand in: " + "; ".join(reads))
    parts.append("</agent>")
    return "\n\n".join(parts)


def main():
    ev = A.read_event()
    sid, prompt = ev.get("session_id"), ev.get("prompt") or ""
    manifests = A.load_manifests()
    low = prompt.strip().lower()

    if low.startswith("/brain") or low.startswith("/none"):
        A.set_active(sid, None)
        print("No agent active: you are the keeper of the knowledge base (CLAUDE.md).")
        return

    slug = named_agent(prompt, manifests)
    if slug:
        A.set_active(sid, slug)
        print(load_context(manifests[slug]))
        return

    active = A.get_active(sid)
    if active and active in manifests:
        print(f"Active agent: {active} ({manifests[active].get('persona')}, agents/{active}/AGENT.md).")
        return

    hint = suggest(prompt, manifests)
    if hint:
        print(f"Router: this looks like work for {manifests[hint].get('persona')} ({hint}). "
              f"Open with their name or /{hint} to load them, or go on as the keeper.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # a router error must never block a prompt
        print(f"(agent-router skipped: {e})", file=sys.stderr)
