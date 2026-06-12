# GATE_CRITERIA.md — Adversarial Gate Review of `BUILD_GOALS.md`

> **Reviewer:** `release-gate-arbiter-6c1503` (Sword of Ultimate Truths)
> **Target doc:** `BUILD_GOALS.md` @ `develop` commit `aa3bfec`
> **Companion evidence read:** `HONKER_ARCHITECTURE_IMPL.md`, `MYSA_MULTI_MAILBOX_UX_ADR.md`, `PROJECT_STATUS.md`, `UNCOMMITTED_WORK_TRIAGE.md`, `requirements.md`, current working tree under `mysa_mail/`
> **Date:** 2026-05-28
> **Verdict:** **ACCEPTED WITH AMENDMENTS — BLOCKED on §2.P1 (AC-P1-2 falsified by working tree) and §3 (audit tamper-evidence + existing-plaintext-token migration).** Do not start P1 until the amendments in §4 are merged into `BUILD_GOALS.md`.

---

## §1 — Verdicts on the five 🎲 calls

I am the gate, not the planner. My job is to challenge. Three of five calls survive my swing; two need an edit.

### 🎲 Call 1 — Explicit `await log_event(...)` over decorator pattern (P2)
**Verdict: ACCEPT (with one amendment).**

The rationale ("decorator magic produced the original gap; explicit calls are grep-able") is correct in spirit but solves the wrong half of the problem. Explicit calls are equally forget-able — the safety net is the fitness function in `AC-P2-7`, not the calling convention. A decorator with a fitness function is identical in safety to an explicit call with a fitness function. The choice is style, not correctness.

**Amendment to BUILD_GOALS.md:** In P2, hoist `AC-P2-7` (architecture test asserting per-route emission-site presence) to the TOP of the AC list and require it land BEFORE any emission code — TDD-style. The architecture test must enumerate *every* route handler it requires an emission for (whitelist, not "any emission anywhere"), or it will pass on a single decorative `log_event` call and miss the rest.

---

### 🎲 Call 2 — Keychain primary + Fernet fallback for credential storage (P3)
**Verdict: AMEND. The dice call is half-right; it is missing the bigger problem.**

**The undiscussed elephant:** `mysa_mail/providers/manager.py` lines 76–78, 164–177, 298–360, 423–425 **already** persist `access_token` and `refresh_token` as **plaintext TEXT columns** in `mysa_mail.sqlite`. This is a live security regression today, not a future risk. P3 as currently scoped *adds* a secure path but does not *remove* the insecure one. AC-P3-9 (regex grep for `ya29.*` tokens) will return matches against the existing database file on Tyler's machine the moment it runs.

Secondary issue: Fernet fallback with the key at `~/.config/mysa-mail/key` chmod 600 buys you exactly one thing — protection against another *unprivileged* local user. Against the actual threat model for a personal-laptop email tool (full-disk-read malware, lost laptop without FileVault), it is equivalent to plaintext. It is acceptable as a CI-only fallback. It is **not** acceptable as a production runtime path on a fresh Mac without keychain.

**Amendments to BUILD_GOALS.md:**

1. **New AC-P3-13:** "Migration `engine_migrations_002_purge_plaintext_tokens` exists and is verified: after running it on a DB that previously held plaintext tokens, `sqlite3 mysa_mail.sqlite 'SELECT access_token, refresh_token FROM accounts'` returns `NULL` for every row. The migration is idempotent and emits one `AUTH_TOKEN_REFRESH` audit event per account migrated."
2. **New AC-P3-14:** "The `access_token` and `refresh_token` TEXT columns in `accounts` are dropped (or renamed to `*_deprecated` with a NOT NULL DEFAULT NULL constraint) in the same migration. A fitness function in `tests/architecture/test_auth_contracts.py` asserts these column names do not appear in the live schema."
3. **Edit AC-P3-3:** Change "fall back to an `Fernet`-encrypted SQLite column on other platforms" to "fall back to an `Fernet`-encrypted SQLite column **on CI/test platforms only**; on a production runtime where the platform keyring is unavailable, the auth subsystem MUST refuse to persist credentials and surface a clear error to Tyler. No on-disk Fernet key file in production."
4. **New PB-P3-G:** "Snapshot the existing `mysa_mail.sqlite` `accounts` table before P3 starts and verify the migration in (AC-P3-13) round-trips it. Failure to migrate cleanly = P3 expands to include migration repair, not silent data loss."

---

### 🎲 Call 3 — Treat unknown-account as `cloud_ai_opt_in=False` (P4)
**Verdict: ACCEPT (with one amendment).**

The default is correct. The "failures will be loud" claim is not — a silent fallback to Ollama is exactly the kind of thing nobody notices for six months.

**Amendments to BUILD_GOALS.md:**

1. **Edit AC-P4-2:** Distinguish two deny reasons. `reason="per_account_opt_out"` for the explicit-deny path. `reason="missing_account_id"` for the unknown-account path. Both are audited, but the latter is a code smell that the call site forgot to thread `account_id` through.
2. **New AC-P4-8:** "A fitness function in `tests/architecture/test_ai_provider_contracts.py` enumerates every call site of `AIProvider.complete()` and asserts each one threads a non-None `account_id`. Sentinel-only callers (e.g. system-level prompts, tests) are an explicit whitelist with rationale in the test docstring." If you do not enumerate, you will ship `missing_account_id` denials forever.
3. **New AC-P4-9:** "Network-isolation test: a pytest fixture monkeypatches the cloud provider HTTP client to raise on any outbound socket. With per-account opt-in off, `AuditedAIProvider.complete()` must complete without raising — proving the cloud path was never even attempted." This is the inverse-provable test for Tyler's data-residency question.

---

### 🎲 Call 4 — P5 before P6 (feature before polish)
**Verdict: ACCEPT (with one amendment).**

The reasoning is correct. Polish over freshly-changed surfaces is rework. The dice call survives.

**The hidden cost:** the ~30 uncommitted `.svelte` polish files sit in the working tree across all of P3 → P4 → P5 (likely two-plus sessions). Every additional day they sit, divergence grows. If P5 changes `SummaryCard.svelte` or any file the polish pass also touched, the rebase is painful.

**Amendment to BUILD_GOALS.md:**

1. **New PB-P5-E:** "Before P5 starts, run `git stash push -m 'group-e-polish-snapshot' web/` and tag the stash SHA in `BUILD_GOALS.md`. P6 begins by popping that stash and three-way-merging against the post-P5 tree. If conflicts touch more than 5 files, P6 escalates to a per-file review rather than 'apply blindly'."
2. **New AC-P6-7:** "For every file in the P6 commit that *also* changed during P5, the commit message contains a one-line note: `polish-on-top-of-feature: <filename>: <semantic delta>`. No bare 'lint' commits over freshly-changed feature code."

---

### 🎲 Call 5 — `MYSA_MULTI_MAILBOX_UX_ADR.md` defaults to `Draft` during P1
**Verdict: CHALLENGE. The dice call and the actual file disagree, and `AC-P1-9` rejects the file's real value.**

I read `MYSA_MULTI_MAILBOX_UX_ADR.md` line 4. Status reads literally:

```
**Status:** Proposed
```

Not `Draft`. Not `Accepted`. `AC-P1-9` requires the banner be "confirmed as `Draft` or `Accepted` (not both, not missing)." On the current tree, **`AC-P1-9` fails by definition** — `Proposed` is neither. The dice call defaults to `Draft`; the file already declares `Proposed`. Two contradictory statuses live in the same workspace.

**Amendment to BUILD_GOALS.md:** Pick one of:
- **(a)** Edit `AC-P1-9` to accept the three-value vocabulary `{Draft, Proposed, Accepted}` and require the value match the ADR convention published elsewhere in the repo (if such a convention exists — I did not find one).
- **(b)** Edit `MYSA_MULTI_MAILBOX_UX_ADR.md` line 4 from `Status: Proposed` to `Status: Draft` as part of P1's commit C, and edit the dice-call rationale to acknowledge the rename.

I do not care which. I care that the AC and the file agree. Right now they do not, and "the gate" would have to fail P1 on a status-string mismatch — exactly the kind of theater that makes gates unloved.

---

## §2 — Pillar-by-pillar adversarial review (P1–P7)

I apply the 8 pillars (Requirements Closure / Code Review / Security / Infrastructure / Stack Coherence / Cost / Maintenance / Rollback) at the level relevant to a single-user FastAPI+SvelteKit personal tool. Cost is largely N/A; Infrastructure becomes "process and storage discipline."

---

### Phase P1 — Land Group B/C (honker engine + call-site refactors)

**Pillars satisfied by ACs as written:**
- *Requirements Closure:* AC-P1-1 through AC-P1-7 give grep-able, falsifiable post-commit invariants. Good.
- *Code Review:* AC-P1-8 forces a human read of the 536-line `services/calendar.py` diff. Good.
- *Stack Coherence:* Removal of `dbos` import surface is enforced (AC-P1-6, AC-P1-7).

**Pillars at risk — concrete gaps:**

1. **AC-P1-2 is falsified by the working tree.** It expects Group B to add:
   - `mysa_mail/engine/workers.py` — **does not exist on disk**
   - `mysa_mail/engine/streams.py` — **does not exist on disk**
   - `mysa_mail/engine/jobs/gmail_ops.py` — **does not exist on disk**
   - `mysa_mail/engine/jobs/apple_ops.py` — **does not exist on disk**
   - `mysa_mail/engine/jobs/unsubscribe.py` — **does not exist on disk**

   Verified by `ls mysa_mail/engine/` and `ls mysa_mail/engine/jobs/`. Only `__init__, alpha_risk, core, locks, migrations, notify_ws, outbox, queues, rate_limits, scheduled` plus `jobs/{__init__, base, graph_ops}` exist. **AC-P1-2 cannot pass as currently written.**

   This is not a minor doc nit. The missing `gmail_ops.py` and `apple_ops.py` mean that **destructive mutations on Gmail and Apple accounts have no engine outbox path today** — only Microsoft Graph does. This invalidates the implicit assumption behind P3's `AC-P3-6` ("two-account smoke test"). A move/delete on the Gmail account will either crash or bypass the outbox entirely.

2. **AC-P1-5 ("integration tests pass") has no fallback for `os.environ` / network-dependent tests.** Honker's `engine/outbox.py` is 129 lines; the integration test is 1 file. If the integration test transitively requires Microsoft Graph credentials or a live `ollama` daemon, "passes" is a configuration question, not a code question. The AC needs to specify the deterministic-CI subset.

3. **No rollback plan.** Pillar 8 unsatisfied. "Revert commits B and C" is fine for code, but `engine/migrations.py` creates new tables — what happens to existing `engine_queue` / `engine_outbox` rows on revert?

4. **`uv.lock` (671 lines of generated diff) is in Group C with zero verification AC.** PB-P1-C only requires `uv lock --check`; it does not require a CVE scan on the lock-delta. With 57 open dependabot alerts on this repo right now (21 high), shipping a 671-line lock diff unscanned is a regression risk.

5. **Audit log gap is acknowledged but not measured.** Group C touches `api/routes/messages.py` (which has `delete_message`, `move_message`, `archive_message` handlers per `grep -n "async def" mysa_mail/api/routes/messages.py`) without adding emission. That is correct per the P1/P2 split, but no AC tracks the count of mutation handlers that ship without emission so P2 has a known target.

**Adversarial questions I would ask before signing P1 off:**

1. Show me the `wc -l mysa_mail/engine/jobs/*.py` output. If any file is under 20 lines, why does PB-P1-B's threshold not flag it? (`jobs/base.py` is 30 lines, `alpha_risk.py` is 34 — narrowly above. Is "non-trivial body > 20 lines" actually the right check, or is it counting imports?)
2. The 536-line `services/calendar.py` diff — has it been read by Tyler this session, or is the AC just an unverified promise?
3. What happens if `tests/integration/test_engine_outbox.py` requires a real Graph token? Does CI skip it, fail it, or pass it falsely?
4. Why is `MYSA_MULTI_MAILBOX_UX_ADR.md` in P1 at all? It is unrelated to the engine landing. AC-P1-9 mixes concerns.
5. What is the exact `git diff --stat` line count Group B+C is expected to produce? Without a budget, you cannot detect drift.

**Required additions to BUILD_GOALS.md before P1 can pass my gate:**

- **AC-P1-2 must be rewritten** to match reality. Either remove `workers.py`, `streams.py`, `gmail_ops.py`, `apple_ops.py`, `unsubscribe.py` from the expected file list **and** acknowledge in the AC that "Gmail and Apple destructive ops are not routed through the outbox in P1" (with a tracking TODO for the deferred work), OR expand P1 to include creating those files.
- **New AC-P1-11:** "`trivy fs --severity HIGH,CRITICAL` against `uv.lock` produces a CVE delta no worse than the pre-P1 baseline. Net-new high/critical CVEs introduced by Group C dependency changes block the commit. Existing CVEs are inventoried in a `SECURITY_BASELINE.md` companion file."
- **New AC-P1-12:** "Integration test gating documents the network-dependent subset: tests that require Microsoft Graph, Ollama, or any non-localhost socket are marked `@pytest.mark.network` and skipped in default CI runs. AC-P1-5 passes when the non-network subset is green."
- **New "Rollback plan" section in P1:** Specific steps. "Revert commits B and C in reverse order. Drop tables: `engine_queue`, `engine_outbox`, `engine_scheduled_runs`, `engine_locks`, `engine_alpha_risk`. Any in-flight outbox entries must be drained or explicitly discarded — document which." Time budget: <15 minutes at 2am.
- **Move AC-P1-9 into P5's pre-flight blockers** (where the UX ADR actually matters). It does not belong in P1.

**Effort tier re-rate:** Planning agent says M (4–8hr). With the missing job-handler files and the existing-plaintext-token migration that *probably* should land here, I would re-rate as **L (8–20hr) or split P1 into P1a (engine landing) + P1b (call-site refactors + plaintext-token migration).**

---

### Phase P2 — Audit wiring

**Pillars satisfied:**
- *Requirements Closure:* ACs are testable, the architecture fitness function (AC-P2-7) is the right shape.
- *Code Review:* Non-blocking pattern (AC-P2-4) matches existing `AuditedAIProvider` precedent — good consistency.
- *Security:* Content-redaction unit test (AC-P2-3) is the right kind of fitness function — assertable, not aspirational.

**Pillars at risk — concrete gaps:**

1. **EMAIL_SEND is missing from the AC list.** Per `requirements.md` §1.1, "No Autonomous Sends" is one of four hard product invariants. `mysa_mail/api/routes/drafts.py` exposes a SEND endpoint. P2 enumerates `EMAIL_DELETE`, `EMAIL_MOVE`, and (conditionally) `AUTH_LOGIN`. It does not enumerate `EMAIL_SEND`. The audit log gap on the single most safety-critical operation is not addressed.

2. **AUTH_LOGIN deferral to P3 is wrong.** AC-P2-5 hedges: "If `mysa_mail/api/routes/auth.py` (or equivalent) exists, every successful authentication callback emits `AUTH_LOGIN`. If no auth route exists yet, this AC defers cleanly to Phase 5d." But `mysa_mail/api/routes/accounts.py` **already exists** with `add_microsoft_account`, `add_google_account`, `add_apple_account`, and `verify_account` handlers (verified via `grep`). These are auth events. They emit nothing today. P2 has no excuse to defer.

3. **EMAIL_DRAFT_CREATE / EMAIL_DRAFT_UPDATE / EMAIL_DRAFT_DELETE are in the enum** (lines 41–43 of `mysa_mail/security/audit.py`) and have no emission. P2 implicitly leaves them as "TODO comments" per the YAGNI clause. For a tool whose safety story is "drafts only, no auto-send," draft-lifecycle audit is not optional.

4. **No tamper-evidence on the audit log itself.** Verified by `grep -n "hash\|prev_hash\|signature\|chain" mysa_mail/security/audit.py` — only one match, `CREATE TABLE`. The audit log is a SQLite table with no row-chaining hash, no signature, no append-only OS-level enforcement. Anyone with write access to `mysa_mail.sqlite` can `UPDATE audit_events SET details = '{}'` and erase history. For "load-bearing audit" (P2's stated goal), this is structurally insufficient.

5. **Pillar 5 (Stack Coherence):** P2 adds zero new deps. ✅
6. **Pillar 6 (Cost):** N/A. ✅
7. **Pillar 7 (Maintenance):** Owner named (code-puppy / Tyler). Runbook absent — how does Tyler query the audit log? CLI command? SQL? Undocumented.
8. **Pillar 8 (Rollback):** Absent. "Revert the PR" suffices since this is pure-additive code emitting to an existing table. Document that explicitly.

**Adversarial questions:**
1. Where does `EMAIL_SEND` emission live in your AC matrix? (Answer required.)
2. The `accounts.py` route exists. Why is AC-P2-5 hedging?
3. If a malicious process can edit `mysa_mail.sqlite`, what stops it from rewriting `audit_events`? "It's local" is not an answer; the threat model includes "Tyler installs a bad VS Code extension."
4. AC-P2-7's `tests/architecture/test_audit_coverage.py` is one fitness function — what is its allowlist? If it asserts "≥1 emission per mutation route," it passes on a single `log_event("placeholder")` call.

**Required additions:**

- **Edit AC-P2-1** to enumerate the full mutation set: `EMAIL_DELETE`, `EMAIL_MOVE`, `EMAIL_ARCHIVE`, `EMAIL_SEND`, `EMAIL_DRAFT_CREATE`, `EMAIL_DRAFT_UPDATE`, `EMAIL_DRAFT_DELETE`. If a category is intentionally deferred, the deferral must be in `AC-P2-…-out-of-scope` and matched by an explicit waiver row in the audit-emission fitness function with `reason="deferred_to_phase_X"`.
- **Edit AC-P2-5** to drop the hedge. `accounts.py` exists; the four POST endpoints (Microsoft, Google, Apple, verify) must emit `AUTH_LOGIN` in P2, not P3.
- **New AC-P2-9:** "Architecture test `tests/architecture/test_audit_coverage.py` carries an explicit `EXPECTED_EMISSIONS` dict mapping `{route_handler_name → set[AuditEventType]}`. A handler in the dict with no emission fails. A handler with extra emissions warns. A handler absent from the dict — and present in the routes module — fails (whitelist, not blacklist)."
- **New AC-P2-10 (stretch, can defer to P2.5):** "Hash-chain the audit log. Each new row computes `sha256(prev_row.hash || serialize(payload))` and stores in a `row_hash` column. A verification CLI command `mysa-mail audit verify` walks the chain and reports tampering."  *If deferred, file a Monday ticket tagged `audit-tamper-evidence` so it does not fall off.*
- **Rollback plan:** "Pure-additive code. Revert commit. No DB schema changes." Document.

**Effort tier re-rate:** S→**M** if you do the full enumeration above; the dice-call decoration of "S (1–3hr)" assumes the smaller scope.

---

### Phase P3 — Phase 5d multi-account `mysa_mail/auth/` module

**Pillars satisfied:**
- *Requirements Closure:* Strong AC list (12 items). Fitness function for plaintext-token regex (AC-P3-9) is exactly the right shape.
- *Stack Coherence:* New deps explicitly listed (PB-P3-D): `msal`, `google-auth-oauthlib`, `keyring`. All three are mainstream, multi-vendor-backed. No "evaluating component" smell.

**Pillars at risk — concrete gaps:**

1. **The existing `providers/manager.py` plaintext token store is the elephant.** See §1 Call 2 above. AC-P3-9 will fail on the live DB unless a migration purges plaintext rows. AC-P3-13 and AC-P3-14 (proposed amendments) close this.

2. **The existing `api/routes/accounts.py` is the SECOND elephant.** It already implements Microsoft / Google / Apple OAuth endpoints. P3 does not say what happens to it: is it deleted? Refactored to call into `mysa_mail/auth/`? Left alone with two parallel auth paths? PB-P3-F acknowledges the existence but punts on the decision. **Decision must be in the AC list, not the blockers.**

3. **AC-P3-9's regex is weak.** It checks for Google (`ya29.`) and Microsoft (`EwA`) bearer-token prefixes, but not for Apple app-passwords (16-char `xxxx-xxxx-xxxx-xxxx`), generic OAuth refresh tokens (no fixed prefix), or PKCE code verifiers. A more correct fitness function uses entropy + Shannon thresholds, or — better — *enumerates the column allowlist* that may hold opaque credentials and asserts no other column does.

4. **Token refresh failure mode (AC-P3-8) is under-specified.** "Transitions account `status` to `error` and surfaces in `auth list`." What about: (a) does the refresh loop back off exponentially? (b) does a 401 from Graph hammer the refresh endpoint? (c) what happens to in-flight outbox jobs targeting an errored account — do they retry forever?

5. **OAuth client secrets storage (PB-P3-B):** "Store these in `.env` (or a new `~/.config/mysa-mail/oauth.toml`) — not committed to the repo." `.env` is in `.gitignore` (verified, it's a 753-byte file in repo root, listed in `.gitignore`). But that does not constitute a fitness function. A `gitleaks` pre-commit hook or CI check is required to prevent accidental client-secret commit.

6. **Apple app-password security:** AC-P3-1 lists `auth.apple.AppleIMAPAuthFlow` but provides no AC for app-password rotation, validation, or revocation handling. App-passwords are bearer credentials with no refresh semantics — a leak is permanent until manually revoked at appleid.apple.com. The AC list should reflect this asymmetry.

7. **Pillar 6 (Cost):** Apple, Google, Microsoft auth flows are free. ✅
8. **Pillar 7 (Maintenance):** No runbook AC for "what does Tyler do when refresh stops working at 2am." Required.
9. **Pillar 8 (Rollback):** Completely absent. P3 ships a new schema + new module + new CLI surface. Rollback is not "revert the PR" — there are now `accounts` rows + keychain entries to consider.

**Adversarial questions:**

1. What is `api/routes/accounts.py`'s fate? Delete, refactor, parallel-co-exist? Decide now.
2. Show me the AC that says "no OAuth client secret is ever committed." Where is the gitleaks gate?
3. The 15-test coverage floor (AC-P3-10) is generous, but does it cover the migration from existing-plaintext-tokens path? If not, "passes" hides the data-corruption risk.
4. What happens at runtime on macOS if Tyler revokes keychain access in System Settings? Does the app crash on next refresh, or degrade gracefully?
5. The L tier (8–20hr) is "two sessions." How is state checkpointed between sessions? Half-applied schema = nobody's friend.

**Required additions:**

- **AC-P3-13 + AC-P3-14** as written above in §1 Call 2 (plaintext-token migration + column drop).
- **New AC-P3-15:** "`api/routes/accounts.py`'s OAuth endpoints are refactored to delegate to `mysa_mail.auth.{microsoft,google,apple}` flow modules. The route layer holds no credential persistence logic. Verified by `grep -n 'access_token\|refresh_token' mysa_mail/api/routes/accounts.py` returning zero matches after P3 lands."
- **New AC-P3-16:** "Pre-commit and CI both run `gitleaks protect --staged` and `gitleaks detect --no-git`. Any OAuth client secret committed to the repo fails CI."
- **New AC-P3-17:** "Token refresh failure backs off exponentially (1s → 2s → 4s → … capped at 5min). After 5 consecutive failures, account `status = 'error'` and refresh loop pauses until manual `auth refresh <account_id>` is invoked. Verified by `tests/unit/test_auth_refresh.py::test_refresh_backoff`."
- **New AC-P3-18:** "Runbook entry in `DEPLOYMENT_GUIDE.md` (or new `RUNBOOK.md`): 'How to revoke and re-attach an account.' Includes keychain-entry deletion steps and `auth remove` + `auth add` sequence."
- **Rollback plan:** Specific steps. "Revert commit. Drop `accounts` and `credentials` tables (or rename `_deprecated`). Delete keychain entries `mysa-mail/<account_id>` for every attached account. Estimated time: 10 min."

**Effort tier:** L is correct, possibly XL with the amendments above. Two sessions is a guess; the migration session alone may eat one of them.

---

### Phase P4 — Phase 5f per-account cloud AI opt-in

**Pillars satisfied:**
- *Requirements Closure:* Truth table (AC-P4-3) is the gold standard for falsifiable logic specs. Best AC in the doc.
- *Security:* Default-deny posture (PB-P4-B) is correct.
- *Stack Coherence:* No new deps. ✅

**Pillars at risk — concrete gaps:**

1. **No network-isolation test.** Tyler's explicit question: "is there a test that proves a denied call NEVER reached cloud?" Answer per current ACs: no. See AC-P4-9 amendment in §1 Call 3.

2. **`AI_CONSENT_CHANGED` enum value (AC-P4-4) needs `actor` capture.** Who flipped the bit? CLI invocation, web UI (P5), or programmatic? Required for non-repudiation.

3. **Backward compat (AC-P4-6):** "Existing AI provider tests still pass without modification (`account_id` defaults to a sentinel that behaves as opt-out)." This is correct in spirit but the sentinel is a footgun. If a production call site forgets to pass `account_id`, it gets the test sentinel and silently denies cloud. The fitness function in AC-P4-8 (proposed) addresses this; without it, the sentinel is dangerous.

4. **Pillar 7 (Maintenance):** UI surface for the toggle is P5. What about a CLI? AC-P4-4 has `auth set-ai-consent`. Good. Does `auth list` show the current consent state? Should.
5. **Pillar 8 (Rollback):** Absent. Reverting P4 mid-flight leaves `accounts.cloud_ai_opt_in` columns populated but unused. Document.

**Adversarial questions:**

1. Where is the network-deny test?
2. What is the sentinel value, and is it distinguishable in the audit log from "Tyler explicitly opted out"?
3. If Tyler sets `cloud_ai_opt_in=True` for an account, does it persist across token refresh?

**Required additions:**

- **AC-P4-8 and AC-P4-9** as written above in §1 Call 3.
- **Edit AC-P4-4:** Include `actor` field on `AI_CONSENT_CHANGED` audit emission. CLI invocation = `actor="cli:<username>"`; web UI = `actor="web:<session_id>"`; programmatic = `actor="api:<token_subject>"`.
- **Edit AC-P4-2:** Be explicit about the sentinel value used by default. Suggest `account_id="__legacy_unscoped__"` so it's immediately searchable in logs.
- **New AC-P4-10:** "`mysa-mail auth list` displays the current `cloud_ai_opt_in` value per account in a `Cloud-AI` column."
- **Rollback plan:** "Revert commit. Column remains in schema (additive, not destructive). No data loss."

**Effort tier:** S is plausible *if* the network-deny test is small. Honestly S→**M** with the additions.

---

### Phase P5 — Frontend AI components + account switcher

**Pillars satisfied:**
- *Requirements Closure:* AC list maps cleanly to UX ADR §5.1.
- *Code Review:* Test additions (AC-P5-6) cover unit + E2E. Good.
- *Maintenance:* Accessibility AC (AC-P5-8) is concrete (`axe-core` zero violations).

**Pillars at risk — concrete gaps:**

1. **AC-P5-8 ("axe-core zero violations") is necessary but not sufficient.** Per `release-gate-arbiter` doctrine: 43% of WCAG 2.2 requires manual testing. AC-P5-8 catches the 57%. Need an AC for the rest, even if it's just "manual keyboard-only walkthrough by Tyler with a 5-item checklist."

2. **PB-P5-C ("`MYSA_MULTI_MAILBOX_UX_ADR.md` status confirmed as `Accepted`") interacts badly with the Call-5 amendment.** If the file is `Draft` (per dice call), P5 blocks on its promotion to `Accepted` — but the promotion criteria are not in `BUILD_GOALS.md`. What is the gate from Draft → Accepted? Needs a one-liner.

3. **Consent toggle (AC-P5-2) round-trips to the AC-P4-4 endpoint.** What is the endpoint? P4 specifies a CLI command. Web UI calling CLI is not a thing. P5 implicitly requires a `POST /api/accounts/{id}/ai-consent` endpoint that P4 does not document. Cross-phase contract gap.

4. **localStorage persistence (AC-P5-5)** has no AC for "what happens if localStorage holds an account_id that no longer exists" (account was removed). Sentinel-to-`all` fallback? Crash?

5. **Provider badge "Cloud" / "Local" (AC-P5-3)** requires backend response shape change. Documented in the AC. ✅
6. **Pillar 6 (Cost):** N/A.
7. **Pillar 7 (Maintenance):** No runbook AC for "what does Tyler see when an account is in `error` state?" Empty switcher? Red dot? Spec it.
8. **Pillar 8 (Rollback):** Absent. Pure web revert is fine since no persistent state changes; document.

**Adversarial questions:**

1. Is the `POST /api/accounts/{id}/ai-consent` endpoint a P4 deliverable or a P5 one? It's currently neither.
2. What happens when `axe-core` warns on a third-party component (e.g., a date picker)? Is the AC "zero violations including third-party" or "zero violations from our code"? Spec it.
3. localStorage contains stale `account_id`. What is the UX?

**Required additions:**

- **Edit AC-P4-4** (P4!) to add: "HTTP endpoint `POST /api/accounts/{id}/ai-consent` accepts `{allow_cloud: bool}` and round-trips through `AccountRegistry.set_cloud_ai_opt_in()`." (This is the cross-phase contract gap surfaced above.)
- **New AC-P5-9:** "Stale `localStorage` `selected_account_id` that does not match any current account silently falls back to `scope: 'all'` on app load. Verified by a Playwright test that pre-populates localStorage with a fake UUID, then loads the app, then asserts the switcher shows 'All Mailboxes'."
- **New AC-P5-10:** "Manual a11y checklist (in `web/QA_CHECKLIST.md`): keyboard-only navigation to AccountSwitcher + activation + selection; screen-reader announcement on account switch; consent toggle has `aria-pressed` matching the bound boolean. Tyler signs off in a checklist commented on the PR."
- **Rollback plan:** "Revert web/ commit. Backend `provider_used` / `is_cloud` response fields remain (harmless). localStorage gets stale — clear on next deploy via versioned key."

**Effort tier:** M is plausible.

---

### Phase P6 — Frontend polish commit

**Pillars satisfied:**
- *Requirements Closure:* Minimal, intentional. Good scope discipline.
- *Code Review:* AC-P6-2 requires human read. Good.

**Pillars at risk — concrete gaps:**

1. **AC-P6-2 ("Tyler reads diff for ≥5 minutes")** is unverifiable. There is no signal of "I read it." Either drop the time floor and require a checklist line in the commit message, or accept that this AC is theater.

2. **`vite.config.ts` +71-line diff (AC-P6-5)** — the AC says "explained in commit message." OK. But what is the change? If it's a new plugin, it adds a supply-chain dependency. Should run through Stack Coherence pillar even at "polish" time.

3. **AC-P6-3 ("`package-lock.json` regenerates cleanly if needed")** is conditional and vague. Either it changed or it didn't. If it changed, run `trivy fs package-lock.json` on the delta.

4. **Pillar 5 (Stack Coherence):** Polish commits famously sneak in new deps. AC-P6-2 catches semantic changes but not `npm install some-new-thing` followed by lint conformance. Required: explicit AC that `git diff package.json` shows zero additions in `dependencies`/`devDependencies` unless justified.

5. **Pillar 8 (Rollback):** Trivial revert; document.

**Adversarial questions:**

1. What does the +71-line `vite.config.ts` diff actually do?
2. Were any `package.json` deps added during the polish pass? (Tyler should run `git diff web/package.json` and read.)
3. AC-P6-7 (my proposed amendment) — has the file-overlap list been computed?

**Required additions:**

- **New AC-P6-8:** "`git diff web/package.json` shows zero net-new `dependencies` or `devDependencies` entries. Net-new entries require their own commit with rationale and trivy scan, not a 'polish' commit."
- **AC-P6-7** as written in §1 Call 4 amendment.
- **Soften AC-P6-2:** Drop "≥5 minutes." Require: "Tyler annotates the PR with a one-line note per logical sub-change: a11y / lint / refactor / config. PRs without per-change annotation fail."
- **Rollback plan:** "Revert commit. No state."

**Effort tier:** XS is fine, *only if conflict count from P5 is low (≤5 files)*. Otherwise upgrades.

---

### Phase P7 — AppleScript bridge ADR draft

**Pillars satisfied:**
- *Requirements Closure:* AC list is tight; status banner enforced (AC-P7-2).
- *Stack Coherence:* No code, no deps. ✅
- *Out of scope:* Clearly enumerated. ✅

**Pillars at risk — concrete gaps:**

1. **AC-P7-3 lists topics to cover but no falsifiable test.** "Document covers X, Y, Z" passes when the doc contains the words "X," "Y," "Z." This is not a fitness function; it's a checklist. For an ADR, this is acceptable, but acknowledge it.

2. **No reviewer named.** ADR drafts that are not reviewed are decoration. Who reads it? Tyler? An architecture specialist? Spec it.

3. **Pillar 6, 7, 8:** N/A for an ADR draft. ✅

**Adversarial questions:**

1. Who reads the draft and produces sign-off?
2. The "What blocks this from leaving Draft" checklist (AC-P7-4) — is it itself reviewed? Or self-published?

**Required additions:**

- **New AC-P7-6:** "ADR draft is reviewed by `solutions-architect` (or Tyler in absence). Reviewer comments captured in a `## Review Notes` section. Sign-off line at bottom: `Reviewed by <agent_id> on <date> — Draft status confirmed`."
- **Edit AC-P7-3:** Add "Each topic section is non-empty (>50 words) and contains at least one concrete claim (a specific macOS version, a specific Mail.app schema field, a specific TCC prompt key)."

**Effort tier:** XS is correct.

---

## §3 — Cross-cutting concerns the per-phase view misses

These are the holes that fall between phases.

### 3.1 Supply chain (P3 deps)

`msal`, `keyring`, `google-auth-oauthlib` are reputable libs with active maintainers. But:

- **Pin to exact versions, not range.** `uv.lock` will do this if pyproject.toml uses `==`. The dice call did not specify pinning policy.
- **Verify each library's transitive deps:** `google-auth-oauthlib` pulls `google-auth` which pulls `cryptography` which has had non-trivial CVE history. Run `osv-scanner --lockfile uv.lock` after adding.
- **Vendor reputation check:** `keyring` is PyPI's recommended package, maintained by Jason R. Coombs. `msal` is Microsoft-published. `google-auth-oauthlib` is Google-published. All three pass the "evaluating component" smell test.

**Gate-criterion:** **AC-P3-D should require an `osv-scanner` + `trivy fs` clean run on `uv.lock` after the three deps land.** Net-new high/critical CVEs block.

### 3.2 Secrets at rest + in flight

**At rest:**
- See §1 Call 2 — plaintext token storage is the live issue.
- Encryption-at-rest for the entire SQLite file (SQLCipher) is **not** in scope and I am **not** going to require it. Per Pillar 5, that's a new dep with significant integration surface; for a personal tool, OS-level disk encryption (FileVault) is the right boundary.
- Encryption for *credentials specifically* via keychain is correct.

**In flight:**
- All three providers (Graph, Google, IMAP-over-TLS) use TLS by default. Verify nothing downgrades — easy to assert: `grep -rn "verify=False\|ssl=False\|use_tls=False" mysa_mail/` should return zero. Add as a fitness function in `tests/architecture/test_security_contracts.py`.

**Gate-criterion:** **New cross-cutting AC:** "`tests/architecture/test_security_contracts.py::test_no_tls_disabled` asserts no code path disables TLS verification or downgrades to plaintext."

### 3.3 Audit log tamper-evidence

See P2 Pillar findings above. Briefly:

- Current state: SQLite table, no chaining, no signature. Anyone with FS write access to `mysa_mail.sqlite` can edit history.
- SLSA-style provenance requires at minimum a hash chain (`row_hash = sha256(prev_row.row_hash || serialize(payload))`).
- True tamper-evidence requires either (a) signing with a key Tyler holds outside the box, or (b) periodic transparency-log anchor (Rekor-style overkill for a personal tool).

**Gate-criterion:** **For this personal tool, hash-chain is the right level of rigor.** Make `AC-P2-10` (hash chain) a stretch goal for P2 and a hard requirement before any phase that calls audit "load-bearing for compliance." Right now, "load-bearing for Tyler's peace of mind" is good enough — but document the gap.

### 3.4 Data residency — provable absence of cloud calls

Tyler's exact question: "is the inverse provable? i.e. is there a test that proves a denied call NEVER reached cloud?"

Answer per current BUILD_GOALS.md: **No.** Per AC-P4-9 amendment (§1 Call 3): **Yes, with one pytest fixture.**

**The required test pattern (verbatim suggestion for P4):**

```python
# tests/integration/test_ai_data_residency.py
async def test_denied_cloud_call_opens_no_socket(monkeypatch):
    """Proves: with cloud denied, no outbound socket to cloud host is opened."""
    import socket
    real_socket = socket.socket
    cloud_hosts = {"api.openai.com", "api.anthropic.com"}
    opened: list[str] = []

    def trap_socket(*a, **kw):
        s = real_socket(*a, **kw)
        original_connect = s.connect
        def tracking_connect(addr):
            host = addr[0] if isinstance(addr, tuple) else addr
            opened.append(host)
            if host in cloud_hosts:
                raise AssertionError(f"Cloud call attempted to {host}")
            return original_connect(addr)
        s.connect = tracking_connect
        return s
    monkeypatch.setattr(socket, "socket", trap_socket)

    # Trigger an AI call with cloud denied
    provider = get_ai_provider(account_id=account_with_cloud_denied.id)
    await provider.complete(prompt="test")

    assert not any(h in cloud_hosts for h in opened)
```

This is the "inverse-provable" test. It is the single most important AC across the whole roadmap from a safety-invariant standpoint, and it does not exist in `BUILD_GOALS.md` today.

**Gate-criterion:** **AC-P4-9 (data residency network-deny test) is BLOCKING for P4. No P4 sign-off without this test green.**

### 3.5 Rollback plans

`BUILD_GOALS.md` does not include explicit rollback sections per phase. This is a Pillar 8 violation across all phases.

**Gate-criterion:** **Every phase must add a `## Rollback plan` section before sign-off.** I have drafted suggested text per phase in §2 above. Use them or improve them, but do not ship a phase without one.

### 3.6 The 57 open dependabot vulns (21 high / 31 moderate / 5 low)

These pre-exist the roadmap. They are not a P1–P7 deliverable.

**My position:** They are a precondition, not a phase scope item. The gate's job is to **not let new ones in** and to **inventory the existing ones** so they cannot hide.

**Gate-criterion:** **New PB-P1-E:** "Before P1 commits land, generate `SECURITY_BASELINE.md` containing the current dependabot snapshot: 21 high, 31 moderate, 5 low, listed by CVE ID and dependency name. Any P1–P7 commit that increases the high count by even one CVE blocks. P1 commits that *reduce* the count are encouraged but not required."

**Should the 21 high vulns block P1?** Adversarial answer: **No, not all of them.** They pre-existed. Blocking on inherited debt punishes the work, not the cause. But:

- **Triage them in a 60-minute pre-P1 sprint.** Each must get one of: (a) upgrade applied, (b) waiver with reason code from the controlled vocab (`acceptable_risk`, `not_reachable`, `no_upgrade_path`, etc.) and 90-day expiry, (c) tracked Monday ticket.
- **Any unhandled high CVE after the 60-minute window stays in the baseline.** The gate does not block, but the gate *prints the count in the verdict* so it cannot be forgotten.
- **Net-new high CVEs introduced by `uv.lock` or `package-lock.json` deltas during P1–P7 are blocking.** No exceptions.

### 3.7 Cross-phase contract gaps surfaced during review

| Gap | Phase that owns the gap | Fix |
|---|---|---|
| `POST /api/accounts/{id}/ai-consent` endpoint exists in neither P4 nor P5 | P4 must define; P5 consumes | Edit AC-P4-4 |
| `accounts.py` route's existing OAuth handlers are unspecified in P3 | P3 | New AC-P3-15 |
| Existing plaintext token rows in `mysa_mail.sqlite` | P3 | New AC-P3-13, AC-P3-14 |
| Gmail and Apple destructive-op outbox handlers do not exist | P1 (or new P1.5) | Either expand P1 or document the gap |
| `MYSA_MULTI_MAILBOX_UX_ADR.md` status is `Proposed`, not `Draft`/`Accepted` | P1 (currently) | Move to P5 prereq; align with file's real value |

---

## §4 — Gate-pass criteria summary (the literal checklist)

These conditions, **all of them**, must hold for me to sign off on each phase.

### Universal (applies to every phase P1–P7)

- [ ] **Rollback plan** present in the phase section, with concrete steps and a time budget (<15 min at 2am).
- [ ] **Audit-emission delta:** any new user-action endpoint emits a corresponding `AuditEventType`. Verified by the architecture fitness function whitelist.
- [ ] **No net-new high/critical CVEs** in `uv.lock` or `web/package-lock.json` vs. `SECURITY_BASELINE.md`. Verified by `trivy fs` + `osv-scanner`.
- [ ] **No new TLS-disabling code paths.** Verified by `tests/architecture/test_security_contracts.py::test_no_tls_disabled`.
- [ ] **All ACs in the phase carry a `[x]` checkbox in the PR body, individually checked, with evidence pointer** (commit SHA, test file:line, or screenshot).
- [ ] **No silently-skipped scanner.** If `gitleaks` / `trivy` / `semgrep` is not installed, the gate emits `PRECONDITIONS_NOT_MET`, not PASS.

### Phase-specific gates (the additions from §2)

**P1:** AC-P1-2 rewritten OR engine file list completed · AC-P1-11 CVE delta clean · AC-P1-12 integration-test gating documented · AC-P1-9 moved to P5 OR ADR status aligned · `services/calendar.py` 536-line diff has a human-read receipt · uv.lock CVE delta = 0 net-new high.

**P2:** AC-P2-1 enumerates `EMAIL_SEND` + draft lifecycle · AC-P2-5 drops the `accounts.py` hedge · AC-P2-9 architecture test uses an explicit `EXPECTED_EMISSIONS` whitelist dict · AC-P2-10 hash-chain (stretch, ticketed if deferred).

**P3:** AC-P3-13 + AC-P3-14 plaintext-token migration · AC-P3-15 `accounts.py` refactor to delegate · AC-P3-16 gitleaks gate · AC-P3-17 refresh backoff · AC-P3-18 runbook entry · existing keychain access tested on macOS.

**P4:** AC-P4-8 fitness function for `account_id` threading · **AC-P4-9 network-deny test (BLOCKING)** · AC-P4-4 carries `actor` field · AC-P4-10 CLI surfaces consent state.

**P5:** AC-P4-4 web endpoint defined (cross-phase fix) · AC-P5-9 stale-localStorage fallback · AC-P5-10 manual a11y checklist signed by Tyler · `MYSA_MULTI_MAILBOX_UX_ADR.md` status promoted to `Accepted` with explicit promotion criteria documented.

**P6:** AC-P6-8 zero net-new web deps · AC-P6-7 per-file overlap notes · AC-P6-2 softened to per-change annotations.

**P7:** AC-P7-6 reviewer named · AC-P7-3 each topic section >50 words with one concrete claim.

### Wiggum-loop exit criteria (per inner loop)

- [ ] `release-gate-arbiter` re-check verdict is **PASS** or **CONDITIONAL_PASS** with all conditions satisfied. **FAIL** ≥ 3× escalates to Tyler with the evidence trail.
- [ ] No advisory finding from `code-reviewer` or `python-reviewer` has been silently FAIL'd. LLM advisory output is advisory-only per my doctrine.

---

## §5 — What I am NOT going to gate on (scope discipline)

Adversarial does not mean perfectionist. Per the "Three Wins" doctrine, I get measurably harder to fool every month — but I do not get measurably more annoying every month. Things I am explicitly **not** requiring:

- **SLSA L3 build provenance for the Python wheel.** This is a single-user personal tool, not a multi-tenant SaaS. SLSA L3 demands signed builds in GitHub-hosted CI with `slsa-github-generator`. Not material to Tyler's safety invariants. Defer until/unless Mysa Mail becomes a distributed product.
- **Cosign verification of scanner binaries.** I require pinned scanner versions in CI configs (Renovate-managed); I do not require Sigstore-signed binary digests. The 4-claim cosign verify is for Work Primary' release gate, not this repo.
- **Mirror-repo / prod-mirror integrity attestations.** No prod-mirror exists for a personal tool. The "dev → prod" framing collapses to "develop → main → laptop install." Not applicable.
- **CODEOWNERS + 2-reviewer enforcement.** Tyler is solo. Two-human review is impossible. The compensating control is the per-phase fitness function and the wiggum loop itself.
- **SARIF sanitizer + per-brand SSE-KMS at rest.** HTT-specific. N/A.
- **Python plugin sandbox.** Mysa Mail does not load user plugins. N/A.
- **Waiver Gitsign + 13-reason controlled vocab.** Adopt the *vocabulary* for clarity (I've used it inline above), but full Gitsign infrastructure is overkill. A `waivers.md` file with reason codes + ULIDs + author + date is enough.
- **Prompt-injection hardening on PR-Agent.** No PR-Agent in this loop. The loop is wiggum, not PR-Agent. N/A.
- **WCAG 2.2 AA for *every* component.** I require it for `AccountSwitcher` and `ConsentToggle` (because those gate consent and account selection — safety-adjacent). For decorative components, axe-clean is sufficient. I am not blocking on `aria-` perfection on a date picker.
- **End-to-end encryption of the SQLite file.** OS-level disk encryption is Tyler's responsibility (FileVault). I require credential-specific encryption (keychain), not whole-file.
- **Multi-region failover, blue/green deploys, canary releases.** Personal tool. N/A.
- **Cost-tracking infrastructure (Infracost).** Personal AWS = personal budget. No cost-pillar gate.
- **Test-coverage percentage floors.** I gate on *specific fitness functions* (which assert behaviors), not on `pytest --cov ≥ X%`. Coverage percentage is gameable; fitness functions are not.
- **Conventional Commits / commit-message linting.** Style preference, not a safety invariant.
- **Branch protection rules on `develop`.** Tyler is the only committer. Self-rule.

If you find me drifting into any of the above during a phase review, push back. Quote this section. The gate exists to enforce safety invariants, not to perform compliance theater.

---

## §6 — Signature

```
gate_id: release-gate-arbiter-6c1503
review_date: 2026-05-28
target: BUILD_GOALS.md @ aa3bfec
target_dimensions: 7 phases, 60 base ACs, 5 🎲 calls
verdict: ACCEPTED_WITH_AMENDMENTS
blocking_amendments_required_before_P1:
  - rewrite AC-P1-2 to match working tree (workers.py / streams.py / gmail_ops.py / apple_ops.py / unsubscribe.py missing)
  - add AC-P1-11 (CVE delta gate), AC-P1-12 (integration network split), rollback plan
  - reconcile AC-P1-9 vs MYSA_MULTI_MAILBOX_UX_ADR.md "Proposed" status (move to P5 or rename file)
blocking_amendments_required_before_P3:
  - AC-P3-13, AC-P3-14 (plaintext-token migration + column drop)
  - AC-P3-15 (accounts.py refactor)
  - AC-P3-16 (gitleaks gate)
blocking_amendments_required_before_P4:
  - AC-P4-9 (network-deny test) — the single most important safety AC across the whole roadmap
non_blocking_recommendations:
  - all other amendments enumerated in §2 and §3
sign_off_authority_for_each_phase: deferred to per-phase gate run; this doc establishes criteria only
```

*End of GATE_CRITERIA.md*
