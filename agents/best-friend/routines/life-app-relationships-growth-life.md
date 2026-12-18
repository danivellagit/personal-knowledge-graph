---
name: Life App: relationships, growth, life areas
agent: best-friend
slug: life-app-relationships-growth-life
schedule: "30 21 * * *"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: [Life App]
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** Update the three area files from the day's facts, validate, publish.

**Life to-dos stay personal.** The to-do list of the Life area holds personal open loops only: money, tax,
company, bank and digital-signature items belong to the Money area, which the accountant writes, never the
best friend. Only real, sourced data; an interpretation is kept separate from sourced data and never presented
as the owner's words.

**When it stays silent.** Silent; reports only a failure.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/best-friend/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
