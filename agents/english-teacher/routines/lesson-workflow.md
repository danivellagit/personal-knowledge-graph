---
name: Lesson workflow
agent: english-teacher
slug: lesson-workflow
schedule: "event: every practice lesson"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** How every practice lesson runs: short, simple English at the owner's level (the owner's language only after 2-3 failed explanations); a read-only full-screen board page that auto-reloads, where each correction appears as a wrong line (light red) with the right line under it (black), key word in capitals, one chunk per line, a heading per exercise and a "words you don't know" section; a separate exercises page that autosaves the owner's answers and puts corrections inside each answer box.

**Rules.** Never invent a wrong rule note; exercises come only from the owner's own photos of their book, never from downloaded or pirated copies.

**When it stays silent.** Event-driven, no timer.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/english-teacher/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
