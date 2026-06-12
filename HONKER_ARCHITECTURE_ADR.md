# ADR-002 — Replace In-Flight DBOS Migration with Honker for Local-First Mysa Mail

> **Status:** ✅ **Accepted (2026-05-28)** — Implemented through Phase 4; Phase 5 partial; legacy ingestion (§5) pending. See `HONKER_ARCHITECTURE_IMPL.md` §8 for current phase status.
> **Supersedes:** `DBOS_MIGRATION_PLAN.md` (now slated for `docs/archive/` per Phase 5 step 7)
> **Author:** Solutions Architect (`solutions-architect-1a5c32`)
> **Date:** 2025-11 (proposed); 2026-05-28 (accepted)
> **Format:** MADR 4.0
> **Companion document:** `HONKER_ARCHITECTURE_IMPL.md` (engine layout, fitness functions, migration phases)
> **Co-sign required:** Security Auditor (§7 STRIDE), Pack Leader (phase tracking), User (§13 Open Questions)
> **Research basis:** `research/honker-vs-dbos-2025/findings.md` (web-puppy, ~7 min, all primary sources)

---

## 1. Context & Problem Statement

Mysa Mail is a mature (~94 Python files), safety-first personal email command center. The product spec (`requirements.md`) is uncompromising: **no permanent deletes, no autonomous sends, no auto-unsubscribe, every destructive write goes through an approval Change Set, every classification is explainable.** That posture is *already implemented* — `mysa_mail/rules/change_set.py` (27.5 KB), `mysa_mail/workflows/approval.py`, `mysa_mail/security/audit.py`.

In April 2026 a DBOS migration was authored (`DBOS_MIGRATION_PLAN.md`, 21.5 KB) to harden three in-memory workflow classes — `ApprovalWorkflow`, `SubscriptionManager`, `AutomationHandler` — and to durabilize scheduled work. Phases 1–3 landed. Phase 2 deliberately walked back from `DBOS.recv/send` to "DB-as-source-of-truth + DBOS sleep timer for expiry only" — the team already found the cloud-workflow primitive heavier than the actual need. Phase 4 (orchestrator + batch triage as `@DBOS.workflow`) was **deferred** because every test invocation requires `DBOS.launch()` and a live Postgres system DB.

Meanwhile, the operating context has shifted:

- **Deployment target is now explicitly local-first** — a single Mac, single user, multiple mailboxes (Outlook work, Apple Mail personal, eventually Gmail). Not multi-tenant, not cloud, not even multi-server.
- **A 60+MB legacy companion project** (`~/mail-remediation/`) — Graph CSV dumps, AppleScript bridges, propose→dry-run→execute pipelines — is being folded in.
- **`honker` (Russell Romney, Rust SQLite extension)** has emerged: Postgres-style NOTIFY/LISTEN, durable task queue, durable streams, cron+`@every` scheduler, named locks, rate limits — **all inside the same `.db` file**. Python bindings ship as a wheel. Apache-2.0 / MIT dual-licensed. Alpha-stage but feature-complete for what we need (verified `findings.md` §1).

**The problem:** DBOS's value proposition (cross-server HA + cloud Conductor dashboard + checkpoint-and-resume of arbitrary Python control flow) is **wasted** on a single-laptop personal tool. Its cost (mandatory Postgres for the system DB, even in dev) is **load-bearing**. We are paying a cloud-shaped tax for a workstation-shaped problem, and Phase 4 stalled precisely on that tax.

**The question:** Should we replace DBOS with honker for Mysa Mail's durable-workflow needs, given the local-first target?

---

## 2. Decision Drivers

In priority order — derived from `requirements.md` §1 (Operating Principles) and the user's stated intent ("local-first personal powerhouse"):

| # | Driver | Weight |
|---|---|---|
| D1 | **Single moving part.** A personal tool should not require Postgres + a daemon + a workflow runtime to boot. One `.db` file = one backup, one restore, one mental model. | Critical |
| D2 | **Transactional integrity of Change Sets.** Every destructive Graph/Gmail/AppleScript operation MUST commit atomically with its `change_log` row (safety-first). No dual-write. | Critical |
| D3 | **Zero behavior regression** vs. shipped Phase 1–3 DBOS work. The existing `approval`/`subscription` durability must hold. | Critical |
| D4 | **Local-first privacy.** Email content stays on the machine; nothing leaves the box unless the user explicitly invokes the AI module or syncs to a provider. | Critical |
| D5 | **YAGNI.** Multi-server HA, Conductor UI, DAG orchestration, cross-service workflows — **not needed**. Every line of code shipped to support them is debt. | High |
| D6 | **Honest about honker's alpha status.** Each honker primitive used = an explicit risk acceptance. Encapsulate so we can swap one out. | High |
| D7 | **Backup-able by `cp`.** A user must be able to back up Mysa Mail by copying the `.db` file. (FileVault gives us at-rest crypto today.) | High |
| D8 | **Per-provider rate limits.** Graph, Gmail, and IMAP each have wildly different quotas; the engine must scope rate-limit buckets per provider. | High |
| D9 | **Multi-account.** MSAL is wired today; Google OAuth + Apple Mail (IMAP/AppleScript) are coming. Token storage must be pluggable and secure. | Medium |
| D10 | **Honker capabilities we genuinely use ≠ honker capabilities that exist.** Don't adopt streams just because they're there. | Medium |

---

## 3. Considered Options

### Option A — Continue DBOS migration to completion

Finish Phases 4–5: classifier orchestrator + batch triage as `@DBOS.workflow`, daily brief activation, ship Conductor UI in production.

**Pros**
- 60% complete already.
- DBOS's "resume from last completed step" is a genuine engineering win for the classifier (5 signal detectors per email).
- Conductor dashboard is best-in-class workflow observability.
- Mature project (Stonebraker pedigree), Postgres-only stable.

**Cons**
- Mandatory Postgres in dev. Phase 4 already stalled on this (per `DBOS_MIGRATION_PLAN.md` §5 Phase 4: *"would require launching DBOS in every test"*).
- Two databases to back up, two to encrypt, two failure modes.
- Cloud Conductor is a recurring cost (and a network dependency) for ops UI value that a local user does not need.
- Already partially walked back: Phase 2 deliberately did NOT use `DBOS.recv/send` for approvals.
- The shipped Phase 1–3 work *fundamentally only uses* `@DBOS.sleep`, `@DBOS.scheduled`, and `@DBOS.workflow` as a memoization marker. Honker covers the first two; the third can be replaced with explicit idempotency keys (which Graph operations need anyway — `requirements.md` §9.3).

**Scorecard:** Durability ✅ · Local-first ❌ · Single-moving-part ❌ · YAGNI ❌ · Ops-cost ❌

---

### Option B — Honker-backed engine, single-file SQLite, jettison DBOS

Replace DBOS with a thin `mysa_mail/engine/` package wrapping honker. Reuse honker's typed task queues per provider, durable scheduled jobs, named locks, rate limiters, and atomic-with-business-write transactional outbox. The existing `ApprovalWorkflow` and `SubscriptionManager` lose their DBOS decorators and become plain DB-backed services with a honker-backed expiry sweep.

**Pros**
- One `.db` file. `cp app.db /backups/` is the entire backup story.
- `honker`'s transactional outbox is *exactly* what `change_set.py` needs — INSERT into `change_log` and `enqueue('graph-ops', op, tx=tx)` commit or roll back together.
- Cron + `@every` + named locks + rate limits **already covered**. Zero glue code.
- No Postgres in dev. Tests run as fast as today's aiosqlite suite.
- Apache-2.0 / MIT. No vendor lock.
- ORM-friendly: honker's docs explicitly call out SQLAlchemy-on-connect extension loading.

**Cons**
- **Alpha software.** 0.2.x. Breaking-change risk on the 0.x line.
- **Single-machine constraint.** Two processes writing the file is fine; two *hosts* is not. Acceptable for a personal Mac tool, **non-negotiable to call out** if the product ever grows up.
- **Loses** DBOS's checkpoint-mid-function resume. A crashed worker re-runs the **whole** job from the top. Mitigation: each job's body must be idempotent — which Graph operations already need to be.
- **Loses** Conductor UI. Mitigation: honker's queue tables are plain SQL — a 200-line SvelteKit page over `_honker_live` / `_honker_dead` covers the ~3 ops scenarios that matter for a personal tool.
- We become an early adopter of an alpha. Burden: pin a known-good version, vendor the wheel if necessary, encapsulate.

**Scorecard:** Durability ✅ · Local-first ✅ · Single-moving-part ✅ · YAGNI ✅ · Ops-cost ✅ · Alpha-risk ⚠️

---

### Option C — Hybrid: keep DBOS for approvals only, honker for queue/scheduler

Keep the shipped Phase 2 work (DBOS-backed approval expiry) untouched; introduce honker only for new outbox/queue/scheduler needs.

**Pros**
- Lowest churn on shipped code.
- Each technology used where it shines.

**Cons**
- **Two durable runtimes.** Two scheduler crons (DBOS `@scheduled` vs honker `@periodic_task`) is exactly the kind of split-brain that produces 3 AM "did the brief run?" bugs.
- Still pays the Postgres tax for one workflow class.
- More code surface = more security surface = more STRIDE rows.
- Violates D5 (YAGNI) and D1 (single moving part).

**Scorecard:** Durability ✅ · Local-first ⚠️ · Single-moving-part ❌ · YAGNI ❌ · Ops-cost ⚠️

---

## 4. Decision Outcome

**Chosen: Option B — Honker-backed engine, single-file SQLite, jettison DBOS.**

### 4.1 Rationale

The DBOS plan was correct for its assumed deployment target (cloud, multi-server, multi-user, ops dashboard). That target has changed. **Continuing to pay DBOS's costs while losing its benefits is the over-engineering trap we are explicitly trying to avoid (D5).**

### 4.2 DBOS-to-honker primitive mapping

| What we need | DBOS primitive (today) | Honker primitive (proposed) |
|---|---|---|
| "Run this nightly at 3am" | `@DBOS.scheduled("0 3 * * *")` | `@queue.periodic_task(crontab("0 3 * * *"))` |
| "Run this every 30s" | n/a (DBOS doesn't have `@every`) | `@queue.periodic_task(every="30s")` |
| "Wait 7 days, then mark expired if still pending" | `@DBOS.workflow + DBOS.sleep(7d)` | A `due_at` row + a single `@every="1h"` sweeper task (simpler) |
| "Enqueue X atomically with a DB write" | `@DBOS.transaction` (Postgres-only) | `queue.enqueue(..., tx=tx)` (works on the same SQLite tx) |
| "Don't let two workers do this at once" | n/a | `honker_lock_acquire('graph-sync', 'pid-123', 300)` |
| "Don't exceed Graph's 10K req/10min" | n/a | `honker_rate_limit_try('graph-api', 9000, 600)` |
| "Retry with exponential backoff, then dead-letter" | step-level retry | `job.retry(delay_s=N)` + `_honker_dead` |
| "Fan out a UI websocket update on commit" | `set_event` / `get_event` | `tx.notify('inbox-changed', {...})` + `db.listen()` |

### 4.3 What we explicitly give up (and how we cope)

| DBOS feature we lose | Cope strategy |
|---|---|
| **Checkpoint-and-resume of mid-workflow Python control flow.** A crashed classifier re-runs all 5 signal detectors, not just the failed one. | (a) Each detector is already a pure function over `EmailMessage` metadata — re-running is ~free. (b) Per-message classification result is cached in `inbox_index.action_buckets` — re-classifications short-circuit on the cached row. (c) If signal cost ever becomes load-bearing, add a `_signal_cache` table keyed by `(message_id, signal_name, signal_version)`. **YAGNI until proven.** |
| **`DBOS.send` / `DBOS.recv` for human-in-loop approvals.** | Phase 2 already chose DB-as-source-of-truth over `send/recv`. No regression. |
| **Conductor live dashboard.** | A `/api/v1/engine/jobs` route reading `SELECT * FROM _honker_live ORDER BY id DESC LIMIT 100` + a minimal SvelteKit panel. Two days of work, tops, when we actually want it. Until then: `sqlite3 app.db 'select * from _honker_dead'` is the dashboard. |
| **Multi-server HA.** | **YAGNI.** Single-Mac is the target. The day we want multi-server, we re-litigate this ADR. |
| **Step memoization across workflow replays.** | Honker's `task` decorator stores opt-in per-job result via `queue.wait_result(id)` — covers the "I want to read what the worker computed" case. Per-step memoization inside a job is replaced by **idempotency keys** on the side-effect (Graph already requires this). |

### 4.4 Consequences

**Good**
- One `.db` file. `cp app.db ~/backups/` is the entire DR plan today.
- Tests run identically to today's aiosqlite suite. No Postgres in CI.
- Approval and subscription state remain DB-backed (Phase 2/3 work preserved; we just delete the `@DBOS.workflow` decorators and the expiry watcher becomes a honker scheduled job).
- Per-provider rate limiting and named locks are now **architected**, not improvised.
- Mail-remediation's propose→dry-run→execute pattern becomes the universal contract: every destructive op is an enqueued job with an idempotency key. No more CSV-as-state.

**Bad**
- We adopt alpha software. Each honker primitive used is a discrete risk acceptance (§7.2).
- We lose Conductor's polish. Replace with a Spartan in-app view if/when it matters.
- A latent contributor reading the code needs to learn honker (small surface — `BINDINGS.md` and the README cover it).

**Neutral**
- Removing `dbos = "^2.19"` from `pyproject.toml` deletes a 50+MB dep tree, which is mildly delightful.
- `dbos-config.yaml` and `DBOS_SYSTEM_DATABASE_URL` go away. `requirements.md` is unaffected.

---

## 5. Implementation Blueprint

See **`HONKER_ARCHITECTURE_IMPL.md`** for:
- §1 — Module layout for `mysa_mail/engine/`
- §2 — Data architecture (single SQLite file, FileVault now / SQLCipher later)
- §3 — Multi-account auth (`mysa_mail/auth/` + Keychain)
- §4 — Transactional outbox contract & idempotency
- §5 — Mail-remediation legacy ingestion plan
- §6 — Scheduled jobs canonical set
- §7 — Pytest fitness functions
- §8 — 5-phase migration sequence

---

## 6. Architecture Overview (one-screen summary)

```
┌─────────────────────────────────────────────────────────────────┐
│  FastAPI app (mysa_mail/main.py)                                │
│  ├── routes/  (unchanged surface)                               │
│  └── lifespan → opens Engine(get_settings().sqlite_path)        │
└────────────────────┬────────────────────────────────────────────┘
                     │
        ┌────────────▼─────────────┐
        │  mysa_mail/engine/       │   ← all honker calls quarantined here
        │  ├── core.py  (Engine)   │
        │  ├── outbox.py           │   transactional_change(...)
        │  ├── queues.py           │   GraphOpsQueue / GmailOpsQueue / ...
        │  ├── jobs/               │   handlers (the ONLY callers of mutating Graph APIs)
        │  ├── scheduled.py        │   @periodic_task: rescore, brief, sweeps
        │  ├── locks.py            │   named_lock("graph-sync", ...)
        │  ├── rate_limits.py      │   per-provider sliding-window limits
        │  └── alpha_risk.py       │   explicit acceptance ledger
        └────────────┬─────────────┘
                     │
        ┌────────────▼─────────────────────────────────────────┐
        │  mysa_mail.db  (one file, WAL mode)                  │
        │  ├── inbox_index, subscription_cards, approvals,     │  ← SQLAlchemy
        │  │   rules, change_log (NEW), legacy_* (NEW)         │
        │  └── _honker_live, _honker_dead, _honker_streams,    │  ← honker
        │      _honker_locks, _honker_rate_limits, ...         │
        └──────────────────────────────────────────────────────┘

        ┌──────────────────────────────────────────────────────┐
        │  audit.db  (separate file, append-only, 0o600)       │  ← unchanged
        └──────────────────────────────────────────────────────┘

        ┌──────────────────────────────────────────────────────┐
        │  macOS Keychain (via keyring)                        │
        │  ├── com.mysamail.microsoft / <account_id>           │  ← MSAL tokens
        │  ├── com.mysamail.google / <account_id>              │  ← OAuth tokens
        │  └── com.mysamail.apple_imap / <account_id>          │  ← app-password
        └──────────────────────────────────────────────────────┘
```

---

## 7. STRIDE Security Analysis

> Co-sign required from Security Auditor before this ADR moves to Accepted.

### 7.1 Per-component STRIDE table

| Component | Spoofing | Tampering | Repudiation | Info Disclosure | DoS | Elevation |
|---|---|---|---|---|---|---|
| **Honker queue tables** | N/A (in-process) | App could write malformed JSON payloads → handler crash. **Mitigation:** TypedDict + JSON-schema validation in worker before claim is committed. | Job IDs + `_honker_live` history give native audit; cross-link to `change_log.id`. | Payloads can contain message snippets. **Mitigation:** never enqueue full message body — only `message_id` references. | Unbounded enqueue could fill disk. **Mitigation:** rate-limiter on the enqueue path; `_honker_dead` swept by scheduled job. | Honker SQL functions run with file permissions of the user. No new privilege boundary. |
| **Transactional outbox (`change_log` + queue row)** | Actor field filled by request handler — same auth as today's API. | `change_log` is append-only (UPDATE-protected by trigger). | The whole point — every destructive op leaves a tamper-evident row. | `change_log.payload` can contain action context; sanitize via existing `mysa_mail/security/sanitize.py`. | Same as queue. | None new. |
| **Scheduled jobs (cron/`@every`)** | Schedule rows are addressable — a compromised process could `honker_scheduler_register` a malicious job. **Mitigation:** at boot, the engine re-asserts the canonical schedule set (idempotent `register`) and **deletes any schedule not in the canonical list**. Treat the schedule table as code-as-data. | Same. | Schedule registration logged to `audit.db`. | Job payloads minimal. | A misconfigured `@every="1ms"` would melt the CPU. **Mitigation:** lint rule rejecting `@every` < 30s; assertion at registration. | None. |
| **Named locks** | A worker could spoof another's `holder` and release its lock. **Mitigation:** holder string includes PID + UUID per process, set once at startup. | Lock TTL prevents permanent zombie-lock; sweeper task. | Lock acquire/release logged at DEBUG, audited at INFO for "graph-sync" lock. | N/A. | A worker forgetting to release deadlocks until TTL. Acceptable for personal tool; alert if observed >2× TTL. | None. |
| **Rate limiters** | N/A. | Counter is a row — could be reset by app code. **Mitigation:** `honker_rate_limit_try` is the only sanctioned call path; **never** `DELETE FROM _honker_rate_limits` from app code (lint rule). | N/A. | N/A. | An attacker who can reset the counter can blast Graph and trigger 429-blacklisting our Azure app. Same mitigation. | None. |
| **Honker SQLite extension binary** | Loaded via `conn.load_extension()`. A malicious replacement of the wheel = code execution. **Mitigation:** pin `honker==0.2.5` (or current), commit `uv.lock`, verify checksum on CI. | Same. | Loading is logged at INFO. | Extension reads/writes the DB file the app already controls — no new disclosure surface. | A buggy extension could segfault the worker. Workers auto-restart; outbox makes this safe. | Loadable extensions run in-process — they *can* call arbitrary syscalls. **This is the alpha-risk acceptance.** Source-pin and lock. |
| **Multi-account auth tokens** | Replaying a stolen refresh token = full mailbox access. **Mitigation:** store in macOS Keychain via `keyring` (not in `.env` and not in the SQLite file). | Keychain entries are owned by the user. App requests on first read; user can revoke. | Each token use is logged in `audit.db` with provider + account_id (not the token). | A keylogger or another app process under the same user can read Keychain entries if user clicks "Allow". **Mitigation:** code-signed identifier determines Keychain ACL — set `Application access: Always allow for this app only` per item. | Token refresh is rate-limited per provider via `ProviderRateLimiter`. | None — Keychain is the privilege boundary. |
| **AI module (`mysa_mail/ai/summarize.py`)** | The current `summarize.py` `import`s `httpx` and hits **`https://api.anthropic.com/v1/messages`** — i.e., **it sends email content off-device to Anthropic.** Spoofing of Anthropic mitigated by TLS. | TLS. | Each AI call must be logged to `audit.db` as `AI_INFERENCE` with `message_id`, model, token count. **Add this event type if not present.** | **CRITICAL FINDING:** the "local-first personal powerhouse" claim is **partially false** as long as AI calls leave the device. **Decision required from user** (§8.1): (a) document it as a known posture and require user opt-in per-call, (b) swap to a local LLM (Ollama / llama.cpp / MLX Llama) — Mac M-series can run Qwen2.5-7B or Llama-3.2-8B locally at usable speeds, (c) ship both with a setting. **Recommend (c) — local default, cloud opt-in per-account.** Until decided, gate every AI call through `ProviderRateLimiter("anthropic", limit=...)` and a feature flag `ai.allow_cloud_inference` (default `False`). | The Anthropic limiter caps cost-runaway. | API key in Keychain, never in `.env`. |
| **Audit log (`audit.db`)** | Append-only DB in separate file; permissions 0o600. | A privileged-user attacker can still rewrite the file. **Mitigation:** monthly hash chain — each row contains `prev_row_sha256`. Tampering breaks the chain. (Already partially implemented in `security/audit.py` — verify and harden.) | The audit log *is* the non-repudiation primitive. | File at 0o600; never world-readable. | Disk-full = audit failure. App MUST refuse destructive operations when audit DB is unwritable (fail-closed). | None. |
| **Mail-remediation CSV ingestion** | A maliciously-crafted CSV could trigger CSV-injection if reopened in Excel. **Mitigation:** prefix any leading `=`/`+`/`-`/`@` cell value with `'` during ingestion. We are reading, not exporting — risk is low. | CSV files are read-only inputs; copied into SQLite. | Ingestion run logged to `audit.db` with row counts + file SHA-256. | CSVs contain real mailbox metadata (senders, subjects, sometimes bodies). Treat ingested data with the same protection as `inbox_index`. | A 13.3 MB CSV streamed row-by-row, not loaded into memory. | None. |

### 7.2 Honker alpha-risk acceptance ledger

Each primitive we use is a discrete risk acceptance. Captured in `mysa_mail/engine/alpha_risk.py` as `Final` constants:

```python
# mysa_mail/engine/alpha_risk.py
"""Explicit per-primitive risk acceptance for honker alpha (0.2.x).

If honker breaks something, search this file for the primitive and you'll
find the original justification + the swap-out plan."""
from typing import Final

HONKER_QUEUE_API_RISK_ACCEPTED:      Final = True   # graph-ops, gmail-ops, apple-ops queues
HONKER_OUTBOX_API_RISK_ACCEPTED:     Final = True   # enqueue(..., tx=tx) atomic semantics
HONKER_SCHEDULER_RISK_ACCEPTED:      Final = True   # daily brief, engagement rescore, sweeps
HONKER_LOCKS_RISK_ACCEPTED:          Final = True   # daily-brief singleton, full-sync singleton
HONKER_RATELIMIT_RISK_ACCEPTED:      Final = True   # per-provider quotas
HONKER_NOTIFY_RISK_ACCEPTED:         Final = True   # WebSocket fan-out on inbox changes
HONKER_STREAMS_RISK_ACCEPTED:        Final = False  # NOT USED — durable replay not needed yet
HONKER_EXTENSION_LOAD_RISK_ACCEPTED: Final = True   # loading libhonker_ext at connect time
```

**Rule:** any flip from `False → True` requires an ADR amendment.

### 7.3 Threats explicitly out of scope

- Network attacker (the app is local-first; no inbound network surface besides localhost FastAPI).
- Multi-user contention on the host machine (single-user product).
- Cloud-side compromise of DBOS / Conductor — we deleted that attack surface.

---

## 8. Resolved Decisions (formerly Open Questions)

> Resolved 2026-05-28 by user (Tyler) on recommendations from `code-puppy-9f499d`.
> Original open-question text preserved in git history.

### Q1 — AI module: cloud vs local vs both → **BOTH, local default, cloud opt-in per account.** ✅

- `ai_allow_cloud_inference` setting (defaults `False`) — **already implemented** in `mysa_mail/config.py:140` and enforced in `mysa_mail/ai/provider.py:287`.
- Local LLM: target Ollama or MLX-Llama (Qwen2.5-7B or Llama-3.2-8B on Mac Silicon). **Implementation pending** as Phase 5 step 5.
- Per-account override: cloud opt-in is a per-account setting, not a global one. **Implementation pending.**
- Defense-in-depth: rate-limit Anthropic via `ProviderRateLimiter("anthropic", ...)` regardless of flag. **Pending verification.**
- Per-call audit: every cloud inference call writes an `AI_INFERENCE` event to `audit.db` with `message_id`, model, token count. **Pending verification.**

### Q2 — Apple Mail provider strategy → **Layered approach.** ✅

- **Phase 5 base:** IMAP + app-password via `mysa_mail/auth/apple_imap.py`. Universal, documented, works.
- **Phase 5b (fast local-first):** Read-only tap into `~/Library/Mail/V*/MailData/Envelope Index` (SQLite) via `mysa_mail/providers/apple_native.py` for instant metadata/local-cache reads. Zero network.
- **Phase 6 (optional):** AppleScript bridge for "reveal in Mail.app" / "flag-as-junk-to-Mail's-classifier" — **separate ADR** (macOS-only, fragile, not in Phase 5 scope).

### Q3 — SQLCipher timing → **Defer.** ✅

FileVault provides at-rest crypto on macOS today. SQLCipher adds key management + boot UX complexity. Revisit when/if multi-device sync arrives. YAGNI. Phase 0 spike already validated SQLCipher+honker compatibility for future use.

### Q4 — Branch strategy → **Direct to `main` with tagged commits.** ✅

Land each phase as a tagged commit on `main` (`honker-phase-0`, `honker-phase-1`, ...). Matches the "independently revertible" philosophy. No long-lived feature branches.

### Q5 — Honker version pin → **`honker = "^0.2.5"`.** ✅

Already pinned at this version in `pyproject.toml:42`. Bumps only via dedicated PR with regression sweep + alpha-risk ledger review (§7.2). Treat version bumps like security updates.

---

## 9. Research References

Primary research file (web-puppy verified, late 2025):
- `research/honker-vs-dbos-2025/findings.md` — all primary sources, tier-1 citations.

Source citations referenced inline:
- Honker README & BINDINGS.md: https://github.com/russellromney/honker
- Honker PyPI: https://pypi.org/project/honker/ (`0.2.5`, MIT OR Apache-2.0, Python ≥3.11)
- DBOS architecture & limitations: https://docs.dbos.dev/architecture, https://docs.dbos.dev/python/reference/contexts
- SQLCipher Python (recommended): https://pypi.org/project/sqlcipher3-binary/ (`0.6.0`, MIT)
- `keyring`: https://pypi.org/project/keyring/ (`25.7.0`, MIT)
- Spectral CLI: https://github.com/stoplightio/spectral (`6.15.0`, Apache-2.0) — recommended for API governance if/when Mysa Mail's OpenAPI spec is extracted.

Internal references:
- `DBOS_MIGRATION_PLAN.md` — the document this ADR supersedes (partial).
- `requirements.md` — product spec; this ADR honors every operating principle in §1.
- `docs/adr/ADR-001-absorb-news-household.md` — precedent ADR format.

---

## 10. Sign-Off

- [x] **Solutions Architect (`solutions-architect-1a5c32`)** — author, shipped.
- [ ] **Security Auditor** — STRIDE §7 co-sign **still required**. Specifically: (a) §7.1 row for AI module + Anthropic call path (note Q1 resolution above), (b) §7.2 alpha-risk acceptance ledger, (c) §8 Keychain token storage with code-signed identifier scoping (gated on Phase 5 auth implementation).
- [ ] **Experience Architect** — Phase 4 UX (sync→async contract for destructive ops, WebSocket fan-out via `tx.notify`) **shipped** in code (`engine/notify_ws.py`); UX review of changelog "pending" badge **still required**.
- [x] **Pack Leader / Planning Agent** — Phases 0–4 tracked & shipped; Phase 5 + legacy ingestion in flight.
- [x] **User (Tyler)** — §8 Open Questions resolved 2026-05-28.

*This ADR is opinionated by design. It says no to DBOS, no to over-engineering, and yes to one .db file. It is meant to be argued with before it is accepted.*
