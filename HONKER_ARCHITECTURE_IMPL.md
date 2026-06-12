# Honker Architecture — Implementation Blueprint

> **Companion to:** `HONKER_ARCHITECTURE_ADR.md`
> **Author:** Solutions Architect (`solutions-architect-1a5c32`)
> **Status:** ✅ **Accepted (2026-05-28)** — ADR-002 accepted; Phases 0–4 shipped, Phase 5 partial, legacy ingestion (§5) pending. See §8 for per-phase status.
>
> This document is the *how*. The ADR is the *why* and the *what*.
> Read the ADR first.

---

## Phase Status (as of 2026-05-28)

| Phase | Description | Status | Evidence |
|---|---|---|---|
| **0** | Verification & spike | ✅ Done | `honker = "^0.2.5"` in `pyproject.toml:42`; `email_brain.db` operational |
| **1** | Engine package (additive only) | ✅ Done | Full `mysa_mail/engine/` layout matches §1 (core, outbox, queues, locks, rate_limits, scheduled, migrations, notify_ws, alpha_risk); `change_log` table in `storage/database.py:304` |
| **2** | Scheduled jobs DBOS → honker | ✅ Done | `engine/scheduled.py` (7.7 KB); fitness function `tests/architecture/test_engine_contracts.py` asserts no `@DBOS.scheduled` remain |
| **3** | Approval expiry watcher → honker sweep | ✅ Done | Fitness function asserts no `@DBOS.workflow` remain in `workflows/scheduled.py` |
| **4** | Transactional outbox + Graph worker | ✅ Done | `engine/outbox.py` + `engine/jobs/graph_ops.py` (idempotency keys present); 4 destructive routes in `api/routes/messages.py` enqueue via `engine.graph_ops.enqueue`; zero direct `graph_client.move/categorize/flag` calls outside `engine/jobs/`; `api/routes/engine.py` exposes change_log status |
| **5a** | Delete DBOS dependency | ✅ Done | `dbos` removed from `pyproject.toml`; zero `import dbos` / `from dbos` anywhere in `mysa_mail/` |
| **5b** | AI cloud-inference gating | ✅ Done | `ai_allow_cloud_inference` in `config.py:140`; enforced in `ai/provider.py:287` |
| **5c** | Local LLM option (Ollama) | ✅ Done | `OllamaProvider` in `ai/provider.py:74`; default fallback when cloud disabled or unavailable. MLX-Llama optimization deferred. |
| **5d** | `mysa_mail/auth/` multi-account (MSAL + Google + Apple IMAP) | ⏳ Pending | No `auth/` dir yet — Phase 5 step 3 |
| **5e** | Cleanup: move `DBOS_MIGRATION_PLAN.md` to `docs/archive/` | ✅ Done 2026-05-28 | File moved via `git mv`. **Correction:** original Phase 5 step 2 instruction to "delete `workflows/scheduled.py`" was incorrect — that file retains the pure-logic functions (`rescore_subscription_engagement`, `generate_*_briefing`, `compute_engagement_score`) that `engine/scheduled.py`'s honker periodic_task decorators wrap. Architecture is intentional: scheduling in `engine/`, business logic in `workflows/`. |
| **5f** | Per-account cloud-AI opt-in override | ⏳ Pending | Per ADR §8 Q1 — currently global flag only; needs accounts model first (5d) |
| **5g** | `AI_INFERENCE` audit log emission | ✅ Done 2026-05-28 | `AuditedAIProvider` wrapper in `ai/provider.py` emits `AI_INFERENCE` events for every `complete()` call; `AI_INFERENCE_DENIED` events emitted on cloud-consent refusal. Prompt/response content NEVER logged — only SHA-256 hash + metadata. 4 new tests in `test_ai_provider.py`. |
| **6 (§5)** | Legacy ingest from `~/mail-remediation/` | ✅ Done 2026-05-28 | `mysa_mail/legacy/` module with 5 canonical targets (subscription_audit, rule_proposals, outlook_rules, folder_layout, personal_subscriptions). CLI: `mysa-mail legacy ingest [--dry-run]`. Idempotent via per-file SHA-256 in `legacy_ingest_runs`. 8 unit tests + verified E2E dry-run against real data (5,703 rows). |
| **7a (per ADR §8 Q2)** | Apple Mail `Envelope Index` SQLite reader | ✅ Done 2026-05-28 | `mysa_mail/providers/apple_native.py` — read-only `aiosqlite` access with `mode=ro&immutable=1`, newest-V-dir auto-detection, schema feature-detection. 13 unit tests with synthetic fixture. Note: this Mac has no `~/Library/Mail/` so live verification is pending a Mac with Mail.app data. |
| **7b (deferred, separate ADR)** | AppleScript bridge for native Mail.app interaction | ⏳ Deferred (draft ADR-003) | macOS-only, fragile. **Draft ADR-003** (`HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md`) landed 2026-05-28 with full alternatives analysis + 10-item 'leaves-Draft' checklist. Implementation blocked on Phase 5d (multi-account auth) + `engine/jobs/apple_ops.py` (does not yet exist). |
| **P1 (BUILD_GOALS)** | Land Group B/C uncommitted work (honker engine + refactors) | ✅ Done 2026-05-28 | Commits `a706e20` (Group B, additive, +3773 LOC: engine modules, ADRs, research, new tests) + `735b948` (Group C, refactors, +1542/-863: workflows/routes/services/AI/classifiers/storage rewired to engine.outbox). Zero `import dbos` remains. 425 tests pass (240 unit + 26 architecture + 159 integration). Two pre-existing teardown hangs (`test_apple_native.py`, `test_microsoft_oauth.py`) — NOT P1 regressions. |
| **P2 (BUILD_GOALS)** | Audit wiring: EMAIL_DELETE + EMAIL_MOVE emission | ✅ Done 2026-05-28 | Commit `b991fab`. `_emit_audit_safe` helper in `api/routes/messages.py` wired into move/archive/delete handlers (4 call sites). 5 unit tests + 4 architecture fitness tests = 9 net-new tests passing. AUTH_LOGIN absorbed by Phase 5d. EMAIL_SEND in `drafts.py` flagged for follow-up. |
| **P7 (BUILD_GOALS)** | ADR-003 AppleScript bridge draft | ✅ Done 2026-05-28 | Commit `70bfde7`. See row 7b above. |

---

## 1. Module Layout — `mysa_mail/engine/`

**The single non-negotiable design rule: every honker call is wrapped in our own module.** That gives one swap point if honker's alpha API drifts, and one place to read for code review. Enforced by a fitness function (§7).

```
mysa_mail/engine/
├── __init__.py            # public surface: get_engine(), Engine class
├── core.py                # Engine: opens the .db, holds the honker.Database singleton
├── outbox.py              # transactional_change(...) context manager
├── queues.py              # typed queue registry: GraphOpsQueue, GmailOpsQueue, AppleMailQueue, ...
├── jobs/
│   ├── __init__.py
│   ├── base.py            # JobHandler protocol, idempotency-key helpers
│   ├── graph_ops.py       # handler for Graph move/categorize/flag/rule-create
│   ├── gmail_ops.py       # handler for Gmail label/move/archive
│   ├── apple_ops.py       # handler for AppleScript-bridged Apple Mail ops
│   └── unsubscribe.py     # handler for List-Unsubscribe HTTP/mailto
├── scheduled.py           # @periodic_task definitions (rescore, brief, sweeps)
├── locks.py               # NamedLock context manager wrapping honker_lock_acquire
├── rate_limits.py         # ProviderRateLimiter (graph, gmail, anthropic-ai)
├── streams.py             # event streams for UI (inbox-changed, classification-done)
├── workers.py             # asyncio worker loops; one task spawned per queue at app startup
├── migrations.py          # idempotent setup: honker_bootstrap() + schema version pin
└── alpha_risk.py          # explicit per-primitive risk acceptance constants
```

### 1.1 `Engine` singleton (owned by FastAPI lifespan)

```python
# mysa_mail/engine/core.py
import honker
from mysa_mail.config import get_settings

class Engine:
    def __init__(self, db_path: str):
        self._db = honker.open(db_path)
        # CRITICAL: this is the same file SQLAlchemy uses. See §2.
        self.graph_ops    = GraphOpsQueue(self._db.queue("graph-ops"))
        self.gmail_ops    = GmailOpsQueue(self._db.queue("gmail-ops"))
        self.apple_ops    = AppleMailQueue(self._db.queue("apple-ops"))
        self.unsubscribes = UnsubscribeQueue(self._db.queue("unsubscribes"))

    @property
    def honker_db(self) -> honker.Database:
        """Escape hatch — prefer the typed queues above."""
        return self._db

    def close(self) -> None:
        self._db.close()

_engine: Engine | None = None

def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = Engine(get_settings().sqlite_path)
    return _engine
```

### 1.2 Typed queues (one per provider, statically known payload schemas)

```python
# mysa_mail/engine/queues.py
from typing import TypedDict, Literal
from mysa_mail.engine.alpha_risk import HONKER_QUEUE_API_RISK_ACCEPTED

class GraphMovePayload(TypedDict):
    op: Literal["move"]
    message_id: str
    destination_folder_id: str
    idempotency_key: str         # required — see §4
    change_log_id: str           # FK back into our change_log table

class GraphCategorizePayload(TypedDict):
    op: Literal["categorize"]
    message_id: str
    categories: list[str]
    idempotency_key: str
    change_log_id: str

GraphOpsPayload = GraphMovePayload | GraphCategorizePayload  # discriminated union

class GraphOpsQueue:
    def __init__(self, q):
        assert HONKER_QUEUE_API_RISK_ACCEPTED  # gate via runtime assert
        self._q = q

    def enqueue(self, payload: GraphOpsPayload, *, tx) -> int:
        """Enqueue atomically with caller's open business tx."""
        return self._q.enqueue(payload, tx=tx)

    def claim(self, worker_id: str):
        return self._q.claim(worker_id)
```

The typed wrappers turn honker's "JSON in, JSON out" surface into a discriminated union the type checker enforces. YAGNI-respecting structure — no Pydantic, no codegen, just `TypedDict`.

### 1.3 Per-provider rate limiter

```python
# mysa_mail/engine/rate_limits.py
class ProviderRateLimiter:
    def __init__(self, db, *, key: str, limit: int, window_s: int):
        self._db = db; self._key = key
        self._limit = limit; self._window = window_s

    def try_acquire(self) -> bool:
        row = self._db.execute(
            "SELECT honker_rate_limit_try(?, ?, ?)",
            [self._key, self._limit, self._window]
        ).fetchone()
        return bool(row[0])

# Module-level singletons, scoped per provider per account
GRAPH_LIMITER     = ProviderRateLimiter(db, key="graph-api",  limit=9000, window_s=600)
GMAIL_LIMITER     = ProviderRateLimiter(db, key="gmail-api",  limit=2400, window_s=60)
ANTHROPIC_LIMITER = ProviderRateLimiter(db, key="anthropic",  limit=50,   window_s=60)
```

Per-account isolation:
```python
GRAPH_LIMITER_PER_ACCOUNT = lambda acct: ProviderRateLimiter(
    db, key=f"graph-api:{acct}", limit=9000, window_s=600
)
```

Workers gate every outbound call: `if not GRAPH_LIMITER.try_acquire(): job.retry(delay_s=10)`.

### 1.4 Named locks (singleton-job guarantee)

```python
# mysa_mail/engine/locks.py
from contextlib import contextmanager

@contextmanager
def named_lock(name: str, holder: str, ttl_s: int = 300):
    db = get_engine().honker_db
    got = db.execute(
        "SELECT honker_lock_acquire(?, ?, ?)", [name, holder, ttl_s]
    ).fetchone()[0]
    if not got:
        raise LockHeldError(name)
    try:
        yield
    finally:
        db.execute("SELECT honker_lock_release(?, ?)", [name, holder])
```

Used by: daily-brief generator (only one process generates today's brief), full-mailbox-sync (only one Graph delta query at a time per account).

---

## 2. Data Architecture

### 2.1 The big call: one SQLite file (with caveats)

| Option | Verdict |
|---|---|
| **A. Single `mysa_mail.db`** — inbox_index, change_log, approvals, subscription_cards, `_honker_*` queue tables, audit log all live in one file. | ✅ **Chosen.** |
| **B. Per-account `mysa_mail-{account}.db`** — one DB per mailbox. | ❌ Rejected. Cross-account joins ("subscriptions seen across all accounts") become app-level; `inbox_index.account_id` does the same job with one file. |
| **C. Hybrid: one app DB + one audit DB** | ⚠️ **Adopted as augmentation.** `mysa_mail/security/audit.py` already uses a separate SQLite file. Keep that. Audit DB is append-only; isolating it makes tampering forensically detectable. |

### 2.2 Final layout on disk (under `~/Library/Application Support/MysaMail/` on macOS)

```
~/Library/Application Support/MysaMail/
├── mysa_mail.db              # SQLAlchemy + honker tables together
├── mysa_mail.db-wal          # WAL sidecar (honker recommends WAL mode)
├── mysa_mail.db-shm          # shared-memory index
├── audit.db                  # independent, append-only, separate process can read
├── audit.db-wal
└── cache/
    ├── attachments/          # content-addressed
    └── ai/                   # AI-summary cache (local-first concern, see ADR §7.1)
```

### 2.3 How `_honker_*` tables coexist with `inbox_index` etc.

Honker creates these tables on `honker_bootstrap()`: `_honker_live`, `_honker_dead`, `_honker_notifications`, `_honker_streams`, `_honker_stream_consumers`, `_honker_locks`, `_honker_rate_limits`, `_honker_schedules`, `_honker_results`. **All prefixed with `_honker_`** — no collision possible.

**Naming convention pin:** any table we add **must not** start with `_honker_`. Enforced by fitness function (§7).

### 2.4 SQLAlchemy + honker on the same connection

```python
# mysa_mail/storage/database.py — modified
from sqlalchemy import event
import honker

@event.listens_for(engine.sync_engine, "connect")
def _load_honker_extension(conn, _):
    conn.enable_load_extension(True)
    honker.load_extension(conn)
    conn.execute("SELECT honker_bootstrap()")
```

Every SQLAlchemy connection becomes honker-capable. We can `INSERT INTO change_log ...; SELECT honker_enqueue(...)` inside one SQLAlchemy transaction if we ever need to bypass the `Engine` typed wrappers (we shouldn't).

### 2.5 Encryption at rest — phased decision

- **Today (Phase 0–4):** rely on **macOS FileVault**. Transparent, free, AES-XTS for the entire `~/Library/Application Support` tree. Right answer for "single Mac, single user, threat = stolen laptop."
- **When sync/backup-off-device lands:** switch to **`sqlcipher3-binary`** (0.6.0+, MIT, actively maintained — `pysqlcipher3` is dead). **Smoke-test honker extension loading under SQLCipher** in Phase 0 (§8). Order of PRAGMAs matters: `key` first, *then* `load_extension`.
- **Key storage:** SQLCipher key goes into macOS Keychain via `keyring`. **Never** in `.env`.

---

## 3. Multi-Account Auth (`mysa_mail/auth/`)

Today: `mysa_mail/services/auth.py` is MSAL-only. Token cache is `msal.SerializableTokenCache` written to disk. Pattern is right but provider-locked.

### 3.1 Target structure

```
mysa_mail/auth/
├── __init__.py
├── base.py                 # AuthProvider protocol
├── microsoft.py            # MSAL-backed (move existing AuthService here)
├── google.py               # google-auth-oauthlib + refresh via google-auth
├── apple_imap.py           # IMAP-with-app-password (no token, just Keychain perms)
├── storage.py              # KeychainTokenStore + FileTokenStore (test-mode only)
└── manager.py              # AuthManager: resolves provider by account_id
```

### 3.2 `KeychainTokenStore`

```python
# mysa_mail/auth/storage.py
import keyring, json

SERVICE_PREFIX = "com.mysamail."

class KeychainTokenStore:
    def get(self, provider: str, account_id: str) -> dict | None:
        raw = keyring.get_password(f"{SERVICE_PREFIX}{provider}", account_id)
        return json.loads(raw) if raw else None

    def set(self, provider: str, account_id: str, token: dict) -> None:
        keyring.set_password(
            f"{SERVICE_PREFIX}{provider}", account_id, json.dumps(token)
        )

    def delete(self, provider: str, account_id: str) -> None:
        try: keyring.delete_password(f"{SERVICE_PREFIX}{provider}", account_id)
        except keyring.errors.PasswordDeleteError: pass
```

**MSAL token cache replacement:** subclass `msal.SerializableTokenCache` so `find/add/modify/remove` operations serialize to Keychain after each write. Drop the on-disk token cache file entirely. The existing atomic-write logic in `services/auth.py` is no longer needed — Keychain provides atomicity.

### 3.3 Apple Mail — three options

| Option | When to use |
|---|---|
| **IMAP + app-specific password (Keychain)** | iCloud Mail with a `keyring`-stored app-specific password. Works for read/move/categorize via IMAP keywords. **No AppleScript dependency.** |
| **AppleScript bridge** | When the user has multi-account Apple Mail with complex local rules. Requires Automation permission grant. Bridge logic would port from `mail-remediation/personal-mail/` (currently empty). |
| **EventKit-style native** | Not available — Mail.app does not expose a public API. |

**Recommend: start with IMAP+app-password. AppleScript bridge is a Phase-4 optional follow-up.**

---

## 4. Transactional Outbox Contract

### 4.1 The contract

**Every Graph/Gmail/Apple destructive operation MUST go through `transactional_change(...)`. Period.**

Enforced via fitness function that greps for direct calls to `graph_client.move_message` etc. from anywhere outside `mysa_mail/engine/jobs/`.

### 4.2 The primitive

```python
# mysa_mail/engine/outbox.py
from contextlib import contextmanager
from mysa_mail.storage.database import ChangeLogDB
from mysa_mail.engine.core import get_engine

@contextmanager
def transactional_change(*, action: str, target_id: str, actor: str):
    """Open one honker transaction. Use it to:
      1. write the ChangeLog row (the audit trail)
      2. enqueue the side-effect job (the deferred work)
      Both commit together, or neither does."""
    db = get_engine().honker_db
    with db.transaction() as tx:
        cl_id = _insert_change_log(
            tx, action=action, target_id=target_id,
            actor=actor, status="pending"
        )
        yield tx, cl_id
        # caller has done their enqueue(..., tx=tx) by now
```

### 4.3 Caller pattern (replaces `await graph_client.move_message(...)`)

```python
with transactional_change(action="graph.move", target_id=msg_id, actor=user) as (tx, cl_id):
    engine.graph_ops.enqueue({
        "op": "move",
        "message_id": msg_id,
        "destination_folder_id": folder_id,
        "idempotency_key": f"move-{msg_id}-{folder_id}",
        "change_log_id": cl_id,
    }, tx=tx)
# Returns immediately. The actual Graph call happens in the worker.
# Crash between enqueue and execute: next worker launch picks the row up.
# Graph 429: honker retries with exponential backoff.
# Retries exhaust: row moves to _honker_dead, change_log flipped to "failed".
```

### 4.4 Worker idempotency pattern

```python
# mysa_mail/engine/jobs/graph_ops.py
async def handle_move(job, payload: GraphMovePayload):
    cl_id = payload["change_log_id"]
    idem  = payload["idempotency_key"]
    async with get_session() as session:
        existing = await session.execute(
            select(ChangeLogDB).where(
                ChangeLogDB.idempotency_key == idem,
                ChangeLogDB.status == "applied"))
        if existing.scalar_one_or_none():
            job.ack(); return                              # already done

        if not GRAPH_LIMITER.try_acquire():
            job.retry(delay_s=15, error="rate-limited"); return

    try:
        await graph_client.move_message(
            payload["message_id"],
            payload["destination_folder_id"],
            idempotency_key=idem,                          # Graph header
        )
    except GraphPermanentError as e:
        await _mark_failed(cl_id, e); job.ack(); return    # don't retry permanents
    except GraphTransientError as e:
        job.retry(delay_s=60, error=str(e)); return

    async with get_session() as session:
        cl = await session.get(ChangeLogDB, cl_id)
        cl.status = "applied"; cl.applied_at = datetime.now(UTC)
    job.ack()
```

After `max_attempts=5`, the row drops into `_honker_dead`. A scheduled `@every="5min"` sweeper transitions the matching `change_log` row to `failed` and surfaces it in the UI's dead-letter view.

### 4.5 What this contract kills

- Mail-remediation's pattern of `*_report.dryrun.csv` + `*_report.csv`. **Dry-run** = `SELECT * FROM _honker_live WHERE queue='graph-ops' AND state='pending'`. **Execute** = let the workers run. **Validation** = the existing `change_log` table.
- "Did we forget to apply that move?" — the queue is the source of truth.
- "We retried and now there are duplicate moves" — `idempotency_key` UNIQUE constraint on `change_log`.

---

## 5. Mail-Remediation Legacy Data — Ingestion Plan

**Goal:** import the valuable structured data from `~/mail-remediation/outlook-remediation/` on first run; throw away the noise.

### 5.1 First-class tables (import → `mysa_mail.db`)

| Source file | New table | Why |
|---|---|---|
| `graph_clean_subscription_audit.csv` (184 KB) | `legacy_subscription_audit` | Historical "what we found" baseline for SubscriptionManager. Joined to `subscription_cards` by sender email. |
| `top_subscription_emails.csv`, `top_subscription_domains.csv` | (merged into above) | Same dataset, projections. |
| `sender_rule_proposal.csv` (52.8 KB) | `legacy_rule_proposals` | Pre-baked rule proposals — feed into the Change Set system as `status='ARCHIVED_PROPOSAL'`. |
| `current_inbox_rules_after_key_people_rules.csv` (~29 KB) | `legacy_outlook_rules` | Existing server-side Outlook rules. Critical: Mysa Mail's rule engine must not conflict. |
| `current_folder_layout_final.csv` (~35 KB) | `legacy_folder_layout` | Target folder taxonomy. Maps to `requirements.md` §4 buckets. |
| `mailbox_best_practices_architect_review.md` | (file copy) | Markdown — copy into `docs/legacy/`. Not a table. |

### 5.2 Throw-away (do NOT import)

- `message_move_dry_run_messages.csv` (9.7 MB) — already executed; result visible in current folder layout.
- `message_move_execution_report.csv` (5.0 MB) — historical execution log.
- `github_repair_*.csv` (~9 MB combined) — one-shot remediation artifacts.
- `graph_subscription_messages.csv` (13.3 MB) — raw message dump; re-fetch fresh from Graph on demand.
- All `*.dryrun.csv` files — dry-run is now a queue.
- All `inbox-reaudit*/` folders — point-in-time audits, superseded.
- `inbox-review-app/` (HTML) — replaced by SvelteKit UI.

### 5.3 Ingestion implementation

```
mysa_mail/legacy/
├── __init__.py
├── ingest.py              # `mysa-mail legacy ingest --source ~/mail-remediation`
└── schemas.py             # SQLAlchemy models for the three legacy_* tables
```

CLI: `mysa-mail legacy ingest --source ~/mail-remediation [--dry-run]`. Idempotent — uses SHA-256 of input CSV as ingestion run key in `audit.db`. Re-running is a no-op.

### 5.4 The `~/mail-remediation/personal-mail/` directory

Empty except for a README. **Recommendation:** delete after Phase 2 ships; bridge code lives in `mysa_mail/auth/apple_imap.py` (and future `mysa_mail/providers/apple_native.py`).

---

## 6. Scheduled Jobs — Canonical Set

Defined in `mysa_mail/engine/scheduled.py`. **The boot path re-asserts this set and deletes any schedule not listed (STRIDE §7.1 mitigation).**

| Schedule | Cron / Interval | Body |
|---|---|---|
| `rescore_subscription_engagement` | `0 3 * * *` | Recompute `engagement_score` for all subscription cards (existing logic) |
| `generate_morning_briefing` | `0 7 * * *` | Build & persist morning brief |
| `generate_afternoon_briefing` | `0 13 * * *` | Build & persist afternoon brief |
| `generate_evening_briefing` | `0 20 * * *` | Build & persist evening brief |
| `sweep_approvals` | `@every="1h"` | Mark past-due pending approvals as expired |
| `sweep_dead_letter_to_change_log` | `@every="5m"` | Flip `change_log.status='failed'` for jobs in `_honker_dead` |
| `prune_notifications` | `0 4 * * *` | `db.prune_notifications(older_than_s=86400, max_keep=10000)` |
| `prune_results` | `0 4 * * *` | `SELECT honker_result_sweep()` |
| `prune_rate_limits` | `@every="1h"` | `SELECT honker_rate_limit_sweep(3600)` |

**Lint rule:** no `@every` shorter than 30 seconds (enforced by fitness function).

---

## 7. Fitness Functions (Pytest)

All under `tests/architecture/`. These are the **enforceable** parts of this ADR.

```python
# tests/architecture/test_engine_contracts.py
import ast, pathlib, re

ENGINE = pathlib.Path("mysa_mail/engine")
JOBS   = ENGINE / "jobs"

def test_honker_only_imported_in_engine():
    """Honker is alpha — quarantine its import surface to mysa_mail/engine/."""
    for py in pathlib.Path("mysa_mail").rglob("*.py"):
        if py.is_relative_to(ENGINE): continue
        text = py.read_text()
        assert "import honker" not in text, f"{py} imports honker outside engine/"
        assert "from honker" not in text,   f"{py} imports honker outside engine/"

def test_no_table_collides_with_honker_prefix():
    """Application tables must not start with _honker_."""
    import mysa_mail.storage.database as db
    for table in db.Base.metadata.tables:
        assert not table.startswith("_honker_"), \
            f"App table '{table}' collides with honker prefix"

def test_graph_destructive_calls_only_in_engine_jobs():
    """Direct Graph mutating calls must originate from engine/jobs/."""
    destructive = re.compile(r"\b(move_message|update_message|delete_message|create_rule)\(")
    for py in pathlib.Path("mysa_mail").rglob("*.py"):
        if py.is_relative_to(JOBS): continue
        if "engine" in str(py): continue
        if "tests"  in str(py): continue
        hits = destructive.findall(py.read_text())
        assert not hits, f"{py} calls Graph mutating method directly ({hits})"

def test_idempotency_key_required_on_graph_payloads():
    """Every GraphOps payload TypedDict must declare idempotency_key + change_log_id."""
    src = (ENGINE / "queues.py").read_text()
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if (isinstance(node, ast.ClassDef)
                and node.name.startswith("Graph")
                and node.name.endswith("Payload")):
            fields = {n.target.id for n in node.body
                      if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
            assert "idempotency_key" in fields, f"{node.name} missing idempotency_key"
            assert "change_log_id"  in fields, f"{node.name} missing change_log_id"

def test_no_dbos_imports_remain():
    """DBOS migration is reversed — no lingering imports."""
    for py in pathlib.Path("mysa_mail").rglob("*.py"):
        text = py.read_text()
        assert "from dbos"   not in text, f"{py} still imports dbos"
        assert "import dbos" not in text, f"{py} still imports dbos"

def test_scheduled_intervals_floor_30s():
    """No @every <30s schedules. Personal tool, not a real-time system."""
    src = (ENGINE / "scheduled.py").read_text()
    for m in re.finditer(r'every\s*=\s*[\'"](\d+)(s|ms)[\'"]', src):
        n, unit = int(m.group(1)), m.group(2)
        secs = n if unit == "s" else n / 1000.0
        assert secs >= 30, f"Schedule with {n}{unit} below 30s floor"

def test_alpha_risk_ledger_present():
    """If we use a honker primitive, accept its risk in alpha_risk.py."""
    risk = (ENGINE / "alpha_risk.py").read_text()
    for token in (
        "HONKER_QUEUE_API_RISK_ACCEPTED",
        "HONKER_OUTBOX_API_RISK_ACCEPTED",
        "HONKER_EXTENSION_LOAD_RISK_ACCEPTED",
    ):
        assert token in risk, f"Missing ledger entry: {token}"

def test_keyring_used_for_tokens_not_files():
    """No new on-disk token caches outside of test fixtures."""
    for py in pathlib.Path("mysa_mail/auth").rglob("*.py"):
        text = py.read_text()
        if "FileTokenStore" in text: continue  # test-only
        assert ("SerializableTokenCache" not in text) or ("Keychain" in text), \
            f"{py} uses on-disk MSAL token cache — must wrap with Keychain"
```

---

## 8. Migration Sequence — Replacing the DBOS WIP

Five phases. Phase 0 is verification-only (zero-risk). Phases scale risk linearly.

### Phase 0 — Verification & spike (½ day) 🟢 Zero risk

Do **before** writing any production code.

1. `uv add honker` in a throwaway branch. Confirm `honker.open(tmpfile)` works on macOS.
2. **Smoke test SQLCipher + honker compatibility** (the unverified item from research):
   ```python
   from sqlcipher3 import dbapi2 as sqlcipher
   conn = sqlcipher.connect("test.db")
   conn.execute("PRAGMA key='testkey'")
   conn.enable_load_extension(True)
   import honker; honker.load_extension(conn)
   conn.execute("SELECT honker_bootstrap()")
   ```
   Green → SQLCipher path is open for later. Red → stick with FileVault.
3. Build a 50-line spike: enqueue 1000 jobs in one tx, claim with one worker, kill mid-batch, restart, confirm all 1000 jobs complete exactly once.
4. Document spike findings as `research/honker-vs-dbos-2025/spike-notes.md`.

**Exit criteria:** Honker behaves as documented on this Mac. Spike notes filed.

---

### Phase 1 — Engine package, additive only (1–2 days) 🟢 Zero risk

**Goal:** Introduce `mysa_mail/engine/` *without changing any existing behavior*. DBOS still loaded, still scheduled. New engine runs in parallel, no jobs registered yet.

1. Create `mysa_mail/engine/` skeleton (§1).
2. `pyproject.toml`: `uv add honker`. Do NOT remove `dbos` yet.
3. Wire `Engine` into `mysa_mail/main.py` `lifespan` (open + close).
4. Load honker extension on every SQLAlchemy connect (§2.4).
5. Add `change_log` table to `storage/database.py` (additive migration).
6. Ship fitness functions in §7 — some skipped via `pytest.mark.xfail` for "not yet in scope" (e.g. `test_no_dbos_imports_remain`).
7. Verify all existing tests pass unchanged.

**Exit criteria:** App boots, honker is loaded, no behavior change. `test_outbox_integration.py` (both cases) passes.

**Rollback:** delete `mysa_mail/engine/`, drop `change_log` table. Nothing depends on it.

---

### Phase 2 — Migrate scheduled jobs from DBOS to honker (1 day) 🟢 Low risk

**Goal:** Move `rescore_subscription_engagement` + the three briefing schedules from `@DBOS.scheduled` to honker `@periodic_task`.

1. Add `mysa_mail/engine/scheduled.py` with honker periodic_task decorators.
2. Keep the *body* of each scheduled function 100% intact — only the decorator changes.
3. **Same-PR** delete the `@DBOS.scheduled` decorators from `mysa_mail/workflows/scheduled.py` (turn the file into plain async functions imported by `engine/scheduled.py`).
4. Run the rescore manually via CLI to verify behavior parity.

**Exit criteria:** Daily brief + nightly rescore fire on honker. No DBOS scheduled decorators remain.

**Rollback:** revert PR.

---

### Phase 3 — Migrate approval expiry watcher (½ day) 🟢 Low risk

**Goal:** Replace `_approval_expiry_watcher` (DBOS sleep-based) with a `@every="1h"` honker sweep that runs `_sweep_expirations()` already implemented in `workflows/approval.py`.

1. Add `sweep_approvals` to `engine/scheduled.py`.
2. Delete `_approval_expiry_watcher` and `_maybe_start_expiry_watcher` from `workflows/approval.py`.
3. `ApprovalWorkflow.create_approval` no longer starts a per-approval watcher. The hourly sweep handles it. (Going from per-approval workflows to a single sweep is a deliberate simplification — the lazy-on-read fallback in `get_approval` already covered the gap, this just makes the sweep proactive.)

**Exit criteria:** Approval expiry fires within 1 hour of the deadline. No `DBOS.workflow` decorators remain in `approval.py`.

---

### Phase 4 — Transactional outbox + Graph worker (2–3 days) 🟡 Moderate risk

**Goal:** Stand up the `graph-ops` queue + worker, route ALL destructive Graph operations through it. **This is the big win — what Mysa Mail has been missing.**

1. Implement `mysa_mail/engine/jobs/graph_ops.py`.
2. Refactor `services/email_service.py` and `services/graph_client.py` — every method that mutates Graph state is now invoked via `engine.graph_ops.enqueue(...)`. Route handlers return immediately ("queued") instead of awaiting Graph.
3. UI: WebSocket fan-out via `tx.notify('change-log-update', {...})` so the SvelteKit changelog page reflects status transitions in real time.
4. **Idempotency-key audit** of every Graph method (deferred Phase 4 item from `DBOS_MIGRATION_PLAN.md`).
5. Backfill: the queue starts empty; run `mysa-mail diagnose` to confirm clean state.
6. Enable fitness function `test_graph_destructive_calls_only_in_engine_jobs`.

**Risk:** UX changes — formerly-synchronous moves become async (return-when-queued). UI needs a "pending" badge on changelog rows. **Coordinate with Experience Architect** for the API contract change.

**Exit criteria:** 1000-message batch triage with mid-batch network failure resumes cleanly via queue retry. Zero direct calls to `graph_client.move_message` exist outside `engine/jobs/`. `change_log` is the source of truth.

---

### Phase 5 — Delete DBOS, finalize multi-account (2–3 days) 🟡 Moderate risk

**Goal:** Remove DBOS entirely. Land multi-account auth via Keychain.

1. `uv remove dbos`. Delete `dbos-config.yaml`, `DBOS_SYSTEM_DATABASE_URL` from `config.py` + `.env.example`.
2. Delete `mysa_mail/workflows/scheduled.py` (empty after Phase 2).
3. Implement `mysa_mail/auth/` per §3. `keyring`-backed token storage. Move existing MSAL logic into `mysa_mail/auth/microsoft.py`. Wire Google OAuth provider.
4. Add `ai_allow_cloud_inference` setting (defaults `False`), gate `summarize.py` behind it.
5. Decide & wire local-LLM option for AI summarization (Ollama / MLX). If deferred, fail-loud when cloud inference is invoked without the flag.
6. Enable fitness function `test_no_dbos_imports_remain`.
7. Update `README.md`, `DEPLOYMENT_GUIDE.md`. Move `DBOS_MIGRATION_PLAN.md` to `docs/archive/` with a note pointing at ADR-002.

**Exit criteria:** DBOS dependency gone. Gmail + MSAL accounts both work. AI module honors local-first default. All fitness functions pass without skips.

---

## 9. Cross-Document References

- **`HONKER_ARCHITECTURE_ADR.md`** — decision rationale, considered options, STRIDE security analysis, open questions, sign-off.
- **`DBOS_MIGRATION_PLAN.md`** — the document ADR-002 partially supersedes (will be moved to `docs/archive/` in Phase 5).
- **`requirements.md`** — product spec. Every operating principle in §1 is honored by this design.
- **`research/honker-vs-dbos-2025/findings.md`** — primary-source verification of every external claim in this blueprint.
- **`docs/adr/ADR-001-absorb-news-household.md`** — precedent ADR format.
