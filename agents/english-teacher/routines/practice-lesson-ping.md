---
name: Practice lesson ping
agent: english-teacher
slug: practice-lesson-ping
schedule: "0 18 * * 4,5"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** An invitation to a practice lesson on the agreed days, with the topic it proposes.

**Speed rule.** The ping goes out first, right at the lesson time: check the calendar block (no ping if it was
deleted or the owner is out), read only the latest progress-log entry, send one short message with the plan
(re-say the last lesson's right lines, then the next pages). Material preparation (sync, boards, exercises)
happens after the ping is sent, never before.

**When it stays silent.** Silent if the owner paused practice.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/english-teacher/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
