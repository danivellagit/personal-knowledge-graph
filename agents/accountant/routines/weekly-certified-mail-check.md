---
name: Weekly certified-mail check
agent: accountant
slug: weekly-certified-mail-check
schedule: "0 9 * * 1"   # cron in the owner's timezone; timing flexible +-15 min unless stated
status: suggested     # suggested (not created on any runner) | enabled | paused
requires: [a certified-mail inbox the owner can open in a browser]
created:              # YYYY-MM-DD, the day it is created on the runner
runner_id:            # the routine's id or folder on the runner, filled when created
---

<!-- A generic routine spec shipped with the template. When the owner creates it on a runner, keep this
     file as its mirror: same schedule and status, the saved prompt below (agents/README.md, rule 9). -->

**Intent.** Once a week, read the owner's certified-mail inbox (read only): everything new since the last check
plus anything unread, ignoring plain acceptance and delivery receipts. For each message that matters (tax
authority, collection agency, social security, courts, lawyers, chamber of commerce, official notices,
suppliers), open the attachments and note sender, date, amounts, deadlines and what must be done in
`deadlines.md`.

**Login.** The login method is on record in the owner's vault (name only, never the value). A routine cannot
enter credentials: if the session is closed it asks the owner to sign in.

**Read only.** It never sends, deletes or moves anything, and never pays or files.

**When it stays silent.** Silent when nothing new and actionable arrived; otherwise two or three sentences.

**Repo.** If it writes to the repo it pulls first and commits + pushes only its own paths at the end
(agents/README.md, rule 7); anything it learns goes to `agents/accountant/memory.md` or the right graph node.

**Saved prompt.** (written here, verbatim or as a faithful summary, when the routine is created)
