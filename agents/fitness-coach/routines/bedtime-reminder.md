---
name: Bedtime reminder
agent: fitness-coach
slug: bedtime-reminder
schedule: "30 23 * * *"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** If an agreement about bedtime exists, a one-line reminder at the agreed time, after checking the tracker: if tonight's sleep session has already started, it sends nothing. It also looks at tomorrow's calendar to say how much sleep the morning allows.

**When it stays silent.** Silent if there is no such agreement.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/fitness-coach/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
