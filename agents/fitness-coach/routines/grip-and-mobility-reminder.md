---
name: Grip and mobility reminder
agent: fitness-coach
slug: grip-and-mobility-reminder
schedule: "0 10 * * 1,3,5"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: [a calendar]
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** For an owner who trains a sport with known weak points (e.g. grip strength, hip mobility), one
short line three mornings a week: on a gym day, add the grip work; on any other day, a 10-minute evening
mobility sequence. The exercises come from the agent's memory, never a long list.

**Calendar first.** Each run reads the owner's calendar for today (and the weekend on Friday) to see whether a gym
session, a workout or a trip is planned.

**When it stays silent.** Silent if the work is already done or confirmed today. Also silent on a day when the
reminder would be out of place: travel, a business trip, a holiday, a departure, or a weekend away. Never nags, no sermons.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/fitness-coach/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
