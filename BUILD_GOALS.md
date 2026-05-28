# BUILD_GOALS.md — Mysa Mail Remaining Build Roadmap

> **Author:** Richard (`planning-agent-fb41c1`) · **Date:** 2026-05-28
> **Companion to:** `HONKER_ARCHITECTURE_IMPL.md` §8, `MYSA_MULTI_MAILBOX_UX_ADR.md`, `UNCOMMITTED_WORK_TRIAGE.md`
> **Purpose:** Structured goals + acceptance criteria for the wiggum-style autonomous build loop.
> Each phase below is shaped to be **judged adversarially** by `release-gate-arbiter`. Falsifiability is the design constraint.

---

## ⚖️ AMENDMENT NOTICE — Read `GATE_CRITERIA.md` first

> **`release-gate-arbiter` reviewed this doc on 2026-05-28 and produced amendments.** The canonical source for what "done" means per phase is the union of THIS document AND `GATE_CRITERIA.md`. When the two conflict, `GATE_CRITERIA.md` wins.
>
> **Three BLOCKING findings before P1 can start:**
> 1. `AC-P1-2` references engine modules that don't exist (`workers.py`, `streams.py`, `jobs/gmail_ops.py`, `jobs/apple_ops.py`, `jobs/unsubscribe.py`). Group B's actual scope is smaller — and Gmail/Apple destructive mutations have NO outbox path today, which affects P3's assumptions.
> 2. `providers/manager.py` already stores `access_token` + `refresh_token` as PLAINTEXT SQLite columns. P3 adds a secure path but does not remove the insecure one. Two new ACs (P3-13 + P3-14) require an explicit purge migration.
> 3. `MYSA_MULTI_MAILBOX_UX_ADR.md` says `Status: Proposed`, not `Draft`. The 🎲 Call 5 default contradicts the file. Pick one.
>
> **Plus one critical new AC the planning doc missed:** `AC-P4-9` — a network-isolation test that proves a denied cloud AI call NEVER opens a socket to `api.openai.com` / `api.anthropic.com`. Without this, "cloud opt-out" is a vibe, not an invariant. **Blocking for P4.**
>
> See `GATE_CRITERIA.md` (also published at https://t-granlund.github.io/mysa-mail/gate.html) for the full adversarial review, per-phase pillar analysis, rollback drafts, and the 57-dependabot-vuln baseline requirement (`PB-P1-E`).

---

## How to read this doc

Each phase has six fixed sections:

1. **Goal** — user-visible "done."
2. **Acceptance criteria** — testable, falsifiable. Inputs to the gate-arbiter.
3. **Pre-flight blockers** — what must be cleared *before* a code agent starts.
4. **Build scope** — files to touch + tests to add. Concrete.
5. **Out of scope (YAGNI)** — explicit non-goals.
6. **Effort tier** — XS (<1hr) / S (1–3hr) / M (4–8hr) / L (8–20hr) / XL (multi-session).

🎲 **Call** = a judgment call I made when the request was ambiguous, with rationale. Gate-arbiter should explicitly challenge or accept each one.

---

## Phase Dependency Graph

```
        [P1 Group B/C commit] ──┐
                                 ├──→ [P3 Phase 5d auth] ──→ [P4 Phase 5f per-account AI] ──→ [P5 FE AI + switcher]
        [P2 Audit wiring] ──────┘                                                                      │
                                                                                                       ↓
                                                                                              [P6 Group E FE polish]
                                                                                                       │
                                                                                                       ↓
                                                                                              [P7 Phase 7b ADR draft]
```

**P1 and P2 are independent and can run in parallel.** Everything downstream of P3 is serial.

---

# Phase P1 — Land Group B/C (honker engine + call-site refactors)

## Goal
The `mysa_mail/engine/` module and all DBOS→honker call-site refactors live in `origin/develop` as two atomic, reviewable commits, with the full test suite (unit + architecture + **integration**) green against the merged tree.

## Acceptance criteria
- [ ] **AC-P1-1:** `git status` shows zero modified or untracked files in `mysa_mail/engine/`, `mysa_mail/workflows/`, `mysa_mail/api/routes/`, `mysa_mail/services/`, `mysa_mail/ai/`, `mysa_mail/main.py`, `mysa_mail/storage/database.py`, `mysa_mail/config.py`, `mysa_mail/classifiers/signals/`, `pyproject.toml`, `uv.lock`, or `tests/` after commit.
- [ ] **AC-P1-2 (AMENDED 2026-05-28 per GATE_CRITERIA.md):** Commit B is **purely additive** — `git show <commit-B> --stat` shows only `A` (added) entries. **Actual scope** verified against working tree:
   - `mysa_mail/engine/{__init__,alpha_risk,core,locks,migrations,notify_ws,outbox,queues,rate_limits,scheduled}.py` (10 files)
   - `mysa_mail/engine/jobs/{__init__,base,graph_ops}.py` (3 files — **NOT 6**; `gmail_ops.py`, `apple_ops.py`, `unsubscribe.py` do NOT exist and are descoped from P1)
   - `mysa_mail/api/routes/engine.py`
   - `mysa_mail/services/calendar_models.py`
   - `tests/architecture/test_engine_contracts.py`
   - `tests/integration/test_engine_outbox.py`
   - `HONKER_ARCHITECTURE_ADR.md` (root, untracked)
   - `MYSA_MULTI_MAILBOX_UX_ADR.md` (root, untracked)
   - `research/honker-vs-dbos-2025/`
   - `scripts/bootstrap_dev.py`

   **Implication (carried into P3):** Gmail and Apple destructive mutations currently have NO outbox path. P3 must add `gmail_ops.py` and `apple_ops.py` as part of multi-account work, not assume they exist.
- [ ] **AC-P1-3:** Commit C contains the call-site refactors and its message lists each subsystem touched (workflows, routes, services, AI, classifiers, main, storage, config).
- [ ] **AC-P1-4:** `pytest tests/unit tests/architecture` passes with ≥ 267 tests collected, zero failures, zero errors.
- [ ] **AC-P1-5:** `pytest tests/integration` runs to completion and passes. **If any integration test fails, P1 is not done.** This is the gate that's been deferred across sessions and must close here.
- [ ] **AC-P1-6:** `grep -r "import dbos\|from dbos" mysa_mail/ tests/` returns zero matches.
- [ ] **AC-P1-7:** `grep -r "@DBOS\." mysa_mail/` returns zero matches.
- [ ] **AC-P1-8:** `services/calendar.py` 536-line diff has been **read by a human reviewer** (Tyler) before commit C is pushed. Evidence: a checklist line in the commit message confirming review, or a separate inline comment in the PR/commit body.
- [ ] **AC-P1-9:** `MYSA_MULTI_MAILBOX_UX_ADR.md`'s status banner has been confirmed as `Draft` or `Accepted` (not both, not missing). 🎲 **Call:** Default to `Draft` since Phase 5d isn't shipped yet.
- [ ] **AC-P1-10:** `scripts/bootstrap_dev.py` has been read for secret-leak risk; if it touches `.env` or hardcodes credentials, it does not ship in P1.

## Pre-flight blockers
- **PB-P1-A:** Integration test suite has not been run this session. Must run on the dirty tree *before* commit to catch any breakage Group C introduced. If integration tests fail on the dirty tree, P1 expands to include the fix.
- **PB-P1-B:** Determine whether the prior session(s) that produced Group B/C left a partial state — e.g., `engine/jobs/` may have stubs. Run `wc -l mysa_mail/engine/jobs/*.py` and confirm every handler has a non-trivial body (>20 lines).
- **PB-P1-C:** `uv lock --check` must pass against the current `pyproject.toml`.
- **PB-P1-D:** Verify `HONKER_ARCHITECTURE_ADR.md` is the actually-accepted version (the one IMPL doc cites), not a stale draft.

## Build scope
**Files to commit (Group B — additive):**
- `mysa_mail/engine/{__init__,core,outbox,queues,scheduled,migrations,notify_ws,locks,rate_limits,alpha_risk,workers,streams}.py`
- `mysa_mail/engine/jobs/{__init__,base,graph_ops,gmail_ops,apple_ops,unsubscribe}.py`
- `mysa_mail/api/routes/engine.py`
- `tests/architecture/test_engine_contracts.py`
- `tests/integration/test_engine_outbox.py`
- `HONKER_ARCHITECTURE_ADR.md`
- `research/honker-vs-dbos-2025/`

**Files to commit (Group C — refactors):**
- `mysa_mail/workflows/{scheduled,approval,subscription_manager}.py`
- `mysa_mail/api/routes/{messages,calendar}.py`
- `mysa_mail/services/calendar.py` + new `mysa_mail/services/calendar_models.py`
- `mysa_mail/ai/{summarize,reply_service}.py`
- `mysa_mail/cli/briefing.py`
- `mysa_mail/main.py`, `mysa_mail/config.py`, `mysa_mail/storage/database.py`
- `mysa_mail/classifiers/signals/{actionability,automation,domain,receipt,subscription}.py`
- `pyproject.toml`, `uv.lock`
- Test updates: `tests/integration/test_api_messages.py`, `tests/unit/test_ai.py`, `tests/unit/test_approval_workflow.py`, `tests/unit/test_scheduled.py`

**No new test files in P1.** The tests that needed to exist already do.

## Out of scope (YAGNI)
- Re-architecting any of the refactored code "while we're in there." Land what's there, don't optimize.
- Splitting Group E (web polish) into P1 — that's P6.
- Touching `services/calendar.py` further than what's already in the working tree.
- Adding new tests beyond what's in the dirty tree.

## Effort tier
**M (4–8hr)** — most of the work is review + test execution, not coding. Integration test failures could push to L.

---

# Phase P2 — Audit wiring (close the EMAIL_DELETE / EMAIL_MOVE / AUTH_LOGIN gap)

## Goal
Every destructive email mutation route and every authentication entry point emits a structured audit event, so the audit log stops being aspirational and starts being load-bearing.

## Acceptance criteria
- [ ] **AC-P2-1:** Every async route handler in `mysa_mail/api/routes/messages.py` that performs a `DELETE`, move, or archive operation calls `await audit_logger.log_event(AuditEventType.EMAIL_DELETE | EMAIL_MOVE, ...)` **after** the engine outbox enqueue succeeds and **before** the HTTP response is returned.
- [ ] **AC-P2-2:** Each emitted event includes at minimum: `actor` (user id or `"system"`), `resource_id` (message_id or thread_id), `action_detail` (target folder for moves, `"deleted"` for deletes), `account_id` if available, and ISO-8601 `timestamp`.
- [ ] **AC-P2-3:** **No email content (subject, body, sender address)** is ever placed in the audit payload. Verified by a unit test that grep-asserts on the emitted payload structure.
- [ ] **AC-P2-4:** Audit emission failure does NOT block the mutation. The pattern follows the existing `AuditedAIProvider` precedent — `try/except` around `log_event`, warning logged, mutation proceeds.
- [ ] **AC-P2-5:** If `mysa_mail/api/routes/auth.py` (or equivalent) exists, every successful authentication callback emits `AuditEventType.AUTH_LOGIN` with `actor`, `account_id`, `provider` (graph/google/apple), and `timestamp`. If no auth route exists yet, this AC defers cleanly to Phase 5d (AC-P3-7 below absorbs it).
- [ ] **AC-P2-6:** At least 4 new unit tests in `tests/unit/test_audit_wiring.py`:
   1. EMAIL_DELETE emits with expected payload shape on a successful delete.
   2. EMAIL_MOVE emits with `target_folder` populated.
   3. Mutation succeeds even when `audit_logger.log_event` raises.
   4. Audit payload contains no message subject/body/sender (content-redaction test).
- [ ] **AC-P2-7:** `grep -rn "log_event" mysa_mail/api/` returns at least one emission site per mutation route. Architecture test asserts this in `tests/architecture/test_audit_coverage.py` (new).
- [ ] **AC-P2-8:** No regression in 267-test baseline. Total count grows by ≥ 5 (4 unit + 1 architecture).

## Pre-flight blockers
- **PB-P2-A:** P1 must be committed first. P2 touches files in Group C; running them concurrently creates merge conflicts.
- **PB-P2-B:** Confirm `audit_logger` is reachable from the route handlers — is it dependency-injected via FastAPI `Depends`, or imported as a module singleton? Read `mysa_mail/security/audit.py` and one route file to settle the pattern before coding.

## Build scope
**Files to modify:**
- `mysa_mail/api/routes/messages.py` (add emission calls in delete/move/archive handlers)
- `mysa_mail/api/routes/auth.py` if it exists (add emission in callback handler)

**Files to create:**
- `tests/unit/test_audit_wiring.py` (4+ tests)
- `tests/architecture/test_audit_coverage.py` (1 fitness function asserting emission-site presence)

**Files NOT to touch:**
- `mysa_mail/security/audit.py` — the API is already correct; don't refactor it here.
- Any frontend file.

## Out of scope (YAGNI)
- Wiring **every** `AuditEventType` enum value. P2 closes the three concrete gaps the prior session flagged. Leave a `# TODO(audit): wire $EVENT_TYPE` next to unwired enum values as honest debt.
- Refactoring the audit logger to a decorator pattern. 🎲 **Call:** Explicit `await log_event(...)` calls in handlers, not a decorator. Rationale: decorator magic is exactly what produced the original "enum exists, nothing calls it" gap. Explicit calls are grep-able and obvious in code review.
- Building an audit-log viewer UI. Deferred until at least P5.
- Emitting `RULE_CHANGED`, `SUBSCRIPTION_UNSUBSCRIBED`, or other enum values — same TODO-comment treatment.

## Effort tier
**S (1–3hr)**

---

# Phase P3 — Phase 5d: Multi-account `mysa_mail/auth/` module

## Goal
A user can attach **two** mail accounts (Microsoft 365 + Gmail) through CLI commands, have credentials persisted securely across restarts, and see both accounts' messages flow through the existing `providers/manager.py` unified inbox.

## Acceptance criteria
- [ ] **AC-P3-1:** `mysa_mail/auth/` module exists with the following surface (importable from the package): `auth.microsoft.MSALAuthFlow`, `auth.google.GoogleOAuthFlow`, `auth.apple.AppleIMAPAuthFlow`, `auth.credentials.CredentialStore`, `auth.accounts.AccountRegistry`.
- [ ] **AC-P3-2:** An `accounts` SQLAlchemy table exists in `mysa_mail/storage/database.py` with at minimum: `id` (UUID), `provider` (enum: graph/google/apple), `display_name`, `email_address`, `created_at`, `last_synced_at`, `status` (active/error/disconnected), and `cloud_ai_opt_in` (bool, default False — sets up P4).
- [ ] **AC-P3-3:** A `credentials` table (or per-provider tables) stores tokens/secrets **encrypted at rest**. 🎲 **Call:** Use macOS Keychain via the `keyring` Python lib as the default backend on macOS; fall back to an `Fernet`-encrypted SQLite column on other platforms with the key in `~/.config/mysa-mail/key` (chmod 600). Rationale: keychain is the right answer for the actual target platform; Fernet fallback keeps tests runnable in CI.
- [ ] **AC-P3-4:** CLI commands work end-to-end on Tyler's machine:
   - `mysa-mail auth add microsoft` → launches MSAL device-code flow → on success, account row appears in DB, credentials in keychain.
   - `mysa-mail auth add google` → launches Google OAuth installed-app flow → same.
   - `mysa-mail auth add apple --email <addr>` → prompts for app-password → validates IMAP login → same.
   - `mysa-mail auth list` → prints all accounts with provider, email, status.
   - `mysa-mail auth remove <account_id>` → deletes row and credentials.
- [ ] **AC-P3-5:** `providers/manager.py` reads accounts from the registry on startup and instantiates one provider per row. Existing `get_unified_inbox(limit_per_account=N)` returns interleaved results from all configured accounts.
- [ ] **AC-P3-6:** Two-account smoke test: with one Microsoft and one Google account attached, `mysa-mail inbox` (or `/api/inbox`) returns messages from both, tagged with `account_id`.
- [ ] **AC-P3-7:** `AUTH_LOGIN` audit event is emitted on every successful `auth add` and on every credential refresh. (This absorbs P2's AC-P2-5 if there was no auth route at P2 time.)
- [ ] **AC-P3-8:** Token refresh is automatic and audited. Refresh failure transitions the account `status` to `"error"` and surfaces in `auth list`.
- [ ] **AC-P3-9:** Architecture fitness function: `tests/architecture/test_auth_contracts.py` asserts no plaintext token strings (regex: `ya29\.[A-Za-z0-9_-]+`, `EwA[A-Za-z0-9_-]+`) appear in any DB column when sampled.
- [ ] **AC-P3-10:** Unit test coverage ≥ 15 new tests covering: each flow happy path (mocked), credential round-trip through keychain (with `keyring.backends.fail.Keyring` injected for fallback path), token refresh on expiry, refresh failure marks account errored, `accounts` table migrations idempotent.
- [ ] **AC-P3-11:** Integration test: end-to-end account-add → list → inbox-fetch → remove cycle using **mocked** provider APIs. Real-provider integration is a manual smoke test by Tyler, not a CI gate.
- [ ] **AC-P3-12:** IMPL doc §8 Phase 5d row updates to ✅ Done with evidence pointers.

## Pre-flight blockers
- **PB-P3-A:** P1 and P2 must be committed. P3 modifies `storage/database.py` (P1 territory) and `providers/manager.py` (P1 territory).
- **PB-P3-B:** **Tyler must register OAuth client credentials**:
  - Microsoft: register an app in Azure AD, capture `tenant_id` + `client_id` (public client, device code flow → no secret needed).
  - Google: create OAuth client in GCP Console (installed-app type), download `client_secret.json`.
  - Store these in `.env` (or a new `~/.config/mysa-mail/oauth.toml`) — **not** committed to the repo.
- **PB-P3-C:** Decide on the credentials backend selection rule. 🎲 **Call already made above (AC-P3-3).** Gate-arbiter should challenge this if it disagrees.
- **PB-P3-D:** `keyring` and `msal` and `google-auth-oauthlib` must be added to `pyproject.toml` and `uv lock` regenerated before any imports land.
- **PB-P3-E:** Read `providers/{microsoft,google,apple}.py` to confirm they currently accept a credentials object via constructor. If they hardcode env-var reads, P3 scope expands to refactor that injection point.
- **PB-P3-F:** Confirm whether an existing `api/routes/accounts.py` already implements partial UI surface — if so, P3 must align with its contract.

## Build scope
**Files to create:**
- `mysa_mail/auth/__init__.py`
- `mysa_mail/auth/microsoft.py` — MSAL device-code flow
- `mysa_mail/auth/google.py` — google-auth-oauthlib installed-app flow
- `mysa_mail/auth/apple.py` — IMAP app-password validation
- `mysa_mail/auth/credentials.py` — `CredentialStore` (keychain + Fernet fallback)
- `mysa_mail/auth/accounts.py` — `AccountRegistry` over the `accounts` table
- `mysa_mail/auth/refresh.py` — token-refresh orchestration
- `mysa_mail/cli/auth.py` — Typer subcommands
- `tests/unit/test_auth_microsoft.py`
- `tests/unit/test_auth_google.py`
- `tests/unit/test_auth_apple.py`
- `tests/unit/test_auth_credentials.py`
- `tests/unit/test_auth_accounts.py`
- `tests/integration/test_auth_flows.py`
- `tests/architecture/test_auth_contracts.py`

**Files to modify:**
- `mysa_mail/storage/database.py` — add `accounts` table + migration
- `mysa_mail/providers/manager.py` — read accounts via `AccountRegistry`
- `mysa_mail/cli/commands.py` — register `auth` subapp
- `mysa_mail/api/routes/accounts.py` — wire to `AccountRegistry` (if exists)
- `pyproject.toml`, `uv.lock` — add `msal`, `google-auth-oauthlib`, `keyring`
- `HONKER_ARCHITECTURE_IMPL.md` §8 Phase 5d row

## Out of scope (YAGNI)
- Per-account cloud AI opt-in **enforcement** logic. The column lands in P3 (AC-P3-2), but the enforcement read path is P4.
- A web UI for account management. That's P5.
- Apple `iCloud+ Hide My Email` integration or any non-app-password Apple flow.
- OAuth refresh for Apple (IMAP doesn't have one).
- Multi-Microsoft-tenant support (assume single tenant per account).
- Account "groups" / aliases / signatures.
- Email-sending OAuth scope (read-only for P3; sending lands in a later phase).

## Effort tier
**L (8–20hr)** — three distinct OAuth flows + credential backend + accounts schema + migration + 15+ tests. Likely **two sessions**.

---

# Phase P4 — Phase 5f: Per-account cloud AI opt-in

## Goal
Each account independently controls whether its messages may be sent to cloud AI providers; the global `ai_allow_cloud_inference` flag becomes a hard ceiling (must be true) and per-account `cloud_ai_opt_in` is the per-message gate.

## Acceptance criteria
- [ ] **AC-P4-1:** `accounts.cloud_ai_opt_in` column from AC-P3-2 is now read-and-enforced. Default remains `False`.
- [ ] **AC-P4-2:** Every AI provider call site that processes message content takes an `account_id` parameter. The `AuditedAIProvider.complete()` wrapper (or a new pre-flight check) refuses cloud providers when `accounts.where(id=account_id).cloud_ai_opt_in == False`, falls back to Ollama, and emits `AI_INFERENCE_DENIED` with `reason="per_account_opt_out"`.
- [ ] **AC-P4-3:** Truth table — gate-arbiter will run this matrix:
   | global flag | per-account | requested provider | expected outcome |
   |---|---|---|---|
   | False | False | cloud | DENIED |
   | False | True  | cloud | DENIED (global is ceiling) |
   | True  | False | cloud | DENIED (per-account opt-out) |
   | True  | True  | cloud | ALLOWED |
   | any   | any   | ollama| ALLOWED |
- [ ] **AC-P4-4:** CLI: `mysa-mail auth set-ai-consent <account_id> --allow-cloud` and `--deny-cloud` flip the bit and emit an audit event of a **new** enum value: `AI_CONSENT_CHANGED`.
- [ ] **AC-P4-5:** At least 6 new unit tests covering each row of the truth table + 2 audit-emission tests.
- [ ] **AC-P4-6:** Existing AI provider tests still pass without modification (`account_id` defaults to a sentinel that behaves as opt-out).
- [ ] **AC-P4-7:** IMPL doc §8 Phase 5f row updates to ✅ Done.

## Pre-flight blockers
- **PB-P4-A:** P3 must be complete; the `accounts` table and column must exist.
- **PB-P4-B:** Decide what happens when an AI call site doesn't know which account a message belongs to. 🎲 **Call:** Treat unknown-account as `cloud_ai_opt_in=False` (deny cloud). Rationale: secure default; failures will be loud and easy to fix.
- **PB-P4-C:** Add `AI_CONSENT_CHANGED` to `AuditEventType` enum before AC-P4-4 work begins.

## Build scope
**Files to modify:**
- `mysa_mail/ai/provider.py` — accept and check `account_id`
- `mysa_mail/ai/{summarize,reply_service}.py` — thread `account_id` through call sites
- `mysa_mail/security/audit.py` — add `AI_CONSENT_CHANGED` enum value
- `mysa_mail/cli/auth.py` — add `set-ai-consent` command
- `mysa_mail/auth/accounts.py` — `set_cloud_ai_opt_in(account_id, allowed)` method
- `tests/unit/test_ai_provider.py` — new truth-table tests
- `HONKER_ARCHITECTURE_IMPL.md` §8 Phase 5f row

**Files NOT to touch:**
- The global `ai_allow_cloud_inference` flag — its semantics and default stay.

## Out of scope (YAGNI)
- Web UI toggle for per-account consent (that's P5).
- Per-AI-task-type consent (e.g., "summarize is OK but reply-draft is not") — single bit per account.
- Time-bounded consent ("allow for 30 days").

## Effort tier
**S (1–3hr)**

---

# Phase P5 — Frontend AI components + account switcher

## Goal
The web UI presents a working `AccountSwitcher` (per `MYSA_MULTI_MAILBOX_UX_ADR.md` §5.1) and the AI summary/reply components respect per-account cloud-AI consent.

## Acceptance criteria
- [ ] **AC-P5-1:** `web/src/lib/components/accounts/AccountSwitcher.svelte` implements the spec from `MYSA_MULTI_MAILBOX_UX_ADR.md` §5.1: "All Mailboxes" entry at top, per-account accent dot, emits `scope: 'all' | <account_id>` event.
- [ ] **AC-P5-2:** A new `/accounts` settings page lists attached accounts with: provider icon, email address, status, last sync time, **cloud-AI consent toggle** (calls AC-P4-4 endpoint).
- [ ] **AC-P5-3:** AI summary component (existing) shows a "Cloud" or "Local" badge indicating which provider produced the summary. Reads from a new field in the summary response payload — backend must include `provider_used` and `is_cloud` in `/api/ai/summarize` response.
- [ ] **AC-P5-4:** When cloud is denied for an account, the AI summary component shows a non-blocking inline hint ("Using local AI — change in Account Settings") with a link to AC-P5-2.
- [ ] **AC-P5-5:** AccountSwitcher state persists across reloads (localStorage).
- [ ] **AC-P5-6:** At least 3 component tests (vitest) and 1 Playwright E2E (qa-kitten owns) covering: switcher dropdown opens, selecting an account filters the inbox, settings toggle round-trips.
- [ ] **AC-P5-7:** No regression in existing `web/` test suite.
- [ ] **AC-P5-8:** Accessibility: AccountSwitcher and consent toggle pass `axe-core` zero violations.

## Pre-flight blockers
- **PB-P5-A:** P3 backend endpoints for account list/CRUD exist (HTTP surface for `AccountRegistry`).
- **PB-P5-B:** P4 endpoint for per-account consent toggle exists.
- **PB-P5-C:** `MYSA_MULTI_MAILBOX_UX_ADR.md` status confirmed as `Accepted` (cannot build against a Draft).
- **PB-P5-D:** Decide whether to ship P5 *before* P6 (FE polish). 🎲 **Call:** P5 ships *before* P6. Rationale: polish-pass commits over a freshly-changed feature surface guarantees rework. Land the feature, then polish.

## Build scope
**Files to create:**
- `web/src/lib/components/accounts/AccountSwitcher.svelte`
- `web/src/lib/components/accounts/AccountSettingsPage.svelte`
- `web/src/lib/components/accounts/ConsentToggle.svelte`
- `web/src/lib/components/ai/ProviderBadge.svelte`
- `web/src/routes/accounts/+page.svelte` (and `+page.ts` loader)
- `web/tests/components/AccountSwitcher.test.ts`
- `web/tests/components/ConsentToggle.test.ts`
- `web/tests/e2e/account-switcher.spec.ts`

**Files to modify:**
- `web/src/lib/components/ai/SummaryCard.svelte` (add badge + hint)
- `web/src/lib/stores/accounts.ts` (add switcher state)
- `mysa_mail/api/routes/ai.py` — include `provider_used` + `is_cloud` in response

## Out of scope (YAGNI)
- Color system overhaul. AccountSwitcher uses existing accent tokens from the UX ADR.
- Brand-color picker per account (UX ADR §5.1 specifies four fixed slots).
- Account-creation flow in the UI (CLI is sufficient for the build-loop; web onboarding is a separate phase).
- Multi-window account switching.

## Effort tier
**M (4–8hr)**

---

# Phase P6 — Group E frontend polish commit

## Goal
The ~30 `.svelte` files of accumulated lint / a11y / minor-refactor work land as a single coherent commit on top of the now-stable P5 feature surface.

## Acceptance criteria
- [ ] **AC-P6-1:** Single commit titled `chore(web): polish pass — a11y, lint, minor refactors` (or similar).
- [ ] **AC-P6-2:** Tyler has spent ≥ 5 minutes reading `git diff web/` and confirms no surprise architectural changes.
- [ ] **AC-P6-3:** `web/package-lock.json` regenerates cleanly if needed.
- [ ] **AC-P6-4:** Web test suite passes after merge.
- [ ] **AC-P6-5:** `vite.config.ts` change has been explained in the commit message (the +71-line diff needs a "what and why" line).
- [ ] **AC-P6-6:** No P5 file is in the polish commit (clean separation).

## Pre-flight blockers
- **PB-P6-A:** P5 must be committed first.
- **PB-P6-B:** Resolve any conflicts P5 introduced against the dirty Group E tree.

## Build scope
Whatever's in the dirty tree at commit time, minus anything that conflicts with P5.

## Out of scope (YAGNI)
- Adding *new* polish "while we're in there." If it wasn't in the dirty tree, it doesn't ship in P6.

## Effort tier
**XS (<1hr)** (assuming no conflicts).

---

# Phase P7 — Phase 7b prep: AppleScript bridge ADR draft

## Goal
A **draft** ADR (`HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md`) is written and lands at the repo root with status `Draft — Not Implemented`. No code.

## Acceptance criteria
- [ ] **AC-P7-1:** File exists at repo root with the four standard ADR sections: Context, Decision, Consequences, Alternatives Considered.
- [ ] **AC-P7-2:** Status banner reads `Draft — Not Implemented (YYYY-MM-DD)`.
- [ ] **AC-P7-3:** Document covers: why AppleScript over JXA, fragility surface (macOS version churn, Mail.app schema), permission model (TCC Automation prompt), failure modes, idempotency story, how it composes with `providers/apple_native.py` (read path) and `providers/apple.py` (IMAP write path).
- [ ] **AC-P7-4:** Includes an explicit "What blocks this from leaving Draft" checklist (e.g., "Tested on macOS 15 and 26; benchmarked write throughput; TCC prompt UX validated").
- [ ] **AC-P7-5:** IMPL doc §8 Phase 7b row updates the "Status" cell to `⏳ Deferred (draft ADR-003)`.

## Pre-flight blockers
- **PB-P7-A:** None for the ADR draft itself. Real implementation is blocked on P3 (auth/) and ideally P5 (FE surface for the AppleScript-driven account).

## Build scope
- `HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md` (new, draft)
- `HONKER_ARCHITECTURE_IMPL.md` §8 row update

## Out of scope (YAGNI)
- Any `.applescript` files. Any `osascript` shell-outs. Any `mysa_mail/providers/apple_script.py`. Zero code.

## Effort tier
**XS (<1hr)**

---

# Risk Register (cross-phase)

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Integration tests fail on P1 dirty tree | Medium | High (blocks all downstream) | Run integration suite **first** in P1; expand P1 scope to fix rather than punting. |
| `services/calendar.py` 536-line diff hides a regression | Medium | High | AC-P1-8 requires human read before commit. |
| Keychain backend unavailable in CI | Medium | Medium | Fernet fallback (AC-P3-3) tested explicitly with `keyring.backends.fail.Keyring`. |
| OAuth client registration friction blocks P3 | High | High | PB-P3-B flagged as Tyler-action well before P3 starts. |
| Per-account consent introduces backwards-incompat for existing AI callers | Medium | Medium | `account_id` defaults to sentinel = deny-cloud (AC-P4-2 + PB-P4-B). |
| `MYSA_MULTI_MAILBOX_UX_ADR.md` status ambiguity blocks P5 | High | Medium | AC-P1-9 forces banner resolution during P1. |
| Frontend polish commit (P6) clobbers P5 work | Medium | Medium | Strict ordering: P5 before P6, AC-P6-6 enforces separation. |
| Audit emission becomes a hot path | Low | Medium | AC-P2-4 mandates non-blocking pattern; existing `AuditedAIProvider` precedent is correct shape. |

---

# Wiggum-loop Orchestration Plan

The autonomous build loop chains agents as follows. **Each phase P1–P7 runs the full loop.** No phase is "done" until its final gate passes.

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  [planning-agent: BUILD_GOALS.md]  ──────┐                          │
│           (this doc)                     │                          │
│                                          ▼                          │
│                              [release-gate-arbiter: gate criteria]  │
│                                          │                          │
│                                          ▼                          │
│                              ┌──── per-phase loop ──────────────┐   │
│                              │                                  │   │
│                              │  [code-puppy: build]             │   │
│                              │           │                      │   │
│                              │           ▼                      │   │
│                              │  [code-puppy: tests local]       │   │
│                              │           │                      │   │
│                              │           ▼                      │   │
│                              │  [release-gate-arbiter: re-check]│   │
│                              │           │                      │   │
│                              │   ┌───────┴───────┐              │   │
│                              │  pass            fail            │   │
│                              │   │              │               │   │
│                              │   │              └─→ loop back ──┤   │
│                              │   ▼                              │   │
│                              │  [qa-kitten: E2E if FE phase]    │   │
│                              │  [qa-expert: E2E if BE phase]    │   │
│                              │           │                      │   │
│                              │           ▼                      │   │
│                              │  [release-gate-arbiter: final]   │   │
│                              │           │                      │   │
│                              └───────────┼──────────────────────┘   │
│                                          │                          │
│                                          ▼                          │
│                              [epistemic-architect: OODA review]     │
│                                          │                          │
│                                          ▼                          │
│                              [code-puppy: commit + push]            │
│                                          │                          │
│                                          ▼                          │
│                              [next phase or SHIP]                   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

**Per-phase agent assignments:**

| Phase | Build agent | E2E agent | Notes |
|---|---|---|---|
| P1 | code-puppy | qa-kitten (integration suite proxy) | Heavy on test-running, light on coding |
| P2 | code-puppy | code-puppy local pytest | Pure backend |
| P3 | code-puppy (likely **two passes**) | code-puppy + manual smoke by Tyler | Real OAuth requires Tyler-in-the-loop |
| P4 | code-puppy | code-puppy local pytest | Truth-table is mechanically checkable |
| P5 | code-puppy | qa-kitten | Frontend → kitten owns E2E |
| P6 | code-puppy | qa-kitten | Smoke only, polish doesn't change behavior |
| P7 | code-puppy (writing prose) | n/a | ADR draft, no executable |

> **Note (code-puppy-9f499d):** The planning-agent's original doc referenced a `qa-expert` agent that isn't in this code-puppy build's agent list. Backend test execution falls to `code-puppy` (running pytest locally) until/unless a dedicated backend-QA agent is added.

**Loop exit conditions:**
- **Pass:** release-gate-arbiter signs off on every AC in the phase → epistemic-architect confirms no regression in project posture → commit + push → advance.
- **Fail (max 3 inner loops):** Escalate to Tyler with: (a) the failing AC, (b) the gate-arbiter's evidence, (c) code-puppy's last-attempted fix, (d) a recommended next move from planning-agent.
- **Stop:** Any agent surfaces a finding that invalidates a downstream phase's assumptions — planning-agent updates BUILD_GOALS.md before resuming.

**State carried between phases:**
- `BUILD_GOALS.md` (this doc) — source of truth; planning-agent may amend between phases as new findings emerge.
- `IMPL doc §8 phase status table` — updated by code-puppy as each phase closes.
- `PROJECT_STATUS.md` + the GitHub Pages dashboard — regenerated by `scripts/build_status_site.py` after each phase commit.
- Audit log — grows monotonically; not a between-phase signal but a final-gate input.

**Final-ship gate (after P7):**
1. All phases ✅ in IMPL §8.
2. Full test suite green: unit + architecture + integration + web component + Playwright.
3. `pytest --cov` ≥ existing baseline coverage.
4. `mysa-mail auth list` shows two real accounts, `mysa-mail inbox` returns interleaved messages.
5. epistemic-architect produces a written "ship/no-ship" recommendation.
6. Tyler approves.

---

*End of BUILD_GOALS.md*
