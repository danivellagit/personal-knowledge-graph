# tools/agent-kit

The code of the Agent OS standard (`agents/README.md`).
Standard library Python only. Code no agent owns alone; an agent's own scripts go in its `tools/`.

| Tool | What it does | When it runs |
|---|---|---|
| `agent_os.py` | reads the manifests, keeps the active agent per session (`.claude/state/`) | imported |
| `../../.claude/hooks/agent-router.py` | a message that opens with an agent's name starts it and loads its context; otherwise suggests one from `when:` | every message (UserPromptSubmit) |
| `../../.claude/hooks/entity-context.py` | names the graph nodes a message talks about, from `data/aliases.tsv` | every message (UserPromptSubmit) |
| `alias_index.py` | builds `data/aliases.tsv` from slug, `name:` and `aliases:` of every node; `--check` | after node changes |
| `retrieval_eval.py` | runs `agents/tech-maintainer/evals/retrieval.yaml` (real messages, expected nodes); exit 1 below the bar | after alias changes (the cases file is yours: it ships empty) |
| `activity_lib.py` | reads and fills activity files without losing a hand-written field | imported |
| `activity-capture.py` | writes or fills the activity of every agent the session worked as: times, tokens, model, commits | end of every turn (Stop, SessionEnd) |
| `activity_backfill.py` | rebuilds from git the agent commits no activity covers (Grok runs) | nightly, if you run an orbit routine |
| `orbit_scan.py` | the last 7 days: names not linked, names with no node, new nodes not linked where named | nightly, if you run an orbit routine |
| `agent_doctor.py` | every agent against the standard; exit 1 on errors | daily health check |
