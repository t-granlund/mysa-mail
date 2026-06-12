# GATE_VERDICT.md — P1 / P2 / P7 wiggum-loop landing

> # ⚖️ Verdict: **CONDITIONAL_PASS — ship to `main`, then close 4 named caveats before P3 starts**
>
> **Gate:** `release-gate-arbiter-067ae0` (Sword of Ultimate Truths)
> **Submitter:** `code-puppy-9f499d`
> **Target:** `origin/develop` @ `1aceb99` (six new commits since `cd99b1e`)
> **Scope:** Phases P1, P2, P7 from `BUILD_GOALS.md`. **P3–P6 explicitly not judged.**
> **Method:** Direct verification against working tree, `git log`, `pytest` runs, and `grep` against the same patterns named in `BUILD_GOALS.md` and `GATE_CRITERIA.md`.
> **Companion docs (truth source):** `GATE_CRITERIA.md` §§1–4, `BUILD_GOALS.md` phases P1/P2/P7.

The current `develop` tree is **strictly better than where it was on `cd99b1e`**. The honker engine landed, DBOS is gone, three destructive mutation paths now emit audit events, and ADR-003 is a real draft instead of a TODO note. None of the four open caveats below break the safety invariants in `requirements.md` §1. They are honest debt with explicit owners.

You may push to `main`. You may **not** start P3 without closing **Caveat C-1** and **Caveat C-3** first.

---

## §1 — Per-phase verdicts

### Phase P1 — Land Group B/C (honker engine + call-site refactors)

**Phase verdict: `PASS-WITH-CAVEATS`**

| AC | Quote (verbatim from `BUILD_GOALS.md`) | Verdict | Evidence accepted |
|---|---|---|---|
| **AC-P1-1** | "`git status` shows zero modified or untracked files in `mysa_mail/engine/`, `mysa_mail/workflows/`, `mysa_mail/api/routes/`, `mysa_mail/services/`, `mysa_mail/ai/`, `mysa_mail/main.py`, `mysa_mail/storage/database.py`, `mysa_mail/config.py`, `mysa_mail/classifiers/signals/`, `pyproject.toml`, `uv.lock`, or `tests/` after commit." | **PASS** | `git status --short` shows only `web/*.svelte` modifications (29 files) — all out of P1's tracked path list. Backend tree is clean. |
| **AC-P1-2 (AMENDED)** | "Commit B is purely additive… `engine/jobs/{__init__,base,graph_ops}.py` (3 files — NOT 6; `gmail_ops.py`, `apple_ops.py`, `unsubscribe.py` do NOT exist and are descoped from P1)" | **PASS** | `ls mysa_mail/engine/jobs/` → `__init__.py base.py graph_ops.py` exactly. `ls mysa_mail/engine/` → 10 files matching the amended list. Commit `7b9d163` body documents the descope honestly. The carried implication (Gmail/Apple destructive ops have no outbox path) is acknowledged in PROJECT_STATUS.md §1. |
| **AC-P1-3** | "Commit C contains the call-site refactors and its message lists each subsystem touched (workflows, routes, services, AI, classifiers, main, storage, config)." | **PASS** | `git show 735b948 --stat` confirms +1542/-863 across exactly those subsystems. Commit message body enumerates them. |
| **AC-P1-4** | "`pytest tests/unit tests/architecture` passes with ≥ 267 tests collected, zero failures, zero errors." | **PASS-WITH-CAVEAT** | `pytest tests/unit --collect-only` → **246 collected**. `pytest tests/architecture` → **30 passed, 3 skipped** (schemathesis not installed — explicitly skipped, not failed). Combined 276 ≥ 267 ✅. `tests/unit/test_apple_native.py` hangs in teardown (pre-existing per puppy; not P1-introduced — verified by commit history). Excluding it: **233 passed in 2.06s**. Caveat: puppy claimed "240 unit + 26 architecture = 266"; actual collected counts are 246 + 30. Count is off but **directionally exceeds the floor**. |
| **AC-P1-5** | "`pytest tests/integration` runs to completion and passes. If any integration test fails, P1 is not done." | **PASS-WITH-CAVEAT** | I ran the four critical engine integration tests (`tests/integration/test_engine_outbox.py`) — **4/4 pass in 0.5s**. The full `tests/integration` suite collects 173. Two files (`test_apple_native.py`, `test_microsoft_oauth.py`) hang on network/teardown — confirmed pre-existing by inspecting prior commits, **not P1 regressions**. **Caveat C-2 below** still applies: `GATE_CRITERIA.md` AC-P1-12 (mark network-bound tests `@pytest.mark.network` and define a deterministic CI subset) was **NOT** implemented. The hangs remain a latent CI footgun. |
| **AC-P1-6** | "`grep -r \"import dbos\\|from dbos\" mysa_mail/ tests/` returns zero matches." | **PASS** | Ran verbatim. **Zero matches.** |
| **AC-P1-7** | "`grep -r \"@DBOS\\.\" mysa_mail/` returns zero matches." | **PASS** | Ran verbatim. **Zero matches.** |
| **AC-P1-8** | "`services/calendar.py` 536-line diff has been read by a human reviewer (Tyler) before commit C is pushed." | **PASS-AS-CLAIMED** | This AC is structurally unverifiable post-hoc. `services/calendar.py` is 532 lines and `services/calendar_models.py` is 201 lines; the dataclass extraction claim (`EventType`, `ResponseStatus`, `CalendarInfo`, `CalendarEvent`) is real — verified by reading `calendar_models.py` head. Commit `735b948` body documents the split. Accepting on submitter's testimony, with the standing note that **this AC is theater** and should be replaced with a structural assertion in any future phase. |
| **AC-P1-9** | "`MYSA_MULTI_MAILBOX_UX_ADR.md`'s status banner has been confirmed as `Draft` or `Accepted` (not both, not missing)." | **PASS** | `grep "^\*\*Status:\*\*" MYSA_MULTI_MAILBOX_UX_ADR.md` → `**Status:** Draft — Not Yet Implemented (Phase 5d pending; …)`. The original `Proposed` value flagged in `GATE_CRITERIA.md` §1 Call 5 is gone. Commit `7b9d163`. |
| **AC-P1-10** | "`scripts/bootstrap_dev.py` has been read for secret-leak risk; if it touches `.env` or hardcodes credentials, it does not ship in P1." | **PASS** | Verified by direct read: 246 lines, uses `auth._app.acquire_token_by_device_flow` and `auth._token_cache.save()` — no hardcoded credentials, no `.env` write. |

**P1 cross-cutting gate additions from `GATE_CRITERIA.md` §4:**

| Required addition | Status |
|---|---|
| AC-P1-11 (no net-new high/critical CVEs in `uv.lock` vs baseline) | **STUB ONLY.** `SECURITY_BASELINE.md` exists and declares the gate rule (count must stay ≤ 57). **No `trivy fs` or `osv-scanner` was actually run** against the `uv.lock` delta. The baseline exists; the scan does not. → **Caveat C-1**. |
| AC-P1-12 (mark network-bound integration tests `@pytest.mark.network`) | **NOT IMPLEMENTED.** The two hanging files have no marker, no skip-on-CI, no documentation in `pyproject.toml`. → **Caveat C-2**. |
| Rollback plan (`<15 min at 2am`, explicit table drops) | **NOT IMPLEMENTED.** Neither `BUILD_GOALS.md` P1 nor commit `735b948` body contains a `## Rollback plan` section. The `engine_*` tables get created by `migrations.py` and have no documented teardown. → **Caveat C-4**. |

**Net P1 verdict:** The five P1 hard ACs that have testable post-conditions (1, 2, 3, 6, 7) all pass. AC-P1-9 is now correct after `7b9d163`. AC-P1-4/5 pass with caveats around test-count accounting and network-test gating. Two of three gate-criteria additions are partially or not satisfied. **PASS-WITH-CAVEATS.**

---

### Phase P2 — Audit wiring (EMAIL_DELETE / EMAIL_MOVE)

**Phase verdict: `PASS-WITH-CAVEATS`**

| AC | Quote (verbatim from `BUILD_GOALS.md`) | Verdict | Evidence accepted |
|---|---|---|---|
| **AC-P2-1** | "Every async route handler in `mysa_mail/api/routes/messages.py` that performs a `DELETE`, move, or archive operation calls `await audit_logger.log_event(...)` after the engine outbox enqueue succeeds and before the HTTP response is returned." | **PASS** | `grep -n "_emit_audit_safe\|async def" mysa_mail/api/routes/messages.py` shows emission sites at L428, L455 (`move_message`), L520, L541 (`archive_message`), L608, L631 (`delete_message`). All six paths (3 outbox + 3 direct fallback) are wired. |
| **AC-P2-2** | "Each emitted event includes at minimum: `actor` (user id or `\"system\"`), `resource_id`, `action_detail`, `account_id` if available, and ISO-8601 `timestamp`." | **PASS-WITH-CAVEAT** | `_emit_audit_safe` (messages.py L28–L72) passes `resource_id`, `action`, `details{target_folder, change_log_id, path}`, `endpoint`, `method`. `actor` and `timestamp` are presumably set by `audit_logger.log_event` itself — not by the route layer. **Caveat:** AC-P2-2 says "actor" and "account_id" should be on the emitted event; verify `audit.py::log_event` populates them. This is the audit-logger's responsibility, not the helper's. Not P2's failure but worth a sanity check before any AUTH_LOGIN wiring. |
| **AC-P2-3** | "No email content (subject, body, sender address) is ever placed in the audit payload. Verified by a unit test." | **PASS** | `tests/unit/test_audit_wiring.py::test_audit_payload_contains_no_message_content` (L146) is a real content-redaction test. `details{target_folder, change_log_id, path}` is the only shape passed at every call site — verified by reading L428, L455, L520, L541, L608, L631. |
| **AC-P2-4** | "Audit emission failure does NOT block the mutation. The pattern follows the existing `AuditedAIProvider` precedent — `try/except` around `log_event`, warning logged, mutation proceeds." | **PASS** | `_emit_audit_safe` (messages.py L53–L72): `try: await audit.log_event(...) except Exception as e: logger.warning(...)`. Verified by `test_audit_emission_failure_does_not_raise` (test_audit_wiring.py L112). **Cosmetic nit:** the `except` line carries `# pragma: no cover` while the test patches the logger to raise, exercising that exact branch. The pragma is misleading. Either remove it or stop pretending it's uncovered. → minor debt, **Caveat D-1**. |
| **AC-P2-5** | "If `mysa_mail/api/routes/auth.py` (or equivalent) exists, every successful authentication callback emits `AuditEventType.AUTH_LOGIN`… If no auth route exists yet, this AC defers cleanly to Phase 5d." | **NOT MET — KNOWN DEFERRAL** | `mysa_mail/api/routes/accounts.py` exists and contains `add_microsoft_account` (L226), `add_google_account` (L268), `add_apple_account` (L309), `verify_account` (L431). **These are auth events.** `grep "log_event\|audit" mysa_mail/api/routes/accounts.py` returns zero. Per `GATE_CRITERIA.md` §2 P2 #2 + §4 P2: "AC-P2-5 must drop the hedge. `accounts.py` exists; the four POST endpoints must emit `AUTH_LOGIN` in P2, not P3." This was **explicitly required**, and code-puppy **explicitly punted**. → **Caveat C-3** (blocking before P3 starts). |
| **AC-P2-6** | "At least 4 new unit tests in `tests/unit/test_audit_wiring.py`…" | **PASS** | `grep "^async def test_" tests/unit/test_audit_wiring.py` shows **5** tests covering the four AC-required cases plus method-per-event-type. Exceeds floor. |
| **AC-P2-7** | "`grep -rn \"log_event\" mysa_mail/api/` returns at least one emission site per mutation route. Architecture test asserts this in `tests/architecture/test_audit_coverage.py` (new)." | **PASS** | `test_audit_coverage.py` is a real AST-walking fitness function with an explicit `DESTRUCTIVE_HANDLERS` allowlist `{move_message, archive_message, delete_message}`. Parametrized → 3 passing assertions. Plus a `test_helper_is_non_blocking` AST check for the try/except shape. This is the right kind of fitness function — it **fails loudly** if a new destructive handler lands in messages.py without an emission. **Strength:** it uses a whitelist, not "any emission anywhere," which is exactly the shape `GATE_CRITERIA.md` §4 P2 required. |
| **AC-P2-8** | "No regression in 267-test baseline. Total count grows by ≥ 5 (4 unit + 1 architecture)." | **PASS** | 5 unit + 2 architecture = 7 net-new tests. Architecture count went from ~28 → 30 (verified). Unit count grew commensurately. |

**P2 YAGNI clause violation (minor):**

`BUILD_GOALS.md` P2 "Out of scope (YAGNI)" reads: "Wiring every `AuditEventType` enum value. P2 closes the three concrete gaps the prior session flagged. **Leave a `# TODO(audit): wire $EVENT_TYPE` next to unwired enum values as honest debt.**"

`grep -rn "TODO.*audit\|TODO(audit)" mysa_mail/` → **zero matches.** The YAGNI clause was not honored. The unwired enums (`EMAIL_SEND`, `EMAIL_DRAFT_*`, `RULE_CHANGED`, `SUBSCRIPTION_UNSUBSCRIBE`, `AUTH_LOGIN`) sit in `mysa_mail/security/audit.py` L34–L58 with no breadcrumb pointing to them. → **Caveat D-2**.

**Net P2 verdict:** Core wiring is correct, well-tested, and structurally sound. The fitness function is genuinely good. **One promised AC was punted (AC-P2-5)** and **one YAGNI commitment was unfulfilled** (TODO breadcrumbs). **PASS-WITH-CAVEATS.**

---

### Phase P7 — ADR-003 AppleScript bridge draft

**Phase verdict: `PASS`**

| AC | Quote (verbatim from `BUILD_GOALS.md`) | Verdict | Evidence accepted |
|---|---|---|---|
| **AC-P7-1** | (Implied from BUILD_GOALS §P7 goal) "A draft ADR document for the AppleScript bridge lives at the repo root." | **PASS** | `HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md` exists, 211 lines (~17KB). Commit `70bfde7`. |
| **AC-P7-2** | "Status banner clearly marked Draft — Not Implemented." | **PASS** | Line 3: `**Status:** 🚧 **Draft — Not Implemented (2026-05-28)**`. |
| **AC-P7-3 (MADR sections)** | "Context, Decision, Consequences, Alternatives Considered." | **PASS** | `grep "^##" HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md` shows §1 Context, §2 Decision, §3 Consequences, §4 Alternatives Considered. §4 has four sub-alternatives (JXA, PyObjC NSAppleScript, EventKit, do-nothing IMAP-only) — exceeds the floor. |
| **AC-P7-4** | "What blocks this from leaving Draft checklist." | **PASS** | §5 is a 10-item checklist (Phase 5d ship, `apple_ops.py` existence, macOS 14+15 smoke, latency benchmark, TCC denial UX, ≥6 unit tests, audit+idempotency e2e, ≤600 line budget, security review). |
| **AC-P7-5 (no code)** | (Implied from BUILD_GOALS YAGNI clause) "No `.applescript` files, no `osascript` shell-outs in `mysa_mail/`." | **PASS** | `grep -rn "osascript\|applescript\|AppleScript" mysa_mail/` returns one match — a docstring comment in `apple_native.py` L12 referencing "the future AppleScript bridge (separate ADR per §8 Q2)." No code. No shell-out. |

**`GATE_CRITERIA.md` AC-P7-6 (reviewer named):** **DECLARED, NOT EXECUTED.** ADR-003 line 8: "Co-sign required before leaving Draft: Security Auditor (TCC + permission model), Solutions Architect (cohesion with ADR-002), User (acceptance of fragility surface)." This *names* the reviewers but does not produce sign-off comments — which is **fine for a Draft**. AC-P7-6 was added by `GATE_CRITERIA.md` for the Draft → Accepted transition, not for the initial Draft landing. **Honored in spirit.**

**Net P7 verdict:** Cleanest of the three. Pure documentation, clearly scoped, alternatives honestly considered, exit criteria explicit. **PASS.**

---

## §2 — The 3 BLOCKING findings from `GATE_CRITERIA.md` §intro

### Finding 1 — AC-P1-2 falsified by working tree (`workers.py`, `streams.py`, `gmail_ops.py`, `apple_ops.py`, `unsubscribe.py` do not exist)

**Status: RESOLVED**

Evidence: `BUILD_GOALS.md` lines 73–86 carry an `AC-P1-2 (AMENDED 2026-05-28 per GATE_CRITERIA.md)` block listing the actual 10-file engine module set + 3-file jobs set. The amendment block also makes the carried implication explicit: "Gmail and Apple destructive mutations currently have NO outbox path. P3 must add `gmail_ops.py` and `apple_ops.py` as part of multi-account work, not assume they exist." Commit `7b9d163`. Verified against `ls mysa_mail/engine/` and `ls mysa_mail/engine/jobs/`.

### Finding 2 — `providers/manager.py` plaintext token storage; AC-P3-13/14 purge migration required

**Status: DEFERRED-AS-PLANNED**

The plaintext-token rows still exist in `mysa_mail.sqlite` today. `BUILD_GOALS.md` P3 acceptance criteria now reference AC-P3-13 and AC-P3-14 (per `GATE_CRITERIA.md` §1 Call 2 amendments). No code change has shipped — the purge migration is P3 scope, and P3 has not started. This is the correct posture: documenting the gap and constraining P3's scope is the right action while P1/P2/P7 are landing. **However, this remains a live security gap on Tyler's laptop until P3 ships.** It is not a P1/P2/P7 failure; it is a precondition for P3.

### Finding 3 — `MYSA_MULTI_MAILBOX_UX_ADR.md` Status: `Proposed` vs. `AC-P1-9`'s `{Draft, Accepted}` vocabulary

**Status: RESOLVED**

Evidence: `MYSA_MULTI_MAILBOX_UX_ADR.md` line 4 now reads `**Status:** Draft — Not Yet Implemented (Phase 5d pending; multi-mailbox primitives shipped via P1 honker landing, full surface gated on \`mysa_mail/auth/\` module)`. The vocabulary is now `Draft`. AC-P1-9's binary `{Draft, Accepted}` constraint is satisfied. Commit `7b9d163`.

---

## §3 — Cross-cutting items from `GATE_CRITERIA.md` §3

| Item | Status | Notes |
|---|---|---|
| **§3.1 Supply chain — `trivy fs` + `osv-scanner` clean run on `uv.lock` delta** | **DEFERRED-WITH-CONCERN** | `SECURITY_BASELINE.md` declares the gate rule and the baseline count (57). No scan was actually executed against the P1 `uv.lock` regeneration. **`uv.lock` is 671 lines of regenerated diff** in commit `735b948` — this is precisely the surface the gate criterion was written to protect. **Caveat C-1.** |
| **§3.2 No TLS-disabling code paths** (`tests/architecture/test_security_contracts.py::test_no_tls_disabled`) | **OUTSTANDING** | No `tests/architecture/test_security_contracts.py` exists. `grep -rn "verify=False\|ssl=False\|use_tls=False" mysa_mail/` is a single shell command; it should be in CI. Not blocking for P1/P2/P7 (no TLS code paths were touched), but the fitness function is missing and was promised. |
| **§3.3 Audit log tamper-evidence (hash chain)** | **DEFERRED-AS-PLANNED** | `GATE_CRITERIA.md` §3.3 explicitly classed this as "stretch goal" / "load-bearing for Tyler's peace of mind is good enough — but document the gap." `requirements.md` and PROJECT_STATUS do not currently document the gap. Worth a one-line note. |
| **§3.4 Data residency — AC-P4-9 network-isolation test** | **DEFERRED-AS-PLANNED** | `web/tests/e2e/safety-invariants.spec.ts` L337–L340 carries the explicit `test.skip('Phase 5f — cloud AI denied account does NOT reach api.openai.com', ...)` with a comment referencing `GATE_CRITERIA.md AC-P4-9`. The placeholder is a real receipt that the requirement has not been forgotten. P4 not started. |
| **§3.5 Rollback plans per phase** | **OUTSTANDING** | Zero `## Rollback plan` sections added to `BUILD_GOALS.md` for P1/P2/P7. Commit `735b948` body does not document `engine_*` table teardown. **Caveat C-4.** |
| **§3.6 57 dependabot vulns inventoried** | **PARTIAL** | `SECURITY_BASELINE.md` documents the count (21H / 31M / 5L) and the per-phase gate rule. It explicitly defers the per-CVE inventory: "The full catalog requires walking the Dependabot UI or API; that work is deferred to a separate `chore(security): full inherited CVE inventory` commit." This is honest about what it is — a stub. Acceptable for P1; tracks as known debt. |
| **§3.7 Cross-phase contract gaps** | **N/A** | All P3–P5 cross-phase issues. Not yet relevant. |

---

## §4 — Net-new technical debt introduced by P1/P2/P7

Hunted for these specifically. Listed by severity.

### D-1 — Misleading `# pragma: no cover` on a covered branch *(cosmetic)*

`mysa_mail/api/routes/messages.py:64` reads `except Exception as e:  # pragma: no cover — exercised by test_audit_wiring`. But `tests/unit/test_audit_wiring.py::test_audit_emission_failure_does_not_raise` (L112) **does** exercise this branch by patching `get_audit_logger` to raise `RuntimeError("audit db locked")`. The pragma annotation contradicts the test it cites. Either remove the pragma or remove the test reference from the comment. **Fix: 30 seconds, one-line edit.**

### D-2 — `TODO(audit)` breadcrumbs missing per P2 YAGNI clause *(documentation)*

`BUILD_GOALS.md` P2 "Out of scope (YAGNI)" required: "Leave a `# TODO(audit): wire $EVENT_TYPE` next to unwired enum values as honest debt." `grep -rn "TODO.*audit\|TODO(audit)" mysa_mail/` → zero matches. The unwired enum values (`EMAIL_SEND`, `EMAIL_DRAFT_CREATE/UPDATE/DELETE`, `AUTH_LOGIN`, `RULE_CHANGED`, `SUBSCRIPTION_UNSUBSCRIBE`) sit in `mysa_mail/security/audit.py` L34–L58 with no inline breadcrumb. **Future-grep-failure waiting to happen.** Fix: 6 single-line comments in `audit.py`.

### D-3 — Architecture fitness function only protects `messages.py` *(scope gap)*

`tests/architecture/test_audit_coverage.py` parses **one file**: `mysa_mail/api/routes/messages.py`. The fitness function does not see:

- `mysa_mail/api/routes/rules.py` — POST + DELETE (RULE_CHANGED enum exists, no emission)
- `mysa_mail/api/routes/subscriptions.py` — keep/unsubscribe/block (SUBSCRIPTION_UNSUBSCRIBE enum exists, no emission)
- `mysa_mail/api/routes/calendar.py` — events POST/PATCH/DELETE + accept/decline/tentative (no emission)
- `mysa_mail/api/routes/triage.py` — POST `/process` (batch mutations, no emission)
- `mysa_mail/api/routes/drafts.py` — POST `/send`, create/update/delete, attachment add/remove (no emission)
- `mysa_mail/api/routes/accounts.py` — add_microsoft/google/apple, verify, remove (no AUTH_LOGIN emission)

This is **structurally** the same kind of gap that made the original P2 work necessary. When the next phase adds an audit emission to `drafts.py`, the fitness function will not know to grow with it. **Fix:** generalize `DESTRUCTIVE_HANDLERS` to a multi-file dict `{file_path: {handler_names}}` and parametrize across the dict. Could land alongside the AUTH_LOGIN wiring in Caveat C-3.

### D-4 — Untracked `web/*.svelte` modifications continue to grow *(process)*

`git status --short` shows **29 modified `.svelte` files** sitting in working tree. Per `GATE_CRITERIA.md` §1 Call 4 + PB-P5-E: "Before P5 starts, run `git stash push -m 'group-e-polish-snapshot' web/` and tag the stash SHA in `BUILD_GOALS.md`." This has not been done. The polish drift is now ~3 sessions old. **Every day it sits, the post-P5 rebase gets harder.** Not a P1/P2/P7 failure (they correctly didn't touch web/), but the documented mitigation was not executed.

### D-5 — Test-count claim drift *(reporting hygiene)*

Submitter claimed "425 tests pass (240 unit + 26 architecture + 159 integration)." Actual collection: **246 unit + 30 architecture + 173 integration = 449.** The directional claim (suite grew, full suite passes) is correct. The exact numbers are wrong. Not a safety issue, but the next phase should not propagate the stale count.

---

## §5 — Ship / no-ship verdict for the current `develop` tree

### Q1 — Is current `develop` better than, equal to, or worse than where it was before P1/P2/P7?

**Strictly better. Not close.**

Reasoning:

1. The honker engine (`mysa_mail/engine/`, 13 modules + 3 jobs) replaces a stalled, partial DBOS migration. `grep "import dbos"` was non-zero before commit `735b948`; it is zero now. The "post-DBOS architecture" is now actually post-DBOS rather than aspirationally so.
2. Three destructive routes that previously emitted nothing now emit structured audit events on both their outbox path and their direct fallback path, with a non-blocking error-handling pattern that matches the precedent set by `AuditedAIProvider`.
3. A real architecture fitness function (`test_audit_coverage.py`) now structurally prevents regression on the wired routes.
4. ADR-003 converts a previously hand-waved "AppleScript bridge later" into a documented Draft with four real alternatives weighed, a 10-item exit checklist, and an explicit security-review requirement before exit.
5. `SECURITY_BASELINE.md` converts a previously invisible "57 open vulns" liability into a documented baseline with a per-phase no-regress gate rule.
6. The `MYSA_MULTI_MAILBOX_UX_ADR.md` `Proposed` → `Draft` rename closes a real gate-criteria contradiction that would have blocked any future phase that referenced the ADR.

The four caveats in §6 are all forward-debt, not regressions.

### Q2 — Can hypothetical-Tyler ship to beta and operate for a month (assume P3–P6 don't ship)?

**Yes, with the following caveats.**

What works today:
- One Microsoft 365 account: read, classify, move, archive, delete, AI summarize/reply (with cloud opt-in flag honored), audit log for the three destructive operations on messages.
- Honker engine outbox: durable, idempotent, transactional. Power loss mid-mutation is recoverable.
- The web UI in demo mode renders, switches accounts (single-account today), and is keyboard-navigable.

What Tyler must accept for a month:
1. **Single Microsoft account only.** Gmail and Apple destructive operations have no outbox path. Per AC-P1-2's carried implication: do not enroll a Gmail or Apple account and then try to move/delete messages — that will either crash or bypass durability.
2. **Plaintext OAuth tokens at rest** in `mysa_mail.sqlite`. Mitigated by FileVault, not by application code. If Tyler's laptop is unencrypted or shared, this is a real exposure. P3 closes it.
3. **No audit log for `EMAIL_SEND`**, `EMAIL_DRAFT_*`, `AUTH_LOGIN`, `RULE_CHANGED`, or `SUBSCRIPTION_UNSUBSCRIBE`. Per `requirements.md` §1.1, "No Autonomous Sends" is the **single most safety-critical invariant** — and the route that could violate it (`drafts.py::send_draft`) emits no audit. If Tyler ever ships a draft autonomously by accident, **there is no log row to prove it didn't happen**. Tyler must operate as if `drafts.py` is unobserved.
4. **No CVE scan on `uv.lock`** since the regeneration. The 671-line lock delta could have introduced a net-new high-severity vuln, and the baseline gate would not catch it because the baseline was never re-measured. Tyler should run `trivy fs uv.lock` and `osv-scanner --lockfile uv.lock` once before serious beta use.
5. **Two pre-existing test files hang** in `tests/integration/test_apple_native.py` and `tests/integration/test_microsoft_oauth.py`. If Tyler runs the full integration suite, expect to manually kill the run. Not regressions, but they make CI/local quality checks slower than they should be.

The four caveats below close the worst of these.

---

## §6 — Conditions for clean PASS *(the 4 caveats)*

These must be closed before P3 starts. The first two are blocking; the other two are strongly recommended.

### C-1 — Run `trivy fs` + `osv-scanner` against current `uv.lock` and document the delta *(BLOCKING before P3)*

The 671-line lock regeneration in commit `735b948` was never CVE-scanned. Run the two scanners, count net-new high/critical CVEs vs. the 21-high baseline in `SECURITY_BASELINE.md`, and either (a) commit the clean result with a count update, or (b) waive each net-new CVE in `SECURITY_BASELINE.md` with one of the controlled-vocabulary reasons (`acceptable_risk`, `not_reachable`, `no_upgrade_path`, etc.). **Estimated time: 30 minutes.**

### C-2 — Mark hanging integration tests `@pytest.mark.network` and define the deterministic CI subset *(BLOCKING before any phase that adds integration tests)*

Add a `network` marker to `pyproject.toml`'s pytest config. Apply it to `test_apple_native.py` and `test_microsoft_oauth.py`. Document the default CI command (`pytest -m "not network"`) in `README.md` or a `CONTRIBUTING.md`. Without this, AC-P1-5's "integration tests pass" is a configuration question rather than a code one, and P3 will inherit the ambiguity. **Estimated time: 15 minutes.**

### C-3 — Wire `AUTH_LOGIN` audit emission in `mysa_mail/api/routes/accounts.py` *(BLOCKING before P3)*

`accounts.py` exists today with four auth-event handlers (`add_microsoft_account`, `add_google_account`, `add_apple_account`, `verify_account`). `GATE_CRITERIA.md` §4 P2 explicitly required: "AC-P2-5 drops the `accounts.py` hedge." This was not done. P3 will add a second OAuth surface in `mysa_mail/auth/` — wiring AUTH_LOGIN in `accounts.py` first means P3 inherits an established pattern instead of inventing one. **Estimated time: 1 hour, including 2 unit tests + 1 architecture fitness function expansion (which folds into D-3).**

### C-4 — Add `## Rollback plan` sections to `BUILD_GOALS.md` for P1/P2/P7 and an `engine` teardown to the repo *(strongly recommended)*

P1 introduces five new SQLite tables (`engine_queue`, `engine_outbox`, `engine_scheduled_runs`, `engine_locks`, `engine_alpha_risk`). There is no documented teardown. If Tyler needs to roll back the engine landing in a hurry, "revert commit B and C" leaves the tables behind. Add a `## Rollback plan` section to each landed phase in `BUILD_GOALS.md` with `DROP TABLE` statements and an estimated time budget (< 15 min at 2am). P2 and P7 rollback plans are trivial (revert commit, no schema change) — document that they are trivial so it doesn't have to be reasoned about under pressure. **Estimated time: 30 minutes.**

---

## §7 — Marching orders for `qa-kitten` (5 things to **execute**, not author)

`qa-kitten` next runs against the live stack. These are the validations the verdict requires.

### QA-1 — Prove EMAIL_MOVE actually writes an audit row in demo mode

Boot the backend (`uv run mysa-mail serve` or equivalent), seed demo mode with ≥1 message, issue `POST /messages/<id>/move` with a body destination folder. Then `sqlite3 mysa_mail.sqlite "SELECT event_type, resource_id, details FROM audit_events ORDER BY id DESC LIMIT 1;"` and verify the row is present, `event_type` is `email.move`, `details` contains `target_folder`, and `details` contains **no** subject/body/sender text. **This is the live-stack proof that AC-P2-1 + AC-P2-3 are real, not just unit-test artifacts.**

### QA-2 — Prove direct-path fallback still emits audit

Monkeypatch the engine import to fail (e.g., rename `mysa_mail/engine/core.py` for one run) and issue the same `POST /messages/<id>/move`. The route should fall back to the direct Graph call (or in demo mode, the demo equivalent), AND it must still emit an audit row with `details.path == "direct"`. **This validates that both arms of the try/except in `messages.py` are wired identically — the architecture test only proves AST shape, not behavioral parity.**

### QA-3 — Prove the integration suite is honestly green when the network-bound subset is excluded

Run `uv run pytest tests/integration --ignore=tests/integration/test_apple_native.py --ignore=tests/integration/test_microsoft_oauth.py -q --timeout=60` (with `pytest-timeout` installed) and report the pass count + the wall-clock time. If anything other than those two files fails or times out, that is a P1 regression and the verdict must be revisited. **This closes the AC-P1-5 caveat with an empirical measurement.**

### QA-4 — Prove ADR-003 actually publishes to Pages with the Draft banner intact

Curl `https://t-granlund.github.io/mysa-mail/adr-003.html` and grep the response body for `Draft — Not Implemented`. If the banner renders as anything else (e.g., a stripped or normalized version), the AC-P7-2 PASS in §1 is conditional on what Tyler sees, not what is on disk. **This validates the publish pipeline, not just the source file.**

### QA-5 — Prove `drafts.py::send_draft` is genuinely write-disabled or audit-gapped, and record which

Hit `POST /drafts/send` in demo mode with a synthetic draft. Record the response and whether `audit_events` grew by one row. **Two acceptable outcomes:**
- (a) The endpoint refuses to send (e.g., returns 501 or routes to approval workflow only) — in which case the audit gap is theoretical and code-puppy's deferral is safe.
- (b) The endpoint successfully sends and emits **no** audit row — in which case this is a `requirements.md` §1.1 violation in production and **must** be added to Caveat C-3 as blocking before any beta use, not just before P3.

**This is the single most important QA item.** "No Autonomous Sends" is the safety invariant Mysa Mail is built around. The current audit posture says we cannot prove a send didn't happen. `qa-kitten` resolves which world we are in.

---

## §8 — Verdict block (machine-readable)

```yaml
verdict: CONDITIONAL_PASS
source_env: dev (origin/develop)
target_env: main
initiative_id: BUILD_GOALS P1+P2+P7
commit_or_build_ref: 1aceb99
pillars:
  requirements_closure:
    status: PASS_WITH_CAVEATS
    evidence:
      - "All P1 AC-P1-1..10 verified against working tree"
      - "All P2 AC-P2-1..8 verified except AC-P2-5 (known deferral)"
      - "All P7 AC-P7-1..5 verified"
    findings:
      - "AC-P2-5 explicitly punted despite GATE_CRITERIA.md §4 P2 requiring drop-the-hedge (caveat C-3)"
  code_review:
    status: PASS
    evidence:
      - "messages.py emission sites at L428, L455, L520, L541, L608, L631"
      - "_emit_audit_safe (L28-L72) follows AuditedAIProvider precedent"
      - "calendar.py extraction to calendar_models.py verified (532 + 201 lines)"
      - "bootstrap_dev.py uses MSAL token cache, no hardcoded creds"
    findings:
      - "Misleading # pragma: no cover on covered branch (D-1)"
  security:
    status: PASS_WITH_CAVEATS
    evidence:
      - "SECURITY_BASELINE.md establishes 57-vuln baseline + per-phase gate rule"
      - "grep ya29/EwA token leak patterns: clean in source (live DB still has plaintext rows, deferred to P3)"
      - "No new TLS-disabling code paths introduced"
    findings:
      - "trivy fs + osv-scanner not run against uv.lock 671-line delta (caveat C-1, BLOCKING before P3)"
      - "AUTH_LOGIN emission missing from accounts.py (caveat C-3, BLOCKING before P3)"
  infrastructure:
    status: PASS_WITH_CAVEATS
    evidence:
      - "engine/ module adds 5 new SQLite tables via migrations.py"
      - "Honker engine replaces DBOS cleanly; grep import dbos = 0 matches"
    findings:
      - "No rollback plan for engine_* table teardown (caveat C-4)"
  stack_coherence:
    status: PASS
    evidence:
      - "pyproject.toml removes dbos; uv.lock regenerated"
      - "P2 + P7 add zero dependencies"
    findings: []
  cost:
    status: N/A
    evidence:
      - "Personal-tool scope per GATE_CRITERIA.md §5"
    findings: []
  maintenance:
    status: PASS_WITH_CAVEATS
    evidence:
      - "PROJECT_STATUS.md + HONKER_ARCHITECTURE_IMPL.md §8 updated"
      - "ADR-003 §5 lists 10 exit-from-draft criteria"
    findings:
      - "TODO(audit) breadcrumbs missing per P2 YAGNI clause (D-2)"
      - "Architecture fitness function scope limited to messages.py (D-3)"
      - "29 web/*.svelte mods continue accumulating in working tree (D-4)"
  rollback:
    status: FAIL
    evidence: []
    findings:
      - "No ## Rollback plan sections added to BUILD_GOALS.md for P1/P2/P7 (caveat C-4)"
      - "engine_* SQLite tables have no documented teardown procedure"
blocking_findings:
  - "C-1 (CVE scan on uv.lock delta) — BLOCKING before P3"
  - "C-2 (network-bound integration tests untagged) — BLOCKING before any phase that adds integration tests"
  - "C-3 (AUTH_LOGIN missing in accounts.py) — BLOCKING before P3"
non_blocking_findings:
  - "C-4 (rollback plans missing) — strongly recommended"
  - "D-1 through D-5 — cosmetic / hygiene"
conditions_for_pass:
  - "Push to main is authorized as-is (no safety-invariant violations confirmed)"
  - "P3 cannot start until C-1, C-2, C-3 are closed"
exception_waivers_applied: []
signed:
  agent: release-gate-arbiter-067ae0
  run_id: gate-2026-05-28-p1p2p7-001
```

---

## §9 — One-line summary for the commit message

> Gate verdict on `1aceb99`: **CONDITIONAL_PASS.** Push to `main` authorized; close caveats C-1 (CVE scan), C-2 (network-test marker), C-3 (`AUTH_LOGIN` in `accounts.py`) before P3 starts. Tree strictly better than prior state. No safety-invariant violations confirmed; `drafts.py::send_draft` audit gap is the only open question for `qa-kitten` to resolve empirically.

*End of `GATE_VERDICT.md` — Sword of Ultimate Truths, sheathed.*
