# DBOS Python SDK 2.x — `@DBOS.scheduled` vs `apply_schedules()` (April 2026)

> **Researcher:** web-puppy-2289fe · **Source pkg:** `dbos==2.19.0` (latest as of research)
> **Project context:** Mysa Mail uses `dbos = "^2.19"` (per `pyproject.toml`). Primary consumer: daily/3x-daily brief generation, retry-with-backoff, 7-day approval expiry.

---

## TL;DR

**Both APIs ship in DBOS 2.19 and both are current.** `@DBOS.scheduled` is *not* deprecated. `apply_schedules()` is a complementary, newer **runtime-mutable** schedule API — not a replacement.

| API | Mode | Where the schedule lives | Mutable at runtime? |
|---|---|---|---|
| `@DBOS.scheduled(cron)` decorator | Static, code-defined | In Python source (registered at import) | ❌ No — change cron → redeploy |
| `DBOS.apply_schedules([...])` | Dynamic, DB-backed | `dbos.workflow_schedules` table (system DB) | ✅ Yes — call again to atomically replace |

Use the **decorator** when the schedule is fixed and shipped with the code. Use **`apply_schedules`** when schedules are per-tenant, configured via UI/admin, or otherwise data-driven.

---

## 1. `@DBOS.scheduled(cron)` — confirmed current API

**Source:** [docs.dbos.dev — Workflows & Steps reference](https://docs.dbos.dev/python/reference/decorators) (Tier 1, official, fetched 2026-04-30)

```python
from datetime import datetime
from dbos import DBOS

@DBOS.scheduled('* * * * *')   # crontab: 5 or 6 fields (6th = seconds, optional)
@DBOS.workflow()
def example_scheduled_workflow(scheduled_time: datetime, actual_time: datetime):
    DBOS.logger.info("I run once per minute.")
```

Signature requirements:
- Function takes exactly two `datetime` parameters: `(scheduled_time, actual_time)`.
- Class methods must be `@staticmethod` (or use `@classmethod`) to satisfy this.
- Cron parser: `croniter` with `second_at_beginning=True` (DBOS variant). 5-field cron (minute-hour-dom-month-dow) works as expected; 6-field adds a leading **seconds** field.
- Implementation: `dbos/_scheduler_decorator.py` registers a poller thread per decorated function; on each tick it calls `start_workflow` with a deterministic workflow id derived from the scheduled time, giving exactly-once scheduling semantics across replicas.

---

## 2. `DBOS.apply_schedules(...)` — newer runtime API (also in 2.19)

**Source:** Inspected directly from `dbos-2.19.0.tar.gz` on PyPI (`dbos/_dbos.py` lines 2447–2534, `tests/test_scheduler.py`).

```python
from dbos import DBOS

@DBOS.workflow()
def daily_brief(scheduled_at, ctx):
    user_id = ctx["user_id"]
    ...

DBOS.apply_schedules([
    {
        "schedule_name": f"brief-{user_id}-morning",
        "workflow_fn": daily_brief,
        "schedule": "0 7 * * *",
        "context": {"user_id": user_id, "slot": "morning"},
        "automatic_backfill": False,
        "cron_timezone": "America/Los_Angeles",
        "queue_name": None,
    },
    # … more entries
])
```

### Key properties (from source inspection)

- **Atomic replace semantics.** Each call iterates the list; for every entry it does
  `delete_schedule(name)` followed by `create_schedule(...)` inside a single
  `engine.begin()` transaction. So calling `apply_schedules` twice with the same
  `schedule_name` *replaces* the prior definition — no duplicates.
- **Validation up front.** Raises `DBOSException` on:
  - Missing `schedule_name`, `workflow_fn`, or `schedule` keys
  - Invalid cron (`croniter.is_valid(..., second_at_beginning=True)`)
  - Workflow function not registered (must already be `@DBOS.workflow()`-decorated)
  - Use of a `DBOSConfiguredInstance` instance method (forbidden — class statics OK)
  - `queue_name` that hasn't been declared
- **Cannot be called from inside a workflow.** Raises `DBOSException` if invoked
  in workflow context (uses `snapshot_step_context` to detect).
- **Async variant:** `await DBOS.apply_schedules_async([...])` (just `asyncio.to_thread` wrapping the sync version — not natively async DB).
- **Client variant:** `DBOSClient(...).apply_schedules([...])` — same shape, callable from out-of-process management/admin code (without launching a full DBOS runtime).
- **Extra fields the decorator does not expose:**
  - `automatic_backfill: bool` — fire missed runs on resume
  - `cron_timezone: str` (IANA) — schedule in non-UTC timezone
  - `queue_name: str` — enqueue into a named DBOS queue rather than running directly
  - `context: Any` — arbitrary serialized payload passed to the workflow as the second positional arg (alongside `scheduled_at`)

### Companion management methods (also in 2.19)

```python
DBOS.list_schedules(status=..., schedule_name_prefix=...)
DBOS.get_schedule(name)
DBOS.pause_schedule(name)
DBOS.resume_schedule(name)
DBOS.delete_schedule(name)
DBOS.backfill_schedule(name, start, end) -> List[WorkflowHandle]
```

---

## 3. Decision rule for Mysa Mail

For Mysa Mail's documented use case in `DBOS_MIGRATION_PLAN.md` ("Daily brief generation, periodic subscription-engagement re-scoring"), the schedule is **fixed** and shipped with the application code — there's one pipeline per deploy, not one per user.

→ **Use the `@DBOS.scheduled` decorator.** It's simpler, version-controlled in source, and exactly matches the migration plan's listed primitive.

Switch to `apply_schedules()` *only if/when* per-user schedules are introduced (e.g. "user X wants their brief at 7am Pacific, user Y at 06:30 London"). At that point the schedules become data, not code, and `apply_schedules()` is the right fit because:
1. Schedules persist in the DBOS system DB and survive restarts without re-registration.
2. Atomic replace lets you regenerate the full schedule set from the user table on every config change.
3. `cron_timezone` per-entry is exactly what per-user delivery times need.

---

## 4. Sources & credibility

| Source | Tier | Currency | Notes |
|---|---|---|---|
| `https://docs.dbos.dev/python/reference/decorators` | 1 (official) | Live (fetched 2026-04-30) | Confirms `@DBOS.scheduled` signature and current status |
| `https://pypi.org/project/dbos/` | 1 (official) | `2.19.0` | Latest version on PyPI |
| `dbos-2.19.0.tar.gz` source (`dbos/_dbos.py`, `dbos/_scheduler_decorator.py`, `tests/test_scheduler.py`) | 1 (primary — source code) | Same release | **Authoritative**: confirms both APIs coexist; `apply_schedules` body inspected directly |
| `https://github.com/dbos-inc/dbos-transact-py` | 1 (official) | Active | Repo for cross-reference of changes / release notes |

**No deprecation notice for `@DBOS.scheduled`** found anywhere in the 2.19 source tree, docs, or PyPI page. The decorator and `apply_schedules` are designed to **coexist** — different ergonomics for different use cases.
