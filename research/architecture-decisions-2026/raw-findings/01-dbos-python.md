# DBOS Python SDK — Raw Findings (April 2026)

> Sources: docs.dbos.dev (Tier 1 — official) and github.com/dbos-inc/dbos-transact-py (Tier 1 — primary repo)
> Crawled: 2026-04 against latest DBOS 2.19.0

## Latest version & release cadence

GitHub: https://github.com/dbos-inc/dbos-transact-py — 1.3k stars, 61 forks

Recent releases (as of crawl):
| Version | Date | Notable changes |
|---|---|---|
| **2.19.0** | 2026-04-22 | Closure bug fix on Py 3.12+, in-memory worker concurrency, BackgroundEventLoop timeout, expose Portable Serializer |
| 2.18.0 | 2026-04-08 | Set Workflow Delay, Advisory Lock Timeout, paginate listing steps |
| 2.17.0 | 2026-03-31 | **`apply_schedules()` signature fix**, improved migrations, indexed operation outputs |
| 2.16.0 | 2026-03-24 | **Allow Scheduling to Queues**, Conductor improvements, Enqueue Workflows With Delay |
| 2.15.0 | 2026-03-12 | Support NullPool, `DBOS.asyncio_wait`, **pgSQL Client + tests**, improved scheduler |
| 2.14.0 | 2026-03-05 | **CockroachDB compatibility**, language interop, **warn on async transactions**, reduce async threading |
| 2.13.0 | 2026-02-19 | **Workflow Schedules (new API)** — `create_schedule` / `apply_schedules` |
| 2.12.0 | 2026-02-09 | Improved Cancel/Resume SQL, MAX_RECOVERY_ATTEMPTS semantics |
| 2.11.0 | 2026-02-04 | Polling duration config, max executor threads, console_log_level |
| 2.10.0 | 2026-01-26 | **SQLite Isolation Level**, alerting |

**Velocity:** ~1 minor release every 1–2 weeks. Active and healthy maintainer base (kraftp dominant, ~5–6 regular contributors). **No breaking changes since 2.x baseline** observable in changelogs.

## Key new finding: SQLite is now a first-class system DB option

From https://docs.dbos.dev/python/reference/configuration (current as of 2026-04):

> If no connection string is provided, DBOS uses a SQLite database: `sqlite:///[application_name].sqlite`

> `use_listen_notify`: Whether to use PostgreSQL LISTEN/NOTIFY (True) or polling (False) to await notifications and events. **Defaults to True in Postgres and must be False in SQLite.**

This **invalidates the assumption in `DBOS_MIGRATION_PLAN.md` §2.4** that "DBOS still requires Postgres for its system DB. Dev story = run docker compose."

Practical implications for Mysa Mail dev/prod story:
- **Dev:** can run pure SQLite for both app DB *and* system DB (no Docker, no `dbos postgres start`). Two SQLite files: `mysa_mail.sqlite` (app) and `mysa_mail-dbos.sqlite` (system).
- **Prod:** Postgres is still recommended — LISTEN/NOTIFY gives lower-latency wakeups for `DBOS.recv` / scheduled workflows than 1-second polling.
- **Mixed mode (the question):** SQLite app DB + Postgres system DB is supported. The `application_database_url` and `system_database_url` are independent connection strings. There is no FK between them and no requirement that they be the same engine.

## Deprecation alert: `@DBOS.scheduled` is deprecated

The `DBOS_MIGRATION_PLAN.md` Phase 5 uses `@DBOS.scheduled(cron=...)`. Per https://docs.dbos.dev/python/tutorials/scheduled-workflows the docs explicitly mark this as **"Decorator-Based Scheduling (Deprecated)"** at the bottom of the page.

The current pattern (introduced in 2.13.0, signature finalized in 2.17.0) is:

```python
from dbos import DBOS

@DBOS.workflow()
def my_periodic_task(scheduled_time: datetime, context: Any):
    ...

# At app startup (after DBOS.launch())
DBOS.apply_schedules([
    {
        "schedule_name": "daily-brief",
        "workflow_fn": generate_daily_briefs,
        "schedule": "0 7 * * *",
        "context": "daily",
        "queue_name": "scheduled_queue",  # optional; opt into flow-control
    },
    {
        "schedule_name": "rescore-engagement",
        "workflow_fn": rescore_subscription_engagement,
        "schedule": "0 3 * * *",
        "context": "nightly",
    },
])
```

Schedules are now **stored in the database** and can be paused/resumed/deleted/triggered/backfilled at runtime — `DBOS.pause_schedule`, `DBOS.resume_schedule`, `DBOS.delete_schedule`, `DBOS.trigger_schedule`, `DBOS.backfill_schedule(name, start, end)`, `automatic_backfill=True` flag.

**Key advantages over the deprecated decorator:**
1. Schedules can be created/modified at runtime (e.g. one schedule per customer)
2. `automatic_backfill=True` covers downtime — missed runs replay
3. Manageable from outside the app via `DBOSClient`
4. Survives code re-deploys atomically (`apply_schedules` is upsert-style)

## Step idempotency — production patterns

From https://docs.dbos.dev/python/tutorials/step-tutorial and workflow-tutorial:

**Guarantees (Tier 1 source — official docs):**
1. "Workflows always run to completion. If a DBOS process is interrupted while executing a workflow and restarts, it resumes the workflow from the last completed step."
2. "Steps are tried at-least-once but are never re-executed after they complete. If a failure occurs inside a step, the step may be retried, but once a step has completed, it will never be re-executed."
3. "Transactions commit exactly once."

**The retry contract:**
```python
@DBOS.step(retries_allowed=True, max_attempts=10, interval_seconds=1.0, backoff_rate=2.0)
def call_graph_api(...):
    ...
```
On exhaustion → `DBOSMaxStepRetriesExceeded`. If uncaught → workflow terminates → status `ERROR`.

**Critical implication for Mysa Mail:** because steps are at-least-once, every Graph API mutation **must** be idempotent. Microsoft Graph supports the `Idempotency-Key` header on POST/PATCH for many endpoints (e.g. message creation). For `move`/`delete` the operation is naturally idempotent since they target a specific message ID — repeating a move-to-folder against an already-moved message is a no-op (returns 200 or a soft 404).

**Workflow IDs as idempotency keys** (idempotency at the workflow level too):
```python
with SetWorkflowID("approval-{approval_uuid}"):
    DBOS.start_workflow(approval_workflow, ...)
```
Calling the same workflow ID twice executes once. This is the cleanest pattern for "exactly-once" semantics from outside the workflow, e.g. when the approval API is double-clicked by the frontend.

## FastAPI integration — production pattern

The DBOS docs show two integration shapes, both relevant:

**Shape A — `DBOS(fastapi=app)` (recommended):**
```python
from dbos import DBOS, DBOSConfig
from fastapi import FastAPI

app = FastAPI()
DBOS(fastapi=app, config=dbos_config)  # registers DBOS lifespan with FastAPI

@app.get("/")
@DBOS.workflow()
def my_handler(): ...
```

When you pass `fastapi=app`, DBOS hooks `app.router.lifespan_context` for you, so `DBOS.launch()` and `DBOS.destroy()` happen automatically with FastAPI's lifespan.

**Shape B — manual lifespan integration (when you have your own lifespan):**
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    DBOS.launch()
    DBOS.apply_schedules([...])  # register cron schedules here
    yield
    DBOS.destroy()

app = FastAPI(lifespan=lifespan)
DBOS(config=dbos_config)  # do NOT pass fastapi=app if you manage lifespan yourself
```

Mysa Mail is on Shape B (Phase 1 of `DBOS_MIGRATION_PLAN.md` §3 says "extend `lifespan`"). This is correct — the existing `await init_db()` happens before `DBOS.launch()`, which means the app DB is ready when DBOS starts polling/listening.

## SQLite app DB + Postgres system DB — supported

From the configuration reference:

> `application_database_url`: A connection string to your application database. This is the database in which DBOS executes `@DBOS.transaction` functions. **This parameter has the same format and default as `system_database_url`.**

> The application database (the database in which transactions run) **does not need to be the same database (or even on the same server) as your system database.**

So this combination IS supported:
```python
config: DBOSConfig = {
    "name": "mysa-mail",
    "system_database_url": "postgresql://...",   # DBOS workflow state
    "application_database_url": "sqlite+aiosqlite:///mysa_mail.sqlite",
}
```

**However** — the docs warn:

> At this time, DBOS does not support coroutine transactions. Decorating an async def function with `@DBOS.transaction` will raise an error at runtime.

This is the biggest gotcha for Mysa Mail: the existing async SQLAlchemy code (`mysa_mail/storage/database.py`) cannot be wrapped with `@DBOS.transaction` directly. The docs' workaround is:

```python
@DBOS.transaction()  # SYNC function
def example_insert(name, note):
    DBOS.sql_session.execute(...)  # sync SQLAlchemy session

@DBOS.workflow()
async def example_async_workflow(name, note):
    await asyncio.to_thread(example_insert, name, note)  # offload to thread pool
```

**Trade-off for Mysa Mail:** the "killer feature" of `@DBOS.transaction` (atomic commit of workflow state + app state in one Postgres tx) **only works when both DBs are the same Postgres instance**. With SQLite app DB + Postgres system DB, you lose that atomicity. You can still use `@DBOS.step` with normal async SQLAlchemy — you just don't get the cross-DB transactional guarantee.

**Recommendation:** for Mysa Mail prod, either:
- (a) Migrate app DB to the same Postgres instance as the system DB, run them in two schemas, get full atomic-commit benefits, OR
- (b) Keep SQLite app DB, accept that workflow checkpoints and app-DB writes are independent (potential for the workflow to checkpoint a step-completion before the app DB commits — usually fine because the step is idempotent, but it's a subtle correctness consideration).

The DBOS docs lean (a) by recommendation. For a single-tenant personal-assistant app that already runs on SQLite, (b) is acceptable if every step that mutates app state is idempotent or wrapped with its own ID-based dedup.

## Async transactions: warning was added in 2.14.0

Release notes 2.14.0 (2026-03-05): "Warn on Async Transactions" — DBOS now actively warns at runtime when you attempt to decorate an `async def` with `@DBOS.transaction`. This is a deliberate guardrail; the maintainers consider this a footgun.

## Connection pooling considerations

`sys_db_pool_size` defaults to 20. For Mysa Mail running on small instances (Fly.io, Railway), this can be excessive — combined with the app DB pool, you can exhaust Postgres connections. Tunable via:
```python
config["sys_db_pool_size"] = 5
config["db_engine_kwargs"] = {"pool_pre_ping": True, "pool_recycle": 3600}
```

`use_listen_notify=False` lets you avoid the LISTEN/NOTIFY connection (which holds one connection open continuously), at the cost of 1-second polling latency.

## Known limitations / caveats from docs

1. **Async transactions not supported** — sync only, must `asyncio.to_thread`.
2. **Scheduled workflows must be plain functions or `@staticmethod`** — not methods on instances. The `ApprovalWorkflow.run` in the migration plan uses `@staticmethod` for this reason — correct.
3. **`@DBOS.step` cannot call/start/enqueue workflows** — only workflows can do that. Steps may call other steps but the called step is "absorbed" into the calling step's checkpoint.
4. **Workflows must be deterministic.** Random numbers, current time, and external API calls must be wrapped in steps. The Mysa Mail orchestrator's signal-detector fan-out works because each detector is a `@DBOS.step` — confirmed in Phase 4 of the migration plan.
5. **Async workflows started in different ways have different event loops.** `DBOS.start_workflow_async(fn)` runs in caller's event loop; `queue.enqueue_async(fn)` runs in a new event loop. Important for any code that captures loop-bound state.
6. **Steps are checkpointed by position, not by hash.** Reordering steps in a deployed workflow breaks recovery for in-flight workflows. The "Upgrading Workflow Code" tutorial covers `enable_patching` and `application_version` strategies (linked from sidebar; see https://docs.dbos.dev/python/tutorials/workflow-versioning).

## Conductor (managed dashboard) — production observability

- Hosted at https://console.dbos.dev when using DBOS Cloud, or self-hostable.
- Connects via `conductor_key` config or `DBOS_CONDUCTOR_API_KEY` env.
- Loss of Conductor does not stop workflows from running (per docs and migration-plan risk register §4).
- Provides: per-workflow drilldown, step inspection, manual cancel/resume/fork/retry, queue depth, scheduled-workflow status.

## Cross-references

- Programming guide: https://docs.dbos.dev/python/programming-guide
- Workflows: https://docs.dbos.dev/python/tutorials/workflow-tutorial
- Steps: https://docs.dbos.dev/python/tutorials/step-tutorial
- Scheduling: https://docs.dbos.dev/python/tutorials/scheduled-workflows
- Configuration: https://docs.dbos.dev/python/reference/configuration
- Add DBOS: https://docs.dbos.dev/python/integrating-dbos
- Releases: https://github.com/dbos-inc/dbos-transact-py/releases
- Latest tag: 2.19.0 (2026-04-22)
