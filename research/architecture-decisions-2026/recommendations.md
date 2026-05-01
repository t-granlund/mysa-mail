# Recommendations — Mysa Mail Architecture Decisions

> Prioritized action items synthesized from the six topic deep-dives. Each item references the project artifacts that should change.

---

## Priority P0 — Update the active DBOS migration plan

**These corrections should land before Phase 5 of `DBOS_MIGRATION_PLAN.md` is finalized.**

### P0.1 — Correct the SQLite assumption

**File to edit:** `DBOS_MIGRATION_PLAN.md` §2.4 ("Storage layer") and §4 (Risk Register).

**Change:** the sentence "DBOS still requires Postgres for its system DB" is no longer true as of DBOS 2.10+ (Jan 2026). Update §2.4 to:

> DBOS 2.x supports both Postgres and SQLite for the system DB. By default (no `system_database_url` set), DBOS creates `sqlite:///[app_name].sqlite`. For dev: SQLite is recommended — no Docker needed. For production: Postgres is recommended for `LISTEN/NOTIFY` lower latency on `DBOS.recv` and scheduled-workflow wakeups. With SQLite, `use_listen_notify` must be `False` (forced by DBOS) and notifications fall back to a 1-second poll loop.

And in §4, lower the severity of "Postgres required locally" from "High likelihood, Low impact" to "Low likelihood, Low impact" — the SQLite path eliminates the local Postgres requirement entirely.

**Code change implied:** `mysa_mail/config.py` — make `dbos_system_database_url` default to `None` (which DBOS interprets as "use SQLite"). Document in `.env.example` that:
- Dev: leave unset → SQLite
- Prod: set to `postgresql://...` (same instance as app DB OK)

### P0.2 — Replace `@DBOS.scheduled` with `apply_schedules()`

**File to edit:** `DBOS_MIGRATION_PLAN.md` §3 Phase 5 example code.

**Change:** the planned `@DBOS.scheduled(cron="0 7 * * *")` decorator is **deprecated** as of DBOS 2.13+. New pattern:

```python
# In mysa_mail/workflows/scheduled.py
from datetime import datetime
from typing import Any
from dbos import DBOS

@DBOS.workflow()
def generate_daily_briefs(scheduled_time: datetime, context: Any) -> None:
    DBOS.logger.info("Generating daily briefs", scheduled=scheduled_time)
    # ... existing daily-brief logic
```

```python
# In mysa_mail/main.py lifespan startup, AFTER DBOS.launch()
from mysa_mail.workflows.scheduled import generate_daily_briefs, rescore_subscription_engagement

DBOS.apply_schedules([
    {
        "schedule_name": "daily-briefs",
        "workflow_fn": generate_daily_briefs,
        "schedule": "0 7 * * *",
        "context": "daily",
        "automatic_backfill": True,    # replay missed runs after downtime
    },
    {
        "schedule_name": "rescore-engagement",
        "workflow_fn": rescore_subscription_engagement,
        "schedule": "0 3 * * *",
        "context": "nightly",
        "queue_name": "scheduled_queue",  # if you want flow-control
    },
])
```

Benefits: schedules are managed in the DB (pause / resume / backfill at runtime), one schedule per user is feasible, and missed runs after downtime can be auto-backfilled.

### P0.3 — Document the `@DBOS.transaction` async limitation

**File to edit:** `DBOS_MIGRATION_PLAN.md` §4 (Risk Register), add a row:

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| `@DBOS.transaction` cannot decorate `async def`; Mysa Mail is async-SQLAlchemy throughout | Certain | Medium | Use `asyncio.to_thread(sync_transaction_fn, ...)` pattern from DBOS docs. Or use `@DBOS.step` for state-machine writes and accept that workflow-state and app-state are NOT atomic across the two DBs. Document the trade-off where used. |

This was implicitly hidden in Phase 4's "deferred" notes in the plan; bring it forward.

---

## Priority P1 — Add seven specific FastAPI hardening patterns

These are independent PRs, can be sliced over a few weeks. Implement in this order:

### P1.1 — Circuit breakers around `services/graph_client.py`

**Add to `pyproject.toml`:** `purgatory = "^3.0"` (or pybreaker — see `04-fastapi-hardening.md` for trade-offs).

**Pattern:** wrap each Graph API method with a per-upstream breaker. One breaker for `ms-graph`, one each for any future upstreams (CalDAV, OpenAI). Combine with `tenacity` retries — retry is the **inner** decorator.

**Validation:** unit test that opens the breaker by raising N times, then asserts subsequent calls fail-fast within 5ms.

### P1.2 — RFC 9457 problem-details error contract

**Files to edit:** `mysa_mail/main.py` (the global exception handler).

**Change:** wrap all error responses in `application/problem+json` shape with `type` / `title` / `status` / `detail` / `instance` fields. Add a `correlation_id` extension field.

**Reference:** RFC 9457 (https://www.rfc-editor.org/rfc/rfc9457).

### P1.3 — Correlation IDs

**Add to `pyproject.toml`:** `asgi-correlation-id = "^4.3"`.

**Change:** add as the outermost middleware (after CORS, before TrustedHost). Configure structlog processor to include `correlation_id` from contextvars in every log line. Ties P1.2 (correlation_id in errors) and observability together.

### P1.4 — Prometheus metrics

**Add to `pyproject.toml`:** `prometheus-fastapi-instrumentator = "^7.0"`.

**Change:** mount on `/metrics` (admin-protected). Emits request counts, latencies, status histograms by route. Pairs cleanly with DBOS's OTLP for unified observability.

### P1.5 — DBOS `Queue` for Graph rate limits

**Pattern:** declare a queue with explicit concurrency + rate limits to enforce Microsoft's 10000-req-per-10-min Mail.Read budget cleanly:

```python
from dbos import Queue
graph_queue = Queue("ms-graph", concurrency=20, rate_limit=10, period=1)  # 10 req/sec, max 20 in flight
```

Then enqueue Graph-call workflows on this queue rather than running them inline. Steps inside still get @DBOS.step retries.

### P1.6 — API versioning sunset headers

**Pattern:** when v2 routes start landing, add to v1 responses:

```python
response.headers["Deprecation"] = "true"
response.headers["Sunset"] = "Sun, 31 Dec 2026 23:59:59 GMT"
response.headers["Link"] = '</api/v2/triage/queue>; rel="successor-version"'
```

Reference: RFC 8594 (Sunset). Plus mark v1 routes with `deprecated=True` so OpenAPI shows it.

### P1.7 — Tenacity retries for non-DBOS async code

**Add to `pyproject.toml`:** `tenacity = "^9.0"`.

For async code OUTSIDE workflows (e.g. webhook handlers, ad-hoc scripts), use tenacity with `retry_if_exception_type` over `httpx.TimeoutException` and `httpx.NetworkError`. Inside workflows, use the built-in `@DBOS.step(retries_allowed=True)`.

---

## Priority P2 — Add iCloud calendar/reminders integration via CalDAV

### P2.1 — Calendar/Reminders client module

**New module:** `mysa_mail/services/icloud_caldav_client.py`.

**Implementation:**
- python-caldav v3.1.0 via the `caldav.aio` async API
- httpx-backed; lives in the existing `services/` package alongside `graph_client.py`
- Expose typed methods: `list_calendars()`, `fetch_events_in_range()`, `fetch_reminders_in_list()`, `create_reminder()`, etc.
- Wrap each external call in `@DBOS.step(retries_allowed=True, max_attempts=3)` so retries integrate with workflow durability
- Wrap with the per-upstream circuit breaker from P1.1 (`breaker.icloud-caldav`)

**Auth:** new env var `ICLOUD_APP_PASSWORD`. Document that it must be created at account.apple.com → Sign-In and Security → App-Specific Passwords. Apple Account must have 2FA enabled (per HT204397).

**Storage:** new SQLAlchemy table `calendar_events` (mirrors VEVENT fields with `etag` and `caldav_url` for delta-sync).

### P2.2 — Sync workflow

**New workflow:** `@DBOS.workflow async def sync_icloud_calendars()` that:
1. Loads each known calendar
2. Issues a WebDAV-Sync REPORT with the stored `sync_token`
3. For each delta: upserts into `calendar_events`
4. Saves the new sync token

Schedule via `apply_schedules()` from P0.2: `schedule="*/5 * * * *"` (5 min) for active triage, or `0 * * * *` (hourly) for ambient awareness.

**Storage assumption:** Mysa Mail keeps SQLite as the app DB. CalDAV sync writes go through DBOS steps with idempotency keys (the calendar URL + ETag). Workflow checkpoints land in the DBOS system DB.

### P2.3 — Optional: iOS Shortcuts webhook for push

**New API route:** `POST /api/v1/webhooks/icloud-reminder-created`.

**Body:** `{ "reminder_id": "...", "list_id": "...", "title": "...", "due": "..." }`.

**Handler:** triggers an immediate CalDAV fetch for that reminder, bypassing the next scheduled sync.

**Setup deliverable:** ship a one-time `mysa-mail-reminder-push.shortcut` file that the user imports into Shortcuts.app on iPhone and configures as a Personal Automation triggered by "When a reminder is added" → "Get Contents of URL" with the user's Mysa Mail webhook.

---

## Priority P3 — If a Rust subsystem exists, plan its absorption

**Deliverable before any code:** a one-page **Rust Subsystem Inventory**:

```markdown
# Rust Subsystem Inventory — <name>

## Public surface
- HTTP endpoint A: GET /foo → returns Bar
- CLI subcommand B: `--baz` does X
- ...

## Storage owned
- Table `rust_state` (~N rows)
- File at /var/lib/rust/cache.json

## Inputs
- Microsoft Graph (mailbox tokens via env)
- iCloud CalDAV (...?)

## Operational quirks
- Retries every 30s on 5xx
- Caches results for 60s
- ...

## LoC
- Core logic: ~XXXX
- Tests: ~XXX
- Build/deploy/CI: ~XX

## Verdict (per `analysis.md` decision matrix)
- LoC < 2000? Yes/No
- I/O bound or CPU bound? ...
- Other consumers? ...
- → Big-bang rewrite OR Strangler Fig
```

### P3.1 — If big-bang rewrite is the verdict (likely)

1. Port the Rust integration tests to pytest as black-box tests calling the existing Rust binary
2. Implement the Python version in a feature branch
3. Set up a **diff harness:** for a captured week of real inputs (logged or replayed), run both implementations and assert equivalent outputs
4. Cut over with a feature flag (or for a single-user system, just deploy to staging first)
5. Decomm: delete the Rust crate, drop Rust from CI

### P3.2 — Do NOT introduce PyO3 just to "absorb" Rust

The temptation will be to wrap the Rust code with PyO3 and call it "absorbed." This:
- Doesn't reduce maintenance
- Adds wheel-matrix CI
- Keeps Rust expertise on the critical path
- Has all the costs of Rust with none of the simplification benefits

**PyO3 is for hot paths. If you don't have hot paths, don't use it.**

---

## Priority P4 — Defer, document, revisit

These are not actions today — they're decisions to acknowledge:

- **EventKit on a server** is permanently off the table. Don't revisit.
- **`pyicloud` and reverse-engineered iCloud Web APIs** are off the table. The maintenance burden makes them worse than CalDAV in practice.
- **Real-time CalDAV push** is not a thing on iCloud. The iOS Shortcuts webhook (P2.3) is the closest substitute.
- **Free-threaded Python (3.13t / 3.14t)** is not relevant for Mysa Mail today. Track the ecosystem; revisit when Mysa Mail has measurable GIL contention (likely never for an I/O-bound API).
- **DBOS Conductor** is excellent for ops visibility but optional. Adopt when you have multiple workflows running in production and want a dashboard. Don't pay for it before then.

---

## What NOT to do

| Anti-recommendation | Why |
|---|---|
| Don't refactor Mysa Mail to use Postgres for the app DB just because of DBOS | DBOS supports SQLite for the system DB now; you can keep SQLite for both DBs in dev, and even use Postgres for the system DB while keeping SQLite for the app DB in prod. The migration plan's `@DBOS.transaction` cross-DB atomicity benefit only applies when both are on the same Postgres — but you can adopt that selectively where it matters. Don't blanket-migrate. |
| Don't ship the iOS Shortcuts webhook without a CalDAV fallback | iOS Shortcut breakage = dropped reminders. CalDAV polling is the safety net. |
| Don't add PyO3 in anticipation of "performance needs" | YAGNI. Wait for measured contention. |
| Don't try to build a Mac companion app before the headless server works | Build the headless side fully first; the companion is an addition, not a foundation. |
| Don't run uvicorn `--workers > 1` with DBOS until you've understood the executor_id implications | Each worker is a DBOS executor; workflows are recovered by executor_id. With multiple workers behind one process supervisor, this can lead to surprises during restarts. Either run `--workers 1` with multiple containers, or read the DBOS multi-executor docs carefully. |

---

## Suggested PR order

A tight 6-PR sequence covering P0 + the highest-leverage P1 items:

1. **PR-A (DBOS plan corrections)** — update `DBOS_MIGRATION_PLAN.md` §2.4, §3 Phase 5, §4. Pure docs change, no code. Lands first.
2. **PR-B (apply_schedules)** — replace `@DBOS.scheduled` in `mysa_mail/workflows/scheduled.py` with `DBOS.apply_schedules()` in `main.py` lifespan. Tests updated.
3. **PR-C (RFC 9457 + correlation IDs)** — small, high-leverage middleware additions. Foundation for better observability.
4. **PR-D (circuit breakers + tenacity for `graph_client`)** — highest-impact reliability change. Test by mocking outages.
5. **PR-E (Prometheus + DBOS Queue rate limits)** — observability complete; rate limits enforce fair Graph budget.
6. **PR-F (CalDAV client + sync workflow)** — the new feature. Lands after the hardening foundation.

After PR-F, the system has both a hardened email pipeline and a working calendar/reminders sync. PRs G+ would then be: webhook for push, optional Mac companion, etc.

---

## Open questions for the human

1. Is the Rust subsystem hypothetical, or does it actually exist in a separate repo? The migration approach depends on real LoC.
2. Is there an iOS device in the user's hands? (Affects whether the Shortcuts push pattern is viable.)
3. Will Mysa Mail's prod target be DBOS Cloud (the migration plan's stated target) or self-hosted? (Affects Conductor choice and whether `dbos-config.yaml` is needed.)
4. Is the daily-brief feature a single-tenant (just one user's emails) thing today, or multi-tenant? (Affects the `@DBOS.scheduled` per-user schedule pattern.)
5. App-specific password for iCloud — is the user comfortable creating one? (Hard requirement for any CalDAV integration.)
