---
name: Morning sleep check
agent: fitness-coach
slug: morning-sleep-check
schedule: "*/15 6-10 * * *"   # every 15 min in the morning window, once per day; up to 5 min late
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: [body layer]
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** Read last night's sleep from the body layer and send 2-3 short lines: bedtime, wake time, hours slept, the sleep score as shown in the app (never the formula), and today's training.

**Once per day, right after the owner wakes.** A fixed hour is often too late or too early, so it polls
the morning window and sends at the first run where the owner is up for good and the wearable has synced last
night's main sleep; a small marker file outside the repo (today's date, written after sending) makes every
later run that day do nothing. It runs every 15 minutes through the morning window.

**Up for good, whole night.** A first brief wake-up early in the morning is never final (an early wake
followed by falling back asleep is common). It combines all of last night's sleep sessions from the wearable:
a second session after a short wake counts as the same night.

**When to send.** Treat the owner as up once the wearable's main sleep session ended at or after 07:30 in the
owner's timezone and 45 minutes have passed with no new sleep session; steps and heart rate are not required.
If the main session ended before 07:30, wait for a second session, or for 90 minutes without one. At or after
09:45, send whenever last night's main sleep is synced. If the main sleep has not synced, or the owner is not
up yet, send nothing and try again on the next run. Send the morning message once per day.

**Silent recheck.** From 10:00 it rechecks the wearable silently (no message) and updates the body data only
if the wearable's total sleep is longer. A day flagged `sleepCorrected` keeps its manual sleep fields unless
the wearable's total is longer. When the owner says they slept longer, trust them.

**Always a live read.** The marker file only says whether today's check was already sent; it never replaces the
read. A saved script or cached step that only checks the marker and never queries the wearable is not allowed.
Every run where the marker is not today (and the later silent recheck) pulls last night's sleep live from the
wearable (sleep sessions and stages, resting heart rate, overnight HRV), writes the body data and the day's body
note, publishes the app, and only then writes today's date to the marker.

**When it stays silent.** Silent if the owner is not up yet or the night has not synced (it tries again on the next run), if today's check was already sent, or if there is no new night.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/fitness-coach/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
