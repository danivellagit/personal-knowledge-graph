---
name: Daily chunks drill
agent: english-teacher
slug: daily-chunks-drill
schedule: "45 22 * * *"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** A short evening drill of the current chunk set, mastery first.

**Modes.** REVIEW (default): drill the current set again, wrong ones first, with new sentences each night;
the answers never go in the same message. NEW: only when the owner said every chunk right on the first try
without help and agrees to move on to the next set. SHORT: after two unanswered drills in a row, send only the
4-5 most recently missed chunks each night until the owner answers, then go back to REVIEW. A skipped night
is noted on that day's board and repeats the same mode.

**A new set on request.** When the owner says the current chunks are enough and asks for new ones, the drill
switches to the chunks of the most recent real lesson (and its notes), and moves on again whenever a newer
lesson brings new chunks. The change of set is noted in the drill plan.

**A grammar reminder on request.** When the owner asks to keep practising a grammar point until it sticks, the drill adds, on the days they agreed, a short reminder of that point and a 2-question mini quiz after the chunks, built from their own recent slips. The quiz stays short, at the owner's level, and the answers are corrected in the usual board format.

**When it stays silent.** Silent if the owner opted out of daily drills.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/english-teacher/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
