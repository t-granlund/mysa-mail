# Raw findings: DBOS scheduling vs launchd

## DBOS official docs

Source: https://docs.dbos.dev/python/tutorials/scheduled-workflows

Key extracted facts:

- “You can schedule DBOS workflows to run on a cron schedule.”
- “Schedules are stored in the database and can be created, paused, resumed, and deleted at runtime.”
- `DBOS.create_schedule` creates a schedule; `DBOS.apply_schedules` can atomically create/update static schedule sets at program start.
- Cron expressions are evaluated in UTC by default; `cron_timezone` can set an IANA timezone.
- Backfill section: “If a schedule was paused or your application was offline, you can backfill missed executions using `DBOS.backfill_schedule`.”
- “Already-executed times are automatically skipped.”
- “Alternatively, you can set `automatic_backfill=True` when creating a schedule so that missed executions are automatically backfilled whenever your application starts or a paused schedule is resumed.”
- “Under the hood, DBOS constructs an idempotency key for each scheduled workflow execution. The key is a concatenation of the schedule name and the scheduled time, ensuring each scheduled invocation occurs exactly once while your application is active.”
- The page separately has “Decorator-Based Scheduling (Deprecated)” for `@DBOS.scheduled`.

## DBOS source code inspection

Source: `dbos==2.19.0` PyPI source tarball.

### Dynamic scheduler automatic backfill

`dbos/_scheduler.py` dynamic scheduler loop:

```python
if schedule.get("automatic_backfill") and schedule.get("last_fired_at"):
    last_fired = datetime.fromisoformat(schedule["last_fired_at"])
    now = datetime.now(timezone.utc)
    if last_fired < now:
        backfill_schedule(dbos._sys_db, schedule["schedule_name"], last_fired, now)
```

Implication: automatic backfill requires both `automatic_backfill=True` and a previously recorded `last_fired_at`.

### Backfill mechanism

`backfill_schedule(sys_db, schedule_name, start, end)`:

- Loads schedule from DB.
- Converts `start` to configured `cron_timezone` or UTC.
- Uses croniter to enumerate next scheduled times until `next_time >= end`.
- Constructs workflow ID: `sched-{schedule_name}-{next_time.isoformat()}`.
- If workflow status does not already exist, enqueues workflow.
- Appends workflow ID to returned list either way.

### Decorator scheduler

`dbos/_scheduler_decorator.py`:

- Initializes cron iterator from `datetime.now(timezone.utc)` at process start.
- Sleeps until next future execution.
- Enqueues with workflow ID `sched-{function-name}-{next_exec_time.isoformat()}` if not already present.
- No persisted schedule row, no `last_fired_at`, no backfill scan.

## launchd manpage

Source: https://www.manpagez.com/man/5/launchd.plist/

Key extracted facts:

- `StartInterval`: “If the system is asleep, the job will be started the next time the computer wakes up. If multiple intervals transpire before the computer is woken, those events will be coalesced into one event upon wake from sleep.”
- `StartCalendarInterval`: “Unlike cron which skips job invocations when the computer is asleep, launchd will start the job the next time the computer wakes up. If multiple intervals transpire before the computer is woken, those events will be coalesced into one event upon wake from sleep.”

## Project context

`mysa_mail/workflows/scheduled.py` currently uses `@DBOS.scheduled("0 3 * * *")` and `@DBOS.scheduled("0 7 * * *")`. ADR-001 claims DBOS scheduled workflows with missed-run backfill replace launchd, but also includes a dual-mode table where local mode uses launchd.