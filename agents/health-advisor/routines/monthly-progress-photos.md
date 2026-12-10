---
name: Monthly progress photos
agent: health-advisor
slug: monthly-progress-photos
schedule: "0 11 25 * *"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: []
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** Once a month, remind the owner to take progress photos for a treatment being followed, using the
fixed protocol in the agent's data file (same views, same light, same distance), and ask for consistency in
one line.

**Photo privacy.** Photos are reviewed in chat only. They are never saved or committed to the repo. Only a
neutral, non-medical text comparison may be added to the data file, never a diagnosis; if a clear change
worries the agent, it suggests a specialist.

**When it stays silent.** Silent if the photos were already sent this month.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/health-advisor/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
