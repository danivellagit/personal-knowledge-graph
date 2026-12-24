---
name: End-of-lesson corrections email
agent: english-teacher
slug: end-of-lesson-email
schedule: "event: the practice lesson closes"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** Once, at the end of each practice lesson (chat or voice), email the owner all the lesson's corrections: wrong line, right line, key word in capitals, a short gloss in the owner's language.

**When it stays silent.** Never on a timer, never mid-lesson; sent only to the owner, never to anyone else.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/english-teacher/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
