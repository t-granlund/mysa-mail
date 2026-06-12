# DBOS Migration Plan — Mysa Mail 🧘‍♀️📧 → Durable Workflows

> **⚠️ STATUS: COMPLETE — DBOS has been fully removed.**
> This document is retained for historical reference. The migration was
> completed on 2026-05-28 by replacing DBOS with **honker** (v0.2.5),
> a SQLite-native task queue, scheduler, and transactional outbox.
> See `HONKER_ARCHITECTURE_ADR.md` for the current architecture.
>
> **Original status:** Proposed · **Author:** Richard (via code-puppy-2b49dc) · **Date:** 2026-04-23
> **Target app:** `mysa_mail` (FastAPI 0.115 + SQLAlchemy async + Python 3.11+)
> **Deployment target:** DBOS Cloud (Conductor-enabled)

---

## 0. TL;DR

Mysa Mail is a **textbook DBOS candidate**. The repo already has:

- A `mysa_mail/workflows/` package with three classes — `ApprovalWorkflow`,
  `SubscriptionManager`, `AutomationHandler` — that literally contain the comment
  `# In production, this would use the database`. They are in-memory today and
  need durability *anyway*. DBOS replaces that "someday" TODO with a production
  primitive.
- A FastAPI app (`mysa_mail/main.py`) with a clean `create_app()` factory —
  DBOS integrates with `DBOS(fastapi=app)` in one line.
- Async SQLAlchemy (SQLite dev / Postgres prod) that composes cleanly with
  DBOS's own Postgres system database (separate schema, no conflict).
- External API dependencies (Microsoft Graph, CalDAV, AI reply service) that
  are naturally fallible → step-level retry and resume is high-value.

**We migrate in 5 phases over ~1–2 weeks of focused work.** Each phase lands
as its own PR, is independently revertible, and each phase produces working
software at the end. Phase 1 is literally additive — zero behavior change.

---

## 1. Context — what DBOS gives us

| DBOS primitive | What it does | Mysa Mail use |
|---|---|---|
| `@DBOS.workflow` | Durably executes an async function. State checkpointed to Postgres at every step. Auto-resumes on crash/restart. | Whole-email-triage flow, approval lifecycle, subscription lifecycle |
| `@DBOS.step` | Marks a unit inside a workflow. Executed at-least-once, result memoized. Auto-retry on failure. | Each Graph API call, each AI classification, each mailbox write |
| `@DBOS.transaction` | Runs inside a single Postgres transaction atomically with workflow state. | Bucket assignments, rule-engine change_sets, subscription status writes |
| `DBOS.set_event` / `DBOS.get_event` | Durable key/value events a workflow can emit/receive. | Human-in-the-loop approval (user clicks button → event → workflow resumes) |
| `DBOS.sleep(duration)` | Durable sleep — survives restarts. | 7-day approval expiry, retry-with-backoff, scheduled brief generation |
| `@DBOS.scheduled(cron=…)` | Cron-based scheduled workflows. | Daily brief generation, periodic subscription-engagement re-scoring |
| Conductor dashboard | Live UI: list every running workflow, pause/resume/cancel, inspect state. | Ops visibility for every email you triage |

The "why this is not just Celery" answer: **exactly-once semantics with zero extra
infra.** No Redis/RabbitMQ, no separate scheduler service. The same Postgres that
already stores `InboxIndex` now also stores workflow state. One moving part.

---

## 2. Current State — real code references

### 2.1 FastAPI entrypoint
`mysa_mail/main.py` lines 94–255 define `create_app()` with:
- `lifespan` context manager calling `await init_db()` on startup
- Rate limiting via slowapi, CORS, security headers middleware
- 12 routers mounted under `/api/v1`
- Health endpoints at `/`, `/health`, `/ready`, `/version`
- Global exception handler that sanitizes output

**Integration surface for DBOS:** add `DBOS(fastapi=app)` after `create_app()`
returns and register a `DBOS.launch()` in the lifespan startup block.

### 2.2 Existing "workflows" that are NOT durable

#### (a) `mysa_mail/workflows/approval.py` — `ApprovalWorkflow`
- State: `self._pending: dict[UUID, PendingApproval]` ← **in-memory, dies on restart**
- State machine: `PENDING → APPROVED | REJECTED | EXPIRED | CANCELLED`
- Expiration: lazy — only checked when someone reads (`_check_expirations()`)
- Comment on line 103: `# In production, this would use the database`

This is the **#1 DBOS candidate**:
- State machines + long timeouts + human-in-the-loop = DBOS's sweet spot.
- A pending approval is literally a workflow that's calling
  `DBOS.sleep(7 days)` waiting for `DBOS.recv("approve")` or the timeout.

#### (b) `mysa_mail/workflows/subscription_manager.py` — `SubscriptionManager`
- State: `self._cards: dict[UUID, SubscriptionCard]` ← **in-memory, dies on restart**
- Lifecycle: `PENDING_REVIEW → KEPT | UNSUBSCRIBED | BLOCKED`
- Line 33 comment: `# In production, this would use the database`
- `unsubscribe()` has real side-effects (eventually: click list-unsubscribe link, emit email)

**#2 DBOS candidate** — each subscription card is a long-lived workflow.

#### (c) `mysa_mail/workflows/automation_handler.py` — `AutomationHandler`
- Pure classification logic, no I/O. Not a workflow by itself.
- Called *inside* the larger triage pipeline — it becomes a `@DBOS.step` within
  the triage workflow. No standalone migration needed.

### 2.3 Implicit workflows (not in `workflows/`, but they ARE workflows)

| File | Why it's a workflow | Target DBOS shape |
|---|---|---|
| `api/routes/triage.py` (`TriageBatchRequest`, line ~45) | Apply N user decisions, each one mutates Graph + DB, partial failures possible | `@DBOS.workflow` over the batch; each decision = `@DBOS.step` |
| `classifiers/orchestrator.py` — `ClassificationOrchestrator.classify()` | Fans out to 5 signal detectors + aggregates + writes result | `@DBOS.workflow` with 5 `@DBOS.step` calls |
| `api/routes/brief.py` (19.9 KB — the big one) | Daily-brief generation: fetch, summarize, format, deliver | `@DBOS.scheduled(cron="0 7 * * *")` workflow |
| `services/graph_client.py` (28.9 KB) | Every outbound HTTP to Microsoft Graph | `@DBOS.step` wrappers around each method (retry + idempotency) |

### 2.4 Storage layer
`mysa_mail/storage/database.py` uses SQLAlchemy 2.0 async, `DeclarativeBase`,
and a global `_engine` / `_session_factory`. Dev = aiosqlite, prod = Postgres.

**DBOS compatibility:**
- DBOS uses its own Postgres database (separate from Mysa Mail's app DB) for
  workflow state. Set via `DBOS_SYSTEM_DATABASE_URL`.
- For `@DBOS.transaction` to work, we pass DBOS our SQLAlchemy engine so it
  runs workflow-state writes and app-state writes in the **same** Postgres
  transaction. This is the killer feature.
- SQLite in dev: DBOS still requires Postgres for its system DB. Dev story =
  run `docker compose` with a local Postgres OR `dbos postgres start`.

---

## 3. Phase Plan

Each phase is one PR against `main` (or against `wip/v1.2.0-snapshot`, TBD).
Phases 1–2 are non-invasive. Phases 3–5 progressively replace in-memory state.

### Phase 1 — Drop-in integration (1–2 hours) 🟢 Zero risk

**Goal:** Install DBOS, wire it to FastAPI, deploy to DBOS Cloud. No behavior
change. Nothing uses `@DBOS.workflow` yet.

**Changes:**

1. `pyproject.toml`: add `dbos = "^2.19"` to `[tool.poetry.dependencies]`.
2. `mysa_mail/main.py` — extend `lifespan` and `create_app()`:
   ```python
   from dbos import DBOS, DBOSConfig

   # In create_app(), after app = FastAPI(...)
   dbos_config: DBOSConfig = {
       "name": "mysa-mail",
       "system_database_url": settings.dbos_system_database_url,
   }
   DBOS(fastapi=app, config=dbos_config)

   # In lifespan startup, after await init_db():
   DBOS.launch()

   # In lifespan shutdown:
   DBOS.destroy()
   ```
3. `mysa_mail/config.py` — add `dbos_system_database_url: str` setting
   (Pydantic Settings), default to a local-dev Postgres URL. Read from env
   var `DBOS_SYSTEM_DATABASE_URL` in prod.
4. `.env.example` — document `DBOS_SYSTEM_DATABASE_URL`.
5. Add `dbos-config.yaml` at repo root (minimal, parallels `hello-python`):
   ```yaml
   name: mysa-mail
   language: python
   runtimeConfig:
     start:
       - uvicorn mysa_mail.main:app --host 0.0.0.0 --port ${PORT}
   system_database_url: ${DBOS_SYSTEM_DATABASE_URL}
   ```
6. README: add a "Running with DBOS (local)" section pointing at
   `dbos postgres start` for local dev Postgres.

**Verification:**
- `uv sync && uv run uvicorn mysa_mail.main:app` boots clean.
- `/health` returns 200 same as before.
- `dbos-cloud app deploy mysa-mail -d tygranlund-db-server` succeeds.
- Live app at `https://tygranlund-mysa-mail.cloud.dbos.dev/health` returns 200.

**What DOES NOT change:** any route, any business logic, any test. Phase 1 is
purely additive.

**Exit criteria:** Mysa Mail deploys to DBOS Cloud with zero functional deltas.
All 80%+ coverage tests still pass.

---

### Phase 2 — Pilot: durablize `ApprovalWorkflow` (1 day) 🟢 Low risk

**Why this first:** Highest value per line of code. Today approvals die on
restart (they're in a `dict`). Any restart of the server silently drops every
pending approval — a real user-visible bug. Fix it by making each approval its
own durable workflow.

**Changes:**

1. Add a new table `approvals` to `mysa_mail/storage/database.py`:
   ```python
   class ApprovalRecord(Base):
       __tablename__ = "approvals"
       id: Mapped[str] = mapped_column(String(36), primary_key=True)
       action: Mapped[str] = mapped_column(String(32))
       target_id: Mapped[str] = mapped_column(String(128))
       status: Mapped[str] = mapped_column(String(16))
       # ... fields from PendingApproval
       workflow_id: Mapped[str] = mapped_column(String(64), index=True)
   ```

2. Replace `ApprovalWorkflow` internals:
   ```python
   from dbos import DBOS

   class ApprovalWorkflow:
       @staticmethod
       @DBOS.workflow()
       async def run(approval: PendingApproval) -> PendingApproval:
           await ApprovalWorkflow._persist(approval)   # @DBOS.transaction
           try:
               # Wait up to 7 days for "approve" or "reject" event
               decision = await DBOS.recv("decision", timeout_seconds=7 * 86400)
           except TimeoutError:
               decision = {"status": "expired"}
           return await ApprovalWorkflow._finalize(approval.id, decision)

       @staticmethod
       @DBOS.transaction()
       async def _persist(a: PendingApproval) -> None: ...

       @staticmethod
       @DBOS.transaction()
       async def _finalize(approval_id: UUID, decision: dict) -> PendingApproval: ...

       # Public API unchanged:
       @classmethod
       async def create_approval(cls, ...) -> PendingApproval:
           approval = PendingApproval(...)
           DBOS.start_workflow(cls.run, approval, workflow_id=f"approval-{approval.id}")
           return approval

       @classmethod
       async def approve(cls, approval_id: UUID, user_id: str, note: str | None = None):
           DBOS.send(f"approval-{approval_id}", "decision",
                     {"status": "approved", "user_id": user_id, "note": note})
           return await cls.get_approval(approval_id)
   ```

3. The in-memory `self._pending` dict goes away. Reads hit the DB.
4. `api/routes/rules.py` (wherever approvals are referenced) — no API change;
   the class's public contract is preserved.

**Verification:**
- Existing approval unit tests all pass unchanged (we preserved the public API).
- New integration test: create an approval, kill the server mid-workflow,
  restart, approve it, assert it completes.
- Conductor dashboard shows one workflow per pending approval, with correct
  state + a live countdown to expiry.

**Exit criteria:** `ApprovalWorkflow` is fully durable. Server restart no
longer loses approvals.

**Rollback plan:** `git revert` the PR. Previous in-memory implementation
returns instantly; no data migration needed for rollback (new table is
additive).

---

### Phase 3 — `SubscriptionManager` + `InboxIndex` writes (2–3 days) 🟡 Moderate risk

**Goal:** Replace `SubscriptionManager._cards` in-memory dict with DB-backed
records. Wrap state transitions in `@DBOS.transaction` so they're atomic with
workflow checkpoints.

**Changes:**

1. New table `subscription_cards` mirrors `SubscriptionCard` Pydantic model
   (one row per card).
2. `SubscriptionManager` methods become:
   - `track_subscription` → `@DBOS.transaction` (upsert card + insert message sample)
   - `keep_subscription` / `unsubscribe` / `block_sender` / `update_frequency`
     → all `@DBOS.transaction`
3. `unsubscribe()` gets its own workflow that:
   - Calls `@DBOS.step` to hit the `List-Unsubscribe` URL (or Graph unsubscribe)
   - Retries with exponential backoff on network failures
   - Updates status only after successful unsubscribe
4. Tests: preserved. New tests for restart-mid-unsubscribe.

**Risks:**
- We're changing storage; existing in-process-only subscription data is
  ephemeral today, so there's nothing to migrate. Low data risk.
- `unsubscribe()` now has side effects (HTTP). In dev, mock with respx.

**Exit criteria:** All subscription state survives restarts. Unsubscribe
failures retry automatically. Zero test regressions.

---

### Phase 4 — Triage batch + classification orchestrator (2–3 days) 🟡 Moderate risk

**Goal:** Make the hot-path email-processing pipeline durable.

**Two targets:**

#### 4a. `classifiers/orchestrator.py` → `@DBOS.workflow`
- `ClassificationOrchestrator.classify(message)` becomes a workflow.
- Each signal detector (`ActionabilitySignal`, `AutomationSignal`,
  `DomainSignal`, `ReceiptSignal`, `SubscriptionSignal`) becomes a `@DBOS.step`.
- Signals run sequentially (or with `DBOS.start_workflow` fan-out if the
  benchmark shows it matters).
- `automation_handler.determine_action()` called at the end = another step.

**Win:** if classification fails mid-way on a large batch, we resume from the
last completed signal without re-fetching the email from Graph.

#### 4b. `api/routes/triage.py` → `TriageBatchRequest` handler becomes a workflow
- Batch handler = `@DBOS.workflow`
- Each decision = `@DBOS.step` (Graph move/delete + DB update)
- Errors collected in `TriageBatchResponse.errors` *and* surfaced to
  Conductor for ops visibility.

**Risks:**
- Behavior-affecting change: retries may cause duplicate Graph operations if
  steps aren't idempotent. We audit each Graph call for idempotency keys
  (Microsoft Graph supports `idempotency-key` header on most POSTs) and add
  them where missing.

**Exit criteria:** Batch triage of 1000 emails with a mid-batch network
failure resumes cleanly and completes without duplicate moves.

---

### Phase 5 — Scheduled workflows + production deploy (1–2 days) 🟢 Low risk

**Goal:** Add `@DBOS.scheduled` for Mysa Mail's natively-scheduled work.

**Targets:**

1. **Daily brief** (`api/routes/brief.py`):
   ```python
   @DBOS.scheduled(cron="0 7 * * *")  # 7am local
   @DBOS.workflow()
   async def generate_daily_brief_for_all_users() -> None:
       users = await get_active_users()         # @DBOS.transaction
       for user in users:
           await build_and_send_brief(user)     # @DBOS.workflow (child)
   ```

2. **Subscription engagement re-scoring** (nightly at 3am) — recompute
   `engagement_score` for all cards so low-engagement UI is accurate.

3. **Expired-approval cleanup** — no longer needed; Phase 2's `DBOS.recv`
   timeout handles this natively.

4. Production cutover:
   - Deploy to DBOS Cloud with Conductor hooked up.
   - Turn on `DBOS_CONDUCTOR_API_KEY` via the secrets UI.
   - Watch the Conductor dashboard during the first real email batch.

**Exit criteria:** Mysa Mail runs scheduled brief generation from DBOS Cloud
on the Conductor-monitored instance, nothing manual required.

---

## 4. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| DBOS 2.x API drift between now and Phase 5 | Low | Medium | Pin `dbos = "^2.19"` in pyproject; upgrade in a dedicated PR |
| Postgres required locally (no more SQLite-only dev) | High | Low | `scripts/dev-postgres.sh` using `dbos postgres start` or Docker Compose |
| Step idempotency bugs cause duplicate Graph writes | Medium | High | Phase 4 includes idempotency audit; use Graph `idempotency-key` headers |
| DBOS system DB + app DB share a Postgres → connection exhaustion | Medium | Medium | Separate pool sizes in `get_settings()`; monitor in Conductor |
| Test suite needs Postgres in CI | Certain | Low | GitHub Actions `services: postgres:17` block, ~30s extra CI time |
| Conductor subscription lapses and we lose ops UI | Low | Low | Workflows keep running fine without Conductor; only dashboard dies |

---

## 5. Checklist

Copy-paste into the PR description for each phase.

### Phase 1 ☐
- [ ] `dbos` added to `pyproject.toml`
- [ ] `DBOS(fastapi=app)` in `create_app()`
- [ ] `DBOS.launch()` / `DBOS.destroy()` in `lifespan`
- [ ] `dbos_system_database_url` added to `config.py` + `.env.example`
- [ ] `dbos-config.yaml` added at repo root
- [ ] README "Running with DBOS" section
- [ ] `uv run pytest` passes unchanged
- [ ] `dbos-cloud app deploy mysa-mail` succeeds
- [ ] Deployed `/health` returns 200

### Phase 2 ✅ (DB-backed durability, lazy-expiry + DBOS sleep watcher)
- [x] `PendingApprovalDB` table reused (already existed in `storage/database.py`)
- [x] `ApprovalWorkflow` rewritten as DB-backed (in-memory dict deleted)
- [x] `_approval_expiry_watcher` is `@DBOS.workflow` (durable `DBOS.sleep`)
- [x] `create_approval` calls `DBOS.start_workflow` for expiry timer (best-effort, falls back to lazy expiry on read)
- [x] DRY refactor: `approve` / `reject` / `cancel` collapsed to a shared `_review` state-machine helper
- [x] 11 unit tests covering durability across instances, state machine, lazy expiry, filters, stats
- [x] All existing approval tests still pass (mocked at the API surface; public contract preserved)
- [ ] Conductor dashboard shows live approvals — pending DBOS Cloud deploy (Phase 5 cutover)

*Design note:* the plan called for `DBOS.recv`/`DBOS.send` for human-in-loop. We instead chose **DB-as-source-of-truth + DBOS sleep timer for expiry only**. Same durability win, no signalling complexity, and the API still works in dev where DBOS isn't launched.

### Phase 3 ✅ (SubscriptionManager DB-backed)
- [x] `SubscriptionCardDB` schema extended with `payload` JSON column (full Pydantic model in one place; indexed columns kept as projections for query performance)
- [x] `SubscriptionManager` rewritten as DB-backed (in-memory `_cards` dict + `_cards_by_sender` index deleted)
- [x] DRY refactor: keep / unsubscribe / block collapsed onto a shared `_transition` helper
- [x] 9 unit tests covering durability across instances, state machine, case-insensitive lookups, filters
- [ ] `unsubscribe` is its own workflow with HTTP retries — *deferred:* current `unsubscribe()` is local-status only; the click-list-unsubscribe HTTP step doesn't exist yet (TODO noted in code)

### Phase 4 🟡 (Steps decorated; orchestrator workflow deferred)
- [x] All 5 signal detectors (`ActionabilitySignal`, `AutomationSignal`, `DomainSignal`, `ReceiptSignal`, `SubscriptionSignal`) are `@DBOS.step` — auto-retry + memoization when called inside a workflow; transparent passthrough otherwise
- [ ] `ClassificationOrchestrator.classify` is `@DBOS.workflow` — *deferred:* would require launching DBOS in every test (`@DBOS.workflow` raises if invoked without launch). Punted to a follow-up PR that wires SQLite system-DB launch into the test fixtures.
- [ ] Batch-triage handler in `triage.py` is `@DBOS.workflow` — *deferred:* same constraint. Note: current handler builds a `ChangeSet` but does not yet apply it to Graph, so retry semantics aren't load-bearing today.
- [ ] Idempotency audit of `graph_client.py` methods
- [ ] Graph `idempotency-key` headers added where needed
- [ ] 1000-email batch with mid-flight kill resumes cleanly

### Phase 5 🟡 (Scaffolding wired; daily-brief activation pending auth refactor)
- [x] `mysa_mail/workflows/scheduled.py` module created and side-effect-imported in `main.py` so DBOS sees the registrations at launch
- [x] `@DBOS.scheduled("0 3 * * *") rescore_subscription_engagement` — fully implemented, walks every card and re-computes `engagement_score` via the pure `compute_engagement_score(card)` function (idempotent, skips no-op writes)
- [x] `@DBOS.scheduled("0 7 * * *") generate_daily_briefs` — stub workflow logs a tick; activation requires service-principal auth (currently each user's Bearer token drives the brief), which is out of scope for the DBOS migration itself
- [x] Expired-approval cleanup is now redundant with Phase 2's durable expiry watcher (no separate code path to delete)
- [ ] Conductor API key set in DBOS Cloud — *requires production deploy*
- [ ] First production batch observed live in Conductor — *requires production deploy*

---

## 6. Open Questions (for Tyler)

1. **Branch strategy:** land these PRs onto `main` or onto
   `wip/v1.2.0-snapshot` as part of the v1.2.0 release? (I'd pick `main`
   since Phase 1 is zero-risk and v1.2.0 is already busy.)
2. **Dev Postgres:** OK with requiring a local Postgres (via `dbos postgres
   start` or Docker Compose) for dev, or do we want a SQLite-only escape
   hatch that disables DBOS in dev? My take: keep prod and dev the same.
3. **Deploy name:** `mysa-mail` or `tyler-mysa-mail`? (Only matters for the
   DBOS Cloud URL.)
4. **Cutover:** do we run old + new in parallel behind a feature flag for a
   week, or cut over directly in Phase 2? I'd do direct cutover because the
   old `ApprovalWorkflow` is already losing data on every restart — any
   change is strictly an improvement.

---

## 7. References

- DBOS Python SDK: https://docs.dbos.dev/python/reference/transactapi
- DBOS Cloud deploy: https://docs.dbos.dev/production/dbos-cloud/deploying
- Conductor dashboard: https://docs.dbos.dev/production/dbos-cloud/conductor
- Reference scaffolds in this workspace:
  - `~/dev/03-personal/dbos-workspace/hello-python` (FastAPI + 3-step workflow)
  - `~/dev/03-personal/dbos-workspace/hello-typescript` (Express + Drizzle)
- Live reference deploy: `https://tygranlund-tyler-hello-python.cloud.dbos.dev/`

---

*Authored by Richard 🐕 — authored on a rainy weekend in May 2025, sharpened
in April 2026 over Mysa Mail.*
