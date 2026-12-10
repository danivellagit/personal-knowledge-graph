---
name: Life App: mind area
agent: psychologist
slug: life-app-mind-area
schedule: "0 9 * * 1"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: [Life App]
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** Update `data/happiness/mind.json` from the week's sessions (facts and agreed scores only), validate, publish.

**Privacy first.** The block holds only a short status line the owner explicitly agreed to show, never session content, names, trauma or relationships. Without explicit consent, or without a new session since the block's `updated` date, the file stays unchanged.

**When it stays silent.** Silent; reports only a failure.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/psychologist/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
