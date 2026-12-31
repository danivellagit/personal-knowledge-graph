# Activities

What this agent did: one file per stretch of work, append-only, in `YYYY/MM/YYYY-MM-DD_HHMM_<slug-of-the-task>.md` (the owner's local time). Memory says what is true now; this folder says what was done, when, for whom and at what cost. The standard is [`agents/README.md`](../../../README.md), "The activity log".

- **Core fields**: `type: activity`, `intent`, `requested_by` (`"[[_me]]"` for the owner), `with`, `done_by`, `started_at` / `ended_at` (ISO 8601 with offset), `duration_active`, `tokens_in` / `tokens_out` (an integer only when measured, otherwise `UNKNOWN`), `outcome` (`done` | `partial` | `parked` | `failed`), `status` (`closed` | `open`), `source` (`claude-code` | `grok` | `telegram` | `other`), `source_session`, `reacts_to`, `links`. Required: `type`, `intent`, `requested_by`, `started_at`, `outcome`.
- **Body**: `## Ask` (verbatim), `## Done`, `## Decisions` (or `None`), `## Open` (or `None`), `## Links`.
- **Written for you, finished by you**: `tools/agent-kit/activity-capture.py` (Stop and SessionEnd hook) fills the measured fields, marked `capture: auto-hook`; `tools/agent-kit/activity_backfill.py` rebuilds from git, nightly, the work no activity covers. Neither knows the ask or the outcome: replace their `UNKNOWN`s.
- **Never** edit an old activity to update state: a later fact is a new file with `reacts_to`.
- This is the owner's repo: what they say goes in as their words, like the rest of `data/` (rule zero). The wall still holds: nothing from here crosses into a work repo.
