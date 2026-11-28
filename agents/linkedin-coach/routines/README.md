# Routines

One file per routine: `name`, `agent`, `schedule` (cron, the owner's timezone), `status`, `runs` (`once`), `writes`, `activations`, then the prompt, whole. The scheduled task on Grok or on the Mac is a copy of this file. Template: [`agents/_template/routines/_routine-template.md`](../../_template/routines/_routine-template.md).

```yaml
activations:
  - person: "[[_me]]"
    runtime: grok            # grok | claude-code | telegram | cron
    device: "Grok, the owner's account"
    task_id: <folder or task id there>
    since: YYYY-MM-DD
    status: active
```

Whoever turns a routine on or off updates its entry in the same session. A scheduled job with no file here does not exist. Every run leaves an activity in `../log/activities/`.
