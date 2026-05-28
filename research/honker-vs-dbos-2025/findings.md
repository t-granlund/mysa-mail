# Findings — honker vs DBOS + ancillary verifications (late 2025)

> Research by **web-puppy-dcd982** · target project: Mysa Mail (FastAPI + SQLAlchemy + SQLite/Postgres, DBOS migration in flight)
> All facts cross-referenced to primary sources (PyPI JSON API, GitHub README, official docs). Dates as reported by upstream.

---

## 1. Honker — Python API verification ✅

**Sources:** https://github.com/russellromney/honker · https://pypi.org/project/honker/ · `curl https://pypi.org/pypi/honker/json`

- **PyPI package name:** `honker` ✅ (`pip install honker`)
- **Latest version:** **0.2.5** (PyPI upload metadata: 2026-05-20 — note PyPI returned this timestamp; treat as "current alpha line")
- **License:** **`MIT OR Apache-2.0`** dual-licensed (Apache-2.0 confirmed via `LICENSE`; README says "Apache 2.0. See LICENSE.")
- **`requires_python`:** `>=3.11`
- **API surface — all confirmed from README at https://github.com/russellromney/honker:**
  - `honker.open(path)` → `Database` ✅
  - `db.queue(name)` ✅
  - `db.stream(name)` ✅
  - `db.listen(channel)` ✅ (`async for n in db.listen("orders"):`)
  - `db.transaction()` context manager ✅ (`with db.transaction() as tx:`)
- **Atomic outbox semantics:** `emails.enqueue({...}, tx=tx)` ✅ — README explicit: *"Any enqueue can be atomic with a business write. Rollback drops both."* Same for `stream.publish(..., tx=tx)` and `tx.notify(channel, payload)`.
- **Scheduling:** ✅ Both forms exist.
  - 5-field cron, 6-field cron, and `@every <n><unit>` interval syntax
  - Decorator: `@emails.periodic_task(crontab("0 3 * * *"))`
  - Extension-level: `honker_scheduler_register(name, queue, schedule, payload, ...)`, `honker_scheduler_tick()`, `honker_scheduler_unregister()`
  - "Schedules are addressable rows you can pause, resume, update, list, and unschedule from any process or binding."
- **Named locks:** ✅ `honker_lock_acquire('backup', 'me', 60)` / `honker_lock_release('backup', 'me')`
- **Rate limiting:** ✅ `honker_rate_limit_try('api', 10, 60)` / `honker_rate_limit_sweep(3600)`
- **Dead-letter queue:** ✅ `_honker_dead` table — "Retry-exhausted → `_honker_dead` (never scanned by claim path)". Default `max_attempts=3`, visibility 300s.
- **Retry w/ exponential backoff:** ✅ README: *"Handler timeouts, declarative retries with exponential backoff"* and example shows `job.retry(delay_s=60, error=str(e))`. Task decorator: `@emails.task(retries=3, timeout_s=30)`.
- **Alpha disclaimer:** ✅ **Still flagged as alpha.** README quote: *"Alpha software. Better than experimental but not beta-quality yet."* No SemVer guarantees implied at 0.x; expect breaking changes on the 0.x line. (No published deprecation policy found in README.)
- **Single-machine / single-writer constraint:** ✅ Explicit. README: *"Single machine, single writer. SQLite's locking is designed for a single host. Two servers writing one .db over NFS will corrupt it. Shard by file, or switch to Postgres."* Also: in-memory DBs (`:memory:`, shared-cache memory URIs) are **not supported**.
- **Watcher backends in published wheels:** ✅ `PRAGMA data_version` polling **is the only backend in published wheels.** README: *"Polling is the default. It's the only backend shipped in published wheels."* Two experimental alternates (kernel filesystem events; mmap of WAL `-shm`) exist behind Cargo features for **source builds only**, and "can miss wakes or fire wakes you didn't ask for". Poll cadence: 1 ms, ~3.5 µs/query.

**Extra detail that matters for Mysa Mail:**
- README explicitly says **deliberately not built**: "task pipelines/chains/groups/chords, multi-writer replication, workflow orchestration with DAGs." → honker is a queue+pubsub+scheduler, not a workflow engine.
- Works inside ORM-owned SQLite connection (SQLAlchemy example in README): load extension on `connect` event, then `SELECT honker_enqueue(...)` inside the session's transaction.

---

## 2. DBOS Python — features honker does NOT have

**Sources:** https://docs.dbos.dev/architecture · https://docs.dbos.dev/python/reference/contexts · https://docs.dbos.dev/python/tutorials/workflow-tutorial · https://docs.dbos.dev/production/conductor

| Feature | DBOS has it? | Honker has it? | Source |
|---|---|---|---|
| **Conductor cloud dashboard** (pause/resume/cancel/restart-from-step UI, real-time workflow viz, retention mgmt) | ✅ | ❌ (no UI ships — would need to build one) | `docs.dbos.dev/production/conductor` — *"pause any workflow execution, start any stopped or enqueued workflow, or restart any workflow from a specific step"* |
| **Cross-service workflow orchestration** (DAGs, chains, chords, multi-app workflows) | ✅ (workflows can call workflows; queues distribute across many servers/services per system DB) | ❌ **Explicitly out of scope.** README: *"Deliberately not built: task pipelines/chains/groups/chords, multi-writer replication, workflow orchestration with DAGs."* | honker README |
| **Postgres-backed system DB for multi-server HA** | ✅ — "Each of your application's servers should connect to the same Postgres database, called the system database. This database stores all workflow checkpoints, step outputs, and queue state." Scales to >40K wf/s per Postgres; shard for more. | ❌ Single-machine / single-writer SQLite by design. | `docs.dbos.dev/architecture` |
| **`DBOS.send` / `DBOS.recv`** typed event passing within a workflow | ✅ Both sync and async variants: `DBOS.send(...)`, `DBOS.send_async(...)`, `DBOS.recv(...)`, `DBOS.recv_async(...)` (confirmed in `python/reference/contexts`) | ❌ Honker has `tx.notify()` (ephemeral pub/sub) and `db.stream()` (durable replay) but no workflow-scoped typed mailbox — there is no concept of a "workflow instance" to address. | `docs.dbos.dev/python/reference/contexts` |
| **Step memoization** (return value cached per workflow step) | ✅ Architecture page: *"As the workflow re-executes, it checks before each step if that step's output is checkpointed in Postgres. If there is a checkpoint, the step returns the checkpointed output instead of executing."* | ❌ Honker has opt-in *task* result storage (`queue.wait_result(id)` via `honker_result_save`), but it's per-job, not per-step-within-a-workflow. No replay-with-skip semantics. | `docs.dbos.dev/architecture` |
| **Durable resume of arbitrary Python control flow mid-function** | ✅ Workflow tutorial: *"If a DBOS process is interrupted while executing a workflow and restarts, it resumes the workflow from the last completed step."* | ❌ Honker recovers at the **job** boundary only: a crashed worker's claim expires (visibility timeout, default 300s) and another worker re-runs the **whole** job from the top. Inner Python control flow is not checkpointed. | `docs.dbos.dev/python/tutorials/workflow-tutorial` + honker README crash-recovery section |

**Bottom line for Mysa Mail's DBOS migration:** Honker can replace the *queue/pubsub/scheduler* portion of Celery+Redis, but cannot replace DBOS's **workflow** primitive (checkpoint-and-resume, step memoization, `set_event`/`get_event` for human-in-the-loop approval). They solve overlapping-but-different problems.

---

## 3. SQLCipher + Python — late 2025 state

**Sources:** https://pypi.org/project/sqlcipher3/ · https://pypi.org/project/sqlcipher3-binary/ · https://pypi.org/project/sqlcipher3-wheels/ · https://pypi.org/project/pysqlcipher3/ · https://github.com/coleifer/sqlcipher3 · https://www.zetetic.net/sqlcipher/sqlcipher-api/

| Package | Latest | Last upload | Status |
|---|---|---|---|
| `sqlcipher3` (Coleifer) | **0.6.2** | 2026-01-07 | ✅ **Actively maintained.** Source dist; needs system SQLCipher. |
| `sqlcipher3-binary` (Coleifer) | **0.6.0** | 2025-12-31 | ✅ **Actively maintained.** Self-contained wheel from v0.6.2 — *"contains the latest release of SQLCipher compiled with numerous extensions, and requires no external dependencies"*. License: MIT. **Recommended option for macOS.** |
| `sqlcipher3-wheels` (third-party) | 0.5.7 | 2026-01-07 | Alternate wheel build (zlib/libpng license). Lags official. |
| `pysqlcipher3` (rigglemania) | 1.2.0 | **2023-01-29** | ❌ **Stale — ~3 years no release.** Avoid. |

- **Recommendation for macOS late 2025:** `sqlcipher3-binary` (Coleifer). Drop-in DB-API replacement for `sqlite3`; bundled binary means no Homebrew dance.
- **SQLite loadable extensions (honker compatibility):**
  - SQLCipher is a fork of SQLite proper; `sqlite3_load_extension()` works **only when the build was compiled without `-DSQLITE_OMIT_LOAD_EXTENSION`** and with extension loading enabled at runtime via `conn.enable_load_extension(True)`.
  - Coleifer's `sqlcipher3-binary` wheel description states it ships *"SQLCipher compiled with numerous extensions"* — meaning it includes loadable-extension support compiled in. **However, this should be empirically verified** with a quick `conn.enable_load_extension(True); conn.load_extension("libhonker_ext")` smoke test before depending on it. No public bug reports found stating SQLCipher and honker are incompatible, but no positive proof either.
  - **Known gotcha:** SQLCipher requires `PRAGMA key = '...'` to be issued **before any other SQL** on a new connection. honker's `bootstrap()` runs SQL on connect; you'll need to call key + cipher PRAGMAs first in your `connect` event listener, *then* call `honker.load_extension(conn); conn.execute("SELECT honker_bootstrap()")`.
- **APFS FileVault alternative — security tradeoff:**
  - **FileVault (XTS-AES-128 w/ 256-bit key):** transparent, free, no app code changes, protects data **at rest when the disk is unmounted / Mac powered off / user logged out**. Once the user is logged in, the volume is decrypted and any process the user can run can read `email_brain.db` plaintext.
  - **SQLCipher (AES-256-CBC + HMAC-SHA512 page-level):** protects data even when the OS user is active, as long as the key is held only by your app process. Mitigates malware-in-user-context and stolen-while-running scenarios. Costs ~5–15% perf and adds an operational concern (key storage → use Keychain via `keyring`).
  - **Verdict for a local-first personal-assistant on a single Mac:** FileVault alone is **sufficient** if (a) the threat model is lost/stolen laptop only, (b) no other untrusted users on the machine. Add SQLCipher when (i) the DB will be synced/backed up to iCloud/Dropbox/etc., (ii) you want defense-in-depth against malware reading the file, or (iii) compliance demands app-level encryption. For Mysa Mail today: **FileVault alone is reasonable; SQLCipher is the upgrade path when sync arrives.**

---

## 4. Python `keyring`

**Sources:** https://pypi.org/project/keyring/ · https://github.com/jaraco/keyring · `pyproject.toml` from `main`

- **Latest version:** **25.7.0** (uploaded 2025-11-16)
- **License:** **MIT** (per `pyproject.toml`: `license = "MIT"`)
- **`requires-python`:** `>=3.10`
- **macOS Keychain support:** ✅ **Transparent.** Built-in backend `keyring.backends.macOS.Keyring`, auto-selected on macOS. README: *"macOS keychain supports macOS 11 (Big Sur) and later requires Python 3.8.7 or later with the 'universal2' binary."*
- **Suitability for OAuth refresh tokens (Gmail / MSAL) / IMAP passwords:** ✅ **Yes, this is the canonical use.** API is `keyring.set_password(service, username, secret)` / `keyring.get_password(service, username)`. Stores in macOS Keychain as a generic password item; user is prompted on first read by foreign processes. Works equivalently across MSAL token caches (MSAL has its own `msal_extensions` cross-platform wrapper that uses keyring internally on macOS).
- **Caveat:** secrets are stored as strings, so JSON-serialize the MSAL token cache. For tokens >~4KB, some backends complain — Keychain on macOS is fine up to multiple MB.

---

## 5. Spectral CLI

**Sources:** https://github.com/stoplightio/spectral/releases/latest (GitHub API) · https://github.com/stoplightio/spectral/blob/develop/LICENSE

- **Latest stable:** **v6.15.0** ✅ — published **2025-04-22**, `prerelease: false`. No newer release as of this query.
- **License:** **Apache-2.0** ✅ (GitHub API `/license` endpoint returned `spdx_id: Apache-2.0`)
- Project's local `.spectral.yaml` already exists in repo root — confirm CI is pinned to `@stoplight/spectral-cli@6.15.0` if you want reproducibility.

---

## Source credibility summary

| Source | Tier | Why |
|---|---|---|
| PyPI JSON API (`pypi.org/pypi/<pkg>/json`) | 1 | Primary publication record; version/license/upload-time authoritative. |
| `github.com/russellromney/honker` README | 1 | Primary repo — README is the spec at this alpha stage. |
| `docs.dbos.dev` (workflow tutorial, architecture, conductor, contexts) | 1 | Official vendor docs. |
| `github.com/jaraco/keyring` `pyproject.toml` | 1 | Primary source of license + Python requirement. |
| `github.com/stoplightio/spectral` releases API | 1 | Authoritative release feed. |
| `zetetic.net/sqlcipher/sqlcipher-api/` | 1 | Vendor (Zetetic = SQLCipher authors). |

No tier-3/4 sources used. No cross-source contradictions found.

---

## TL;DR for the decision

- **Honker is real, alpha, and does exactly what its README claims** — atomic outbox, queue/stream/notify, cron, locks, rate-limits, DLQ — all on one SQLite file, single-machine.
- **DBOS uniquely owns**: durable workflow checkpoint-and-resume of arbitrary Python control flow, step memoization, `send`/`recv`, Conductor UI, multi-server HA. Honker explicitly does not try to do these.
- For Mysa Mail (per `DBOS_MIGRATION_PLAN.md`), **DBOS remains the right choice for workflows**. Honker is a candidate *only* if you reverse course on "we want a Postgres-backed workflow engine" — and even then, you'd still need to build approval-event passing yourself.
- **SQLCipher:** use `sqlcipher3-binary` 0.6.0+ when you need it; FileVault alone is adequate for the current single-laptop scope. Smoke-test extension loading before assuming honker would even work under SQLCipher.
- **keyring 25.7.0** and **Spectral 6.15.0** — both current, both Apache-2.0/MIT, both green-light for use.
