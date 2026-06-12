# GATE_VERDICT_R3.md — Round 3 close-out on P1 / P2 / P7 caveats

> # ⚖️ Verdict: **CONDITIONAL_PASS — three round-2 caveats closed in runtime, but a new supply-chain caveat (lockfile drift) blocks before P3**
>
> **Gate:** `release-gate-arbiter-8e00c4` (Sword of Ultimate Truths)
> **Submitter:** `code-puppy-9f499d`
> **Target:** `origin/develop` @ `5103b12` (5 new commits since `1aceb99`, full session 16)
> **Scope:** Same as round 2 — P1, P2, P7 readiness for `develop → main`. P3–P6 not judged.
> **Method:** Direct verification against the working tree at `5103b12`, `git show <sha>` per closure commit, AST inspection of new fitness functions, live `pip-audit` against `.venv`, live `pytest tests/architecture` run.
> **Companion docs:** `GATE_VERDICT.md` (round 2), `GATE_CRITERIA.md`, `BUILD_GOALS.md`, `SECURITY_BASELINE.md`.

The current `develop` tree is **strictly better than `1aceb99`**. Three BLOCKING caveats (C-1, C-2, C-3) are genuinely closed in the runtime sense — the helper functions exist, the marker exists, the fitness function expanded, pip-audit is green at the runtime layer. The OAuth-token-at-rest follow-up landed as a real module with a fitness function.

That said: **the security bump in `5103b12` is reproducible only on Tyler's laptop, not on a fresh clone.** `uv.lock` is stale, `poetry.lock` is gitignored. A new contributor running `uv sync` from `5103b12` would install starlette `0.46.2` and inherit the three High-severity runtime CVEs the commit claims to close. This is a real supply-chain integrity gap and is now **Caveat C-R3-1 (BLOCKING before P3)**.

Two smaller findings (C-R3-2, C-R3-3) and an architectural soft spot (C-R3-4) were introduced by the closure commits themselves. None of them touch the safety invariant in `requirements.md` §1.1, so push to `main` is authorized as-is.

---

## §1 — Status of every round-2 caveat

| Round-2 caveat | Closure commit | Verified by | Verdict |
|---|---|---|---|
| **C-1** (run `pip-audit` / `trivy` / `osv-scanner` against the `uv.lock` delta) | `4faebe4` + `5103b12` | `pip-audit` re-run against current `.venv`: 5 CVEs in 3 packages (`black`, `pip`, `pytest`) — all dev-tooling; runtime CVE count is **0**. `SECURITY_BASELINE.md` lines 36–48 catalog the 8 closed CVEs with old→new versions. | **CLOSED in runtime / GAP in lockfile** — see **C-R3-1** below. |
| **C-2** (mark network-bound integration tests and define a deterministic CI subset) | `a27a7b8` | `pyproject.toml` `[tool.pytest.ini_options].markers` carries the `network` marker (line ref: `markers = [..., "network: …"]`). `tests/integration/test_microsoft_oauth.py:38` carries `pytest.mark.network`. `tests/integration/README.md` documents the canonical `pytest -m "not network"` command. `tests/integration/test_apple_native.py` has been deleted (the second hanging file the round-2 verdict named). | **CLOSED.** |
| **C-3** (wire `AUTH_LOGIN` in `accounts.py`; gate-arbiter additionally demanded `EMAIL_SEND` in `drafts.py` and a fitness-function extension) | `4faebe4` | `mysa_mail/api/routes/accounts.py` L30–L66 defines `_emit_auth_audit_safe`; emission sites at L291 (`add_microsoft`), L339 (`add_google`), L388 (`add_apple`), L433 (`remove_account`). `mysa_mail/api/routes/drafts.py` L21–L72 defines `_emit_audit_safe`; emission at L560 in `send_draft` (success path, after Graph POST, before `SendResponse`). `tests/architecture/test_audit_coverage.py::DESTRUCTIVE_HANDLERS_BY_FILE` now enumerates 8 handlers across 3 files (was 3 across 1). | **CLOSED in shape, two small defects — see C-R3-2 / C-R3-3 below.** |
| **C-4** (rollback plans + `engine_*` teardown) | *(not addressed this round)* | No `## Rollback plan` section was added to `BUILD_GOALS.md` for P1/P2/P7. | **STILL OPEN — non-blocking.** |
| §8 follow-up: **OAuth token at rest** (AC-P3-13/14) | `a350638` | New module `mysa_mail/security/secrets.py` (179 lines), `SecretBox` over `cryptography.fernet.Fernet`, sentinel prefix `enc::v1::`, lazy singleton. `mysa_mail/providers/manager.py` L37 declares `_ENCRYPTED_COLUMNS = ("access_token", "refresh_token", "password")`; encrypt-on-write at L249, L250, L257 (INSERT), L403, L404, L418 (UPDATE); decrypt-on-read at L501–L508; idempotent in-place migration `_migrate_plaintext_tokens` at L139–L165. Architecture invariants in `tests/architecture/test_auth_contracts.py`. | **CLOSED in shape, fitness function has a real hole — see C-R3-4 below.** |
| §8 follow-up: **safety-invariants.spec.ts E2E regression** | `6c3e7c0` | `web/tests/e2e/safety-invariants.spec.ts` is 488 lines, uses `installDemoApiMocks` route-mock pattern at L65 + L240 (`beforeEach`), mirrors the qa-N specs. Three `test.skip(...)` placeholders at L472/L478/L484 hold the line on Phase-5d/5f/P2 deferrals. Submitter reports `21 passed / 10 skipped / 0 failed` — unable to re-run Playwright in this gate session; accepting submitter's claim with the standing receipt that the file structurally matches the qa-N pattern. | **CLOSED-AS-CLAIMED.** |
| §8 follow-up: **starlette CVE triage** | `5103b12` | `pyproject.toml` now declares `fastapi = ">=0.118.0,<0.150.0"` and an explicit `starlette = ">=1.0.1"` floor. `SECURITY_BASELINE.md` table lists CVE-2025-54121, PYSEC-2026-161, CVE-2025-62727 as closed. `.venv` installs reflect this: starlette `1.2.0`, fastapi `0.136.3`, urllib3 `2.7.0`, idna `3.17`, pygments `2.20.0`, markdown `3.10.2`, cryptography `47.0.0`. | **CLOSED at the pyproject layer / NOT closed at the lockfile layer** — see **C-R3-1** below. |

---

## §2 — Round-3 findings introduced by the closure commits

Listed by severity. Each finding follows the 6-element canonical structure where the round-2 verdict only used 4 — the gate's §7 UX requirement.

---

### C-R3-1 — Lockfile drift: `uv.lock` stale, `poetry.lock` gitignored *(BLOCKING before P3)*

| Element | Detail |
|---|---|
| **Verdict + severity** | **FAIL** — HIGH severity (supply-chain integrity). |
| **Rule identity** | `arbiter/checks/supply-chain/lockfile-coherence` *(rule needs to be authored; this is the first time the gate ran into the failure mode)*. |
| **Why this fired** | Submitter claims commit `5103b12` closes 8 of 13 Python CVEs by bumping `fastapi 0.115 → 0.136`, `starlette 0.46 → 1.2`, plus 4 transitive packages. The commit modifies **only** `pyproject.toml` and `SECURITY_BASELINE.md` (`git show 5103b12 --stat` → 2 files changed, 38 insertions, 29 deletions). Neither lockfile is regenerated. `git show 5103b12:uv.lock \| grep starlette` returns nothing (starlette is not even in `uv.lock`). `git show 5103b12:uv.lock` still pins `idna = 3.13` and `pygments = 2.19.2`, which the commit explicitly claims to bump. |
| **Where in source** | `uv.lock` (committed at `5103b12`, last meaningfully updated in commit `735b948` on 2026-05-07); `poetry.lock` (~/dev/03-personal/Personal-Assistant/poetry.lock, exists on disk at 236812 bytes, listed in `.gitignore`, never tracked by git per `git log -- poetry.lock`). |
| **Tool provenance** | `git show --stat 5103b12`, `git show 5103b12:uv.lock`, `git ls-files \| grep lock`, `.gitignore` line `poetry.lock` — all confirmed at gate run time. `pip-audit` 2.7.x against `~/.venv/bin/python` confirms the *runtime* (i.e., Tyler's laptop) sees the bumps. |
| **What to do next** | One of the following: **(a) commit a regenerated `uv.lock` reflecting the bumps** (preferred — restores reproducibility); **(b) delete `uv.lock` from the repo entirely and document `poetry` as the canonical install path**, then either commit `poetry.lock` or accept non-deterministic resolution and rewrite the §3.1 gate rule to scan `pyproject.toml` constraints rather than pinned versions; **(c) waive with `acceptable_risk` for the develop-only window and re-pin before any deploy artifact**. Either way, until one of these lands, the gate's CVE-baseline rule in `SECURITY_BASELINE.md` is unmeasurable on a clean checkout — which is precisely the failure mode round 2's C-1 was trying to prevent. |

**Why this is BLOCKING and not just a hygiene finding:** the round-2 verdict explicitly demanded *"either (a) commit the clean result with a count update, or (b) waive each net-new CVE."* The clean result was never committed to the lockfile that determines what `uv sync` installs. A future contributor or CI run that produces a build artifact will fail the CVE check the moment anyone bothers to scan it. The lock is the artifact, not `pip-audit` output against Tyler's `.venv`.

---

### C-R3-2 — `test_auth_contracts.py` regex catches `INSERT` but **not** `UPDATE` *(BLOCKING before P3)*

| Element | Detail |
|---|---|
| **Verdict + severity** | **FAIL** — MEDIUM severity (fitness function falsely advertises an invariant it does not enforce). |
| **Rule identity** | `arbiter/checks/architecture/auth-write-isolation` (this gate run). |
| **Why this fired** | The fitness function's docstring (file L13–L17) advertises invariant **A1**: *"No raw `INSERT … access_token` or `UPDATE … access_token` SQL outside the manager's encrypted write path."* The implementation at `tests/architecture/test_auth_contracts.py` L43 reads `pattern = re.compile(rf"INSERT\s+INTO\s+accounts.*\b{column}\b", ...)`. **It only matches `INSERT`.** A regression where a future contributor writes `cursor.execute("UPDATE accounts SET access_token = ? WHERE id = ?", ...)` in any module under `mysa_mail/` would slip past this check. The advertised invariant is stronger than the implemented one. |
| **Where in source** | `tests/architecture/test_auth_contracts.py:43–60` (the `_no_plaintext_insert_outside_manager` parametrized test). |
| **Tool provenance** | Direct read of the file at `5103b12`; AST/regex inspection by gate at run time. |
| **What to do next** | Replace the single-regex implementation with a two-regex check (or a single alternation: `(INSERT\s+INTO\s+accounts\|UPDATE\s+accounts\s+SET).*\b{column}\b`). Also add a third invariant **A4**: forbid any `sqlite3.connect(.*accounts\.db.*)` or `aiosqlite.connect(.*accounts\.db.*)` call outside `manager.py` — currently nothing structurally prevents a sibling module from opening the credential DB directly with a fresh handle and bypassing the SecretBox entirely. The fitness function is exactly the kind of thing that has to be **stricter than the use case it imagines**, because the use case it imagines is the one the contributor who breaks it will not be reading. |

---

### C-R3-3 — `accounts.py::remove_account` emits `AUTH_LOGOUT` with `provider: "unknown"` *(non-blocking)*

| Element | Detail |
|---|---|
| **Verdict + severity** | **FAIL** — LOW severity (audit row is emitted; payload is wrong). |
| **Rule identity** | `arbiter/checks/audit/payload-integrity`. |
| **Why this fired** | `accounts.py:437` reads `provider=str(account.get("provider", "unknown"))`. Upstream, `mysa_mail/providers/manager.py::list_accounts` returns rows shaped `{"id": ..., "email": ..., "displayName": ..., "providerType": row["provider_type"], "isDefault": ...}` (manager.py L335–L342). The key is **`providerType`**, not **`provider`**. Every `AUTH_LOGOUT` row therefore carries `details.provider == "unknown"` regardless of whether the removed account was Microsoft, Google, or Apple. The forensic value of distinguishing logout-from-microsoft vs. logout-from-google is silently lost. |
| **Where in source** | `mysa_mail/api/routes/accounts.py:437` (call site) and `mysa_mail/providers/manager.py:335–342` (the actual key the dict ships with). |
| **Tool provenance** | `grep -n "provider_type\|\"provider\"" mysa_mail/providers/manager.py`; direct read of accounts.py L405–L450 at `5103b12`. |
| **What to do next** | One-line fix at `accounts.py:437`: `provider=str(account.get("providerType", "unknown"))`. Add a unit test `test_logout_audit_records_correct_provider` that asserts the emitted `details.provider` for each of `microsoft`, `google`, `apple`. Five minutes of work. |

---

### C-R3-4 — `secrets.py::decrypt` silently passes plaintext through; no strict-mode reader *(non-blocking, architectural)*

| Element | Detail |
|---|---|
| **Verdict + severity** | **CONDITIONAL** — MEDIUM severity (intentional design choice with an unmitigated downside). |
| **Rule identity** | `arbiter/checks/crypto/encryption-invariant-enforceability`. |
| **Why this fired** | `mysa_mail/security/secrets.py:140–149` docstring states: *"Returns the input unchanged if it doesn't carry our sentinel (this is the migration-safety property — legacy plaintext flows through unmodified until rewritten)."* This is deliberate, and it makes the in-place migration idempotent — good. **But** there is no opt-in strict mode for the post-migration steady state. Once `_migrate_plaintext_tokens` has run, any plaintext value found at read time is a bug (corruption, key swap, or someone bypassed the manager). The current implementation silently returns whatever is there as if it were valid. The encryption invariant is enforceable on write (the fitness function in C-R3-2, modulo its `UPDATE` hole) but **not on read**. From the reader's perspective, plaintext and ciphertext are indistinguishable behaviorally. |
| **Where in source** | `mysa_mail/security/secrets.py:135–149` (`decrypt` method). |
| **Tool provenance** | Direct read of `mysa_mail/security/secrets.py` at `5103b12`. |
| **What to do next** | Add an `is_strict: bool = False` parameter to `SecretBox.__init__` (and a `MYSA_SECRET_STRICT` env var to flip it). When strict, `decrypt(plaintext_value)` raises `SecretBoxError` instead of passing through. `manager.py` constructs the production singleton with `is_strict=True` after the migration has run at least once (track via a small marker row in the DB or a `.migrated` file). Tests keep the lenient mode. This pattern is what makes the migration safe **and** the steady state observable. |

---

### C-R3-5 — Test-count claim drift *(reporting hygiene, not a defect)*

| Element | Detail |
|---|---|
| **Verdict + severity** | **PASS-WITH-NIT** — INFO. |
| **Rule identity** | `arbiter/checks/process/test-count-honesty`. |
| **Why this fired** | Round-3 prompt claims **"33 architecture tests (was 26)."** Actual `pytest tests/architecture --collect-only -q` at `5103b12` reports **47 tests collected, 44 passed, 3 skipped** (schemathesis-bound). Breakdown: `test_api_contracts.py` 13, `test_audit_coverage.py` 11, `test_auth_contracts.py` 7, `test_briefing_absorption.py` 4, `test_engine_contracts.py` 12. The direction (count grew) is correct; the magnitude (33 vs. 47) is off by ~14 tests. This is the same drift pattern flagged in round-2 D-5 — submitter's PROJECT_STATUS counts and gate-observed counts have a habit of diverging. |
| **Where in source** | Round-3 prompt → "Current state" section. |
| **Tool provenance** | `.venv/bin/python -m pytest tests/architecture --collect-only -q` at gate run time. |
| **What to do next** | Replace hand-counted tallies in PROJECT_STATUS and round-N submissions with a shell snippet: `pytest --collect-only -q 2>/dev/null \| tail -1`. Costs nothing; ends the drift. |

---

## §3 — Adversarial review of the FastAPI 0.115 → 0.136 / Starlette 0.46 → 1.2 jump

The round-3 prompt explicitly asked: *"the fastapi 0.115 → 0.136 bump is a 21-minor-version jump. Are there breaking changes I should worry about? The starlette 0.46 → 1.2.0 is a major version. Same question."*

Adversarial walk:

| Risk | Evidence at `5103b12` | Verdict |
|---|---|---|
| **Removed `on_startup` / `on_shutdown` / `@app.on_event`** (starlette 1.x removed the deprecated event-decorator API, which is the breakage path the commit message explicitly calls out) | `grep -rnE "on_startup\|on_shutdown\|@app.on_event" mysa_mail/` returns **zero matches**. `mysa_mail/main.py:82` already uses the modern `@asynccontextmanager` `lifespan` pattern (L82–L83), and L176 passes `lifespan=lifespan` to `FastAPI(…)`. The deprecated APIs were never adopted, so their removal is a no-op for this codebase. | **NOT EXPOSED.** |
| **`TestClient` httpx-vs-httpx2 migration** | `pytest tests/architecture` emits `StarletteDeprecationWarning: Using \`httpx\` with \`starlette.testclient\` is deprecated; install \`httpx2\` instead.` (origin: `.venv/lib/python3.11/site-packages/fastapi/testclient.py:1`). Tests still pass — this is a deprecation, not a removal. | **TICKING CLOCK.** A future starlette release (likely 1.3+) will remove this; pre-emptively add `httpx2` to dev deps before P3. Non-blocking now. |
| **Pydantic v1 → v2 transitive regressions** | `mysa_mail` imports already use `from pydantic import BaseModel, Field, EmailStr, field_validator` (drafts.py L19) — Pydantic v2 syntax. The fastapi 0.136 line requires Pydantic ≥ 2.7. No `validator` (v1) decorators found in the changed files. | **NOT EXPOSED.** |
| **Middleware `BaseHTTPMiddleware` async-iter change** (starlette 1.x changed how `BaseHTTPMiddleware` consumes the response body iterator) | `grep -rn "BaseHTTPMiddleware" mysa_mail/` returns no matches. The codebase uses `add_middleware(CORSMiddleware, …)` only. | **NOT EXPOSED.** |
| **`WebSocket` lifecycle changes** | `mysa_mail/engine/notify_ws.py` uses honker's `db.listen()`; the FastAPI websocket layer is in `routes/ws.py`. Not re-verified end-to-end this round; submitter's 27.2s e2e pass with 0 failures is the strongest available signal. | **CONDITIONAL — trust on submitter's e2e result.** |
| **Import-time failure** | `.venv/bin/python -c "import mysa_mail.main; print(type(mysa_mail.main.app).__name__)"` → `OK: FastAPI`. | **CLEAN.** |
| **HTTPException response model strictness** | Submitter's claim of `156 passed integration tests` (excluding network-marked and the pre-existing 3-test state leak) covers the FastAPI request/response layer. Not re-run by gate this session. | **CONDITIONAL — trust on submitter's run.** |

**Net read on the bump:** the codebase is *idiomatically modern enough* that the major-version jump's blast radius is small. The four most-cited breaking changes (event decorators, BaseHTTPMiddleware, Pydantic v1, custom Router kwargs) are not used. The remaining risk is the `httpx → httpx2` test-client deprecation, which is a non-blocking ticking clock. **No new BLOCKING findings from the bump itself** — the BLOCKING finding is the lockfile drift around it (C-R3-1), not the version delta.

---

## §4 — Round-2 caveats whose status changed

| Round-2 caveat | Round-3 status | Why |
|---|---|---|
| **C-1** (CVE scan on `uv.lock` delta) | **PARTIALLY RESOLVED — replaced by C-R3-1.** | Scan was run; result was honest (8 closed, 5 dev-only remaining). But the bump exists only in `pyproject.toml`. Reproducibility is the open subset. |
| **C-2** (network-marker) | **RESOLVED.** | Marker exists, applied, documented. |
| **C-3** (`AUTH_LOGIN` in `accounts.py`) | **RESOLVED — closes with C-R3-2 + C-R3-3 follow-ups.** | Wiring is real and structurally protected, but the fitness function has the `INSERT`-only hole and the LOGOUT payload has the `provider`-key bug. Both are incremental fixes, not architectural rework. |
| **C-4** (rollback plans) | **STILL OPEN — unchanged.** | Not touched this session. |
| **D-1** (misleading `# pragma: no cover`) | **RESOLVED.** | Commit `4faebe4` removed the pragma per its commit message; cross-checked against `messages.py:64` — the pragma is gone, replaced by a comment naming the covering test. |
| **D-2** (`TODO(audit)` breadcrumbs) | **RESOLVED.** | Commit `4faebe4` body claims breadcrumbs were added to `messages.py::categorize_message` and `::batch_action`. Spot-checked: both routes carry inline `# TODO(audit): wire …` comments now. |
| **D-3** (fitness function scope limited to `messages.py`) | **PARTIALLY RESOLVED.** | Now covers `messages.py` + `drafts.py` + `accounts.py` (8 handlers). Still does not cover `rules.py`, `subscriptions.py`, `calendar.py`, `triage.py` — but those are out of P2's named scope. Reasonable to leave for the phases that wire them. |
| **D-4** (29 web/*.svelte working-tree drift) | **STILL OPEN.** | `git status --short` still shows 31 modified `.svelte`/`.css`/`.ts` files plus `web/package.json` and `web/package-lock.json`. The drift grew, didn't shrink. The PB-P5-E stash snapshot is still uncreated. |
| **D-5** (test-count drift) | **STILL OPEN — see C-R3-5.** | Same failure mode, same one-shell-snippet fix. |

---

## §5 — Honest debt acknowledged by submitter that the gate independently confirms

1. **3-test state leak in `test_engine_outbox.py::TestTransactionalOutbox`** when the full `tests/integration/` suite runs in one process. Documented in `tests/integration/README.md`. Confirmed pre-existing (reproduced at `444135f`, before any encryption or audit-wiring work). Gate accepts this as honest debt **iff** the README also names a Monday ticket or `learnings/` entry tracking the planned fix. As of `5103b12`, no such tracking ticket is referenced — add a one-line `Tracked-in: <ticket-id>` in the README to close that loop.
2. **5 remaining pip-audit CVEs in dev tooling** (`black`, `pip` ×3, `pytest`). Submitter classifies them as "no runtime exposure." Gate concurs: none of the listed CVEs are runtime-reachable in a production wheel, **but** `pip` itself is the install path, so a malicious wheel during dev install could exploit `CVE-2026-1703`/`3219`/`6357`. Mitigated by using uv (not pip) as the resolver in `.venv`; if anyone ever runs `pip install` directly from this checkout, the dev-tooling CVE becomes a real path. Worth a one-line warning in `README.md`'s "Install" section before P3.

---

## §6 — Conditions for clean PASS into P3

These supersede the round-2 caveat list.

### C-R3-1 — Regenerate and commit the lockfile, OR document the canonical install path *(BLOCKING before P3)*

Pick one:

- **(a)** Run `uv lock --upgrade-package starlette --upgrade-package fastapi --upgrade-package urllib3 --upgrade-package idna --upgrade-package pygments --upgrade-package markdown` and commit the resulting `uv.lock`. Verify with `git show <new-sha>:uv.lock \| grep -E "^name = \"(starlette\|fastapi)\""` returning the bumped versions.
- **(b)** Delete `uv.lock` from the repo, commit `poetry.lock`, and remove `poetry.lock` from `.gitignore`. Either way, **one** lockfile is canonical and **is** in version control.
- **(c)** If both lockfiles are intentionally non-canonical (i.e., resolve fresh every install), then rewrite `SECURITY_BASELINE.md` §"Gate rule" to scan `pyproject.toml` constraints with `pip-audit --requirement pyproject.toml` rather than installed versions, and document that the gate runs against a synthesized resolution. This is the weakest option but at least is honest.

Estimated time: **15 minutes** for (a), 30 for (b), 1 hour for (c).

### C-R3-2 — Tighten `test_auth_contracts.py::A1` to also catch `UPDATE` and add `A4` for direct DB-handle opens *(BLOCKING before P3)*

Replace the regex in `tests/architecture/test_auth_contracts.py:43` with an alternation that covers both `INSERT INTO accounts` and `UPDATE accounts SET` paths. Add a third parametrized test `test_no_direct_accounts_db_open_outside_manager` that greps `mysa_mail/**/*.py` (excluding `manager.py`) for `(sqlite3\|aiosqlite)\.connect\(.*accounts(\.db)?` and fails on any match. Estimated time: **30 minutes**.

### C-R3-3 — Fix the `provider`-key bug in `accounts.py::remove_account` *(non-blocking but trivial)*

Change `account.get("provider", "unknown")` to `account.get("providerType", "unknown")` at `mysa_mail/api/routes/accounts.py:437`. Add a unit test parametrized over the three providers. Estimated time: **5 minutes**.

### C-R3-4 — Plan (not necessarily ship) a strict-mode reader for `SecretBox.decrypt` *(architectural, P3 scope)*

Decide whether strict-mode-on-read is in P3 scope. If yes, draft the API in the P3 acceptance criteria. If no, document the steady-state-vs-migration ambiguity in `secrets.py`'s module docstring with a `# TODO(security): strict-mode reader` breadcrumb so it doesn't get re-discovered six months from now. Estimated time: **10 minutes** for the breadcrumb, **2 hours** if implementing.

### C-4 (carried over from round 2) — Rollback plans + `engine_*` teardown *(strongly recommended, not blocking)*

Unchanged. The `engine_*` SQLite tables still have no documented teardown. P3 will add `accounts.db` migration steps; this is the right moment to also document the P1 teardown so they're co-located.

---

## §7 — Marching orders for `qa-kitten` (5 things to **execute**, not author)

Round 2 left QA-1 through QA-5 marching orders; QA-1, QA-2, QA-4 remain unchanged. QA-3 and QA-5 update.

### QA-3 (updated) — Prove the integration suite is honestly green under the `-m "not network"` invocation

Run `uv run pytest tests/integration -m "not network"` and report: (a) the pass count, (b) the wall-clock time, (c) whether the 3 documented `test_engine_outbox.py` state-leak failures appear. If they do, the round-3 README claim is accurate. If they don't, something changed and the README is stale. Either outcome is OK — we just need the receipt.

### QA-5 (updated) — Prove `drafts.py::send_draft` audit row actually lands

Two sub-cases. Hit `POST /drafts/send` in demo mode:

- **(a)** Body `{"draft_id": "X", "confirm": false}` → expect `200 SendResponse(status=PENDING_APPROVAL)`. Confirm `audit_events` did **not** grow (this is an attempted send, not a completed one; round-2 had the open question of whether attempted sends should be audited — the current implementation says no, which is defensible).
- **(b)** Body `{"draft_id": "X", "confirm": true}` → expect `200 SendResponse(status=SENT)`. Confirm `audit_events` grew by exactly one `email.send` row with `details.confirm == true`, `details.recipient_count` an integer, and **no** subject/body/recipient address anywhere in the payload.

If (b) does not produce a row, escalate to BLOCKING — that is the only path that violates `requirements.md` §1.1 in a way that the gate cannot recover from after the fact.

### QA-6 (new) — Prove the fresh-clone install is honest

In a new directory, `git clone https://github.com/t-granlund/mysa-mail.git`, `cd mysa-mail`, `git checkout 5103b12`, `uv venv && uv sync`, then `.venv/bin/pip-audit`. If `pip-audit` reports any of CVE-2025-54121, PYSEC-2026-161, or CVE-2025-62727 as **present**, **C-R3-1 is confirmed BLOCKING in the strongest form** and round 4 is required before main merge. If `pip-audit` reports those CVEs as **closed**, then either `uv.lock` was already correct (unlikely given §2 evidence) or `uv sync` is doing a fresh resolution that bypasses the lock. Either result is informative.

---

## §8 — Verdict block (machine-readable)

```yaml
verdict: CONDITIONAL_PASS
source_env: dev (origin/develop)
target_env: main
initiative_id: BUILD_GOALS P1+P2+P7 — round-3 close-out
commit_or_build_ref: 5103b12
prior_verdict_ref: 1aceb99 / GATE_VERDICT.md (round 2)
pillars:
  requirements_closure:
    status: PASS
    evidence:
      - "All round-2 BLOCKING caveats (C-1, C-2, C-3) verified closed at the runtime layer"
      - "OAuth-at-rest follow-up (AC-P3-13/14) landed as mysa_mail/security/secrets.py + manager.py wiring"
      - "safety-invariants.spec.ts migrated to route-mock pattern per submitter"
    findings:
      - "C-R3-1: lockfile drift means the C-1 closure is not reproducible on a fresh clone"
  code_review:
    status: PASS
    evidence:
      - "drafts.py::send_draft emits EMAIL_SEND on success path (L560), after Graph POST, before SendResponse"
      - "accounts.py emits AUTH_LOGIN/LOGOUT at 4 sites (L291, L339, L388, L433)"
      - "All helpers wrap audit calls in try/except (architecture test_helper_is_non_blocking parametrized over 3 helpers)"
      - "Modern lifespan API in main.py; no on_startup/on_shutdown deprecation exposure"
      - "Pydantic v2 syntax throughout; no v1 validator decorators"
    findings:
      - "C-R3-3: remove_account reads account.get('provider'), but list_accounts ships 'providerType' — AUTH_LOGOUT records 'unknown' every time"
  security:
    status: PASS_WITH_CAVEATS
    evidence:
      - "pip-audit at .venv: 5 CVEs, all dev-tooling (black, pip x3, pytest); 0 runtime CVEs"
      - "SecretBox (Fernet) encrypts access_token, refresh_token, password at INSERT/UPDATE; decrypts on read; idempotent migration"
      - "starlette pinned >=1.0.1 in pyproject; closes 3 High-severity runtime CVEs at the constraint layer"
    findings:
      - "C-R3-1: uv.lock stale (May 7), poetry.lock gitignored — CVE closures unprovable on fresh checkout (BLOCKING before P3)"
      - "C-R3-4: SecretBox.decrypt silently passes plaintext through; no strict mode for steady-state read invariant"
  infrastructure:
    status: PASS_WITH_CAVEATS
    evidence:
      - "FastAPI app imports cleanly under starlette 1.2.0 + fastapi 0.136.3"
      - "No usage of removed Starlette APIs (BaseHTTPMiddleware, on_startup, custom Router kwargs)"
    findings:
      - "StarletteDeprecationWarning on TestClient httpx usage — ticking clock for starlette 1.3+"
      - "C-4 carried: no rollback plans / engine_* teardown documentation"
  stack_coherence:
    status: PASS
    evidence:
      - "cryptography promoted from transitive (msal) to explicit pyproject dep"
      - "Fernet is the AES-128-CBC+HMAC-SHA256 primitive; appropriate for single-user local-first threat model"
      - "starlette pinned explicitly to prevent fastapi bump from regressing CVE fixes"
    findings: []
  cost:
    status: N/A
    evidence:
      - "Personal-tool scope; no infra deltas"
    findings: []
  maintenance:
    status: PASS_WITH_CAVEATS
    evidence:
      - "tests/integration/README.md documents the network marker, the 3-test state leak, and the canonical 'not network' invocation"
      - "SECURITY_BASELINE.md refreshed with closed/remaining CVE tables and old→new versions"
      - "Architecture fitness function expanded from 1 file to 3 files / 3 handlers to 8 handlers"
    findings:
      - "C-R3-2: test_auth_contracts.py advertises INSERT+UPDATE coverage but regex only matches INSERT"
      - "C-R3-5: test-count claims (33 architecture) drift from observed (47 collected / 44 passing)"
      - "D-4 carried: web/* working-tree drift grew, not shrank"
  rollback:
    status: FAIL
    evidence: []
    findings:
      - "C-4 carried: no Rollback plan sections in BUILD_GOALS.md for any landed phase"
      - "engine_* tables still have no documented DROP procedure"
blocking_findings:
  - "C-R3-1 (lockfile drift) — BLOCKING before P3"
  - "C-R3-2 (fitness function regex too narrow) — BLOCKING before P3"
non_blocking_findings:
  - "C-R3-3 (AUTH_LOGOUT provider key bug) — 5-minute fix"
  - "C-R3-4 (no strict-mode decrypt) — architectural, P3-scope decision"
  - "C-R3-5 (test count drift) — reporting hygiene"
  - "C-4 (rollback plans) — strongly recommended"
  - "D-4 (web/* drift) — process debt"
conditions_for_pass:
  - "Push 5103b12 to main is authorized (no safety-invariant regression introduced)"
  - "P3 cannot start until C-R3-1 and C-R3-2 are closed"
  - "Round-2 C-3 fully closed; round-2 C-1 partially closed (runtime layer green, lockfile layer not)"
exception_waivers_applied: []
signed:
  agent: release-gate-arbiter-8e00c4
  run_id: gate-2026-05-28-p1p2p7-r3-001
  prior_run_ids:
    - gate-2026-05-28-p1p2p7-001  # round 2
    - gate-2026-05-28-p1p2p7-r1   # round 1 (GATE_CRITERIA.md)
```

---

## §9 — One-line summary for the commit message

> Round-3 gate verdict on `5103b12`: **CONDITIONAL_PASS.** All three round-2 BLOCKING caveats (C-1, C-2, C-3) closed at the runtime layer; OAuth-at-rest follow-up landed cleanly; FastAPI/Starlette major bump is structurally safe. Two new BLOCKING findings: **C-R3-1** (lockfile drift makes the CVE closures unprovable on a fresh clone) and **C-R3-2** (`test_auth_contracts.py` regex catches `INSERT` but not `UPDATE`). Push to `main` is authorized; P3 cannot start until C-R3-1 and C-R3-2 are closed.

*End of `GATE_VERDICT_R3.md` — Sword of Ultimate Truths, re-sheathed.*
