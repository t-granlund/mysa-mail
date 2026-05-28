# Uncommitted Work Triage — Decision Sheet for Tyler

> **Author:** Richard (code-puppy-9f499d) · **Date:** 2026-05-28
> **Purpose:** This Personal-Assistant repo has **60+ uncommitted file changes** accumulated across prior sessions plus this one. This doc classifies them into logical commits so you can decide what to ship vs. what needs another look. **No files have been committed** — this is decision-support only.

---

## TL;DR

Everything uncommitted falls into **6 coherent groups**. Recommended commit order at the bottom (§7).

| Group | Files | Risk | Recommendation |
|------|-------|------|----------------|
| **A. DBOS removal** | 2 | Low | ✅ Ship — already complete and reviewed in ADR |
| **B. Honker engine landing** | ~15 (mostly new) | Low | ✅ Ship — `mysa_mail/engine/` is the Phase 4 deliverable per ADR-002 |
| **C. DBOS→honker call-site refactors** | ~12 | Medium | ✅ Ship together with B (they depend on it) |
| **D. This-session deliverables (D1–D4)** | ~10 | Low | ✅ Ship as its own commit per deliverable |
| **E. Web frontend polish pass** | ~30 (all `web/`) | Low | ✅ Ship as one commit — looks like a lint / a11y pass |
| **F. Loose ends** | 3 | Needs review | ⚠️ Quick eyeball before commit |

---

## 1. Group A — DBOS removal (the easy one)

**What:** Delete the DBOS config file. The migration plan was already archived this session.

| Path | Status | Notes |
|------|--------|-------|
| `dbos-config.yaml` | deleted | Companion to the removed `dbos` Python dep in `pyproject.toml` (already removed in a prior commit). Zero remaining DBOS references in code (`grep -r 'import dbos' mysa_mail/` is empty). |
| `DBOS_MIGRATION_PLAN.md → docs/archive/...` | renamed (this session) | Banner at top already says "COMPLETE — DBOS has been fully removed." Safe to ship. |

**Recommended commit:** `chore: archive DBOS migration plan and config (Phase 5e)`

---

## 2. Group B — Honker engine landing (the big one)

**What:** The actual `mysa_mail/engine/` module that replaces DBOS per ADR-002. This is **Phase 4** of the migration — the new core. All files are **net new** (untracked, marked `??`).

| Path | Likely role |
|------|-------------|
| `mysa_mail/engine/__init__.py` | Module surface |
| `mysa_mail/engine/core.py` | Honker engine wiring |
| `mysa_mail/engine/outbox.py` | Transactional outbox (per ADR §6) |
| `mysa_mail/engine/queues.py` | SQLite-native task queue |
| `mysa_mail/engine/scheduled.py` | Periodic task decorators (replaces `@DBOS.scheduled`) |
| `mysa_mail/engine/migrations.py` | DDL bootstrap for engine tables |
| `mysa_mail/engine/notify_ws.py` | WebSocket fanout for engine events |
| `mysa_mail/engine/locks.py` | Cooperative locks (per ADR §6.4) |
| `mysa_mail/engine/rate_limits.py` | Token-bucket rate limiter |
| `mysa_mail/engine/alpha_risk.py` | Per ADR §7 alpha-risk ledger |
| `mysa_mail/engine/jobs/` | Job modules directory |
| `mysa_mail/api/routes/engine.py` | HTTP surface for engine introspection (queue depth, etc.) |
| `tests/architecture/test_engine_contracts.py` | Fitness functions for engine (per ADR §11) |
| `tests/integration/test_engine_outbox.py` | Outbox integration tests |
| `HONKER_ARCHITECTURE_ADR.md` | The accepted ADR-002 itself (untracked!) |

**Verification needed before commit:**
- [ ] `pytest tests/architecture/test_engine_contracts.py` passes (it's in the 26 architecture tests already passing as of this session ✅)
- [ ] `pytest tests/integration/test_engine_outbox.py` passes (integration suite wasn't run this session — recommend running before commit)

**Recommended commit:** `feat(engine): land honker engine module per ADR-002 Phase 4`

---

## 3. Group C — DBOS→honker call-site refactors

**What:** Existing modules edited to call into the new `engine/` instead of DBOS. These changes are **only meaningful after Group B lands** — they import from `mysa_mail.engine`.

| Path | Lines changed | What likely happened |
|------|--------------:|---------------------|
| `mysa_mail/workflows/scheduled.py` | 83 | `@DBOS.scheduled` → `@engine.scheduled.periodic_task` (still has pure-logic functions — see IMPL §8 row 5e correction) |
| `mysa_mail/workflows/approval.py` | 89 | `ApprovalWorkflow` durabilized via honker outbox |
| `mysa_mail/workflows/subscription_manager.py` | 6 | Small adjustment, likely just imports |
| `mysa_mail/api/routes/messages.py` | 247 | Routes route through engine outbox for destructive ops |
| `mysa_mail/api/routes/calendar.py` | 150 | Same pattern for calendar mutations |
| `mysa_mail/services/calendar.py` | **536** | Biggest single file change. **Worth reviewing closely.** Calendar service refactor — possibly extraction of models into `services/calendar_models.py` (new file). |
| `mysa_mail/services/calendar_models.py` | new file | Likely the model extraction destination |
| `mysa_mail/ai/summarize.py` | 195 | AI summarize service refactor (matches Phase 5b/c era) |
| `mysa_mail/ai/reply_service.py` | 118 | Same |
| `mysa_mail/cli/briefing.py` | 4 | Tiny — likely import update |
| `mysa_mail/main.py` | 113 | Lifespan: `init_db` + honker engine startup replaces `DBOS.launch()` |
| `mysa_mail/config.py` | 45 | New settings for honker + AI consent (`ai_allow_cloud_inference` already lives here) |
| `mysa_mail/storage/database.py` | 29 | DDL additions for engine tables; small |

**Tests modified in lock-step (this is reassuring):**
- `tests/integration/test_api_messages.py` (+63)
- `tests/unit/test_ai.py` (+12)
- `tests/unit/test_approval_workflow.py` (+21)
- `tests/unit/test_scheduled.py` (+10)

**Classifier signal modules** — each lost 2-3 lines:
- `classifiers/signals/{actionability,automation,domain,receipt,subscription}.py`

All five lost the same handful of lines. **Best guess:** they all imported `from dbos import ...` for a decorator that was used in zero places, and the import was deleted. **Cheap to verify:** `git diff classifiers/signals/actionability.py` should show only an import line.

**`pyproject.toml` (+2 / -2) and `uv.lock` (671 lines):**
- `pyproject.toml` change is almost certainly just `dbos` removed (confirmed earlier this session). Tiny.
- `uv.lock` is huge but mechanically generated — never review by hand; check it matches `pyproject.toml` with `uv lock --check` (or just trust it).

**Recommended commit:** `refactor: route workflows/routes/services through honker engine`
(Or split per subsystem if you want smaller commits: workflows, routes, services, AI.)

**Verification needed before commit:**
- [x] `pytest tests/unit tests/architecture` — 267 passed this session ✅
- [ ] `pytest tests/integration` — not run this session, **recommend running**

---

## 4. Group D — This-session deliverables (mine)

**What:** The four deliverables (D1, D2, D3, D4) I completed in this session per the planning agent's roadmap.

### D1: Doc cleanup
| Path | Change |
|------|--------|
| `DBOS_MIGRATION_PLAN.md` → `docs/archive/DBOS_MIGRATION_PLAN.md` | Already covered in Group A. |
| `HONKER_ARCHITECTURE_IMPL.md` | Corrected Phase 5e (the wrong "delete workflows/scheduled.py" instruction) + updated phase status table for D2/D3/D4/Ollama. |

### D2: AI_INFERENCE audit emission
| Path | Change |
|------|--------|
| `mysa_mail/security/audit.py` | +4 lines: added `AI_INFERENCE` + `AI_INFERENCE_DENIED` to `AuditEventType` enum. |
| `mysa_mail/ai/provider.py` | Added `AuditedAIProvider` decorator + `emit_ai_inference_denied()` helper + wired into `get_ai_provider()` factory. **Note:** this file is `??` untracked — it was created in a prior session (likely Phase 5c/Ollama work) and I modified it. |
| `tests/unit/test_ai_provider.py` | Added 4 audit-behavior tests + updated existing factory tests to expect `AuditedAIProvider` wrapper. Also `??` — created by prior session. |

### D3: Legacy mail-remediation ingest (Phase 6)
| Path | Change |
|------|--------|
| `mysa_mail/legacy/__init__.py` | NEW — module surface |
| `mysa_mail/legacy/schemas.py` | NEW — 6 SQLAlchemy tables |
| `mysa_mail/legacy/ingest.py` | NEW — registry + idempotent runner |
| `mysa_mail/cli/legacy.py` | NEW — `mysa-mail legacy ingest` Typer subcommand |
| `mysa_mail/cli/commands.py` | +2 lines: register the `legacy` subapp |
| `tests/unit/test_legacy_ingest.py` | NEW — 8 tests, all pass |

### D4: Apple Mail Envelope Index reader (Phase 7a)
| Path | Change |
|------|--------|
| `mysa_mail/providers/apple_native.py` | NEW — read-only SQLite reader (~270 lines) |
| `tests/unit/test_apple_native.py` | NEW — 13 tests, all pass |

**Recommended commits:**
1. `feat(audit): emit AI_INFERENCE events for every AI provider call (Phase 5g)`
2. `feat(legacy): ingest mail-remediation CSVs into legacy_* tables (Phase 6)`
3. `feat(providers): read-only Apple Mail Envelope Index reader (Phase 7a)`
4. `docs: update IMPL phase status + correct Phase 5e workflows/scheduled.py note`

All four are low-risk, well-tested, and self-contained.

---

## 5. Group E — Web frontend polish pass

**What:** 30+ `.svelte` files each with tiny edits (1-10 lines each). Plus `vite.config.ts` (+71), `package.json` (+8), and `package-lock.json` (11k lines — generated).

**Pattern:** No new components, no architectural shift. Looks like:
- a11y / lint fixes (most files)
- A few component refactors (`ThreadView`, `Skeleton`, `GroupsList` are slightly larger)
- A vite config update (likely a plugin or proxy change)

**Risk:** Low if you trust the prior session's polish work. Higher if there's no record of why these specific files were touched.

**Recommended action:** `git diff web/ | less` for a 5-min spot check, then ship as one commit: `chore(web): polish pass — a11y, lint, minor refactors`.

---

## 6. Group F — Loose ends needing your eyeball

| Path | Why it's flagged |
|------|------------------|
| `MYSA_MULTI_MAILBOX_UX_ADR.md` | UX ADR for multi-mailbox support — clearly relates to Phase 5d (which isn't done yet). Either: (a) preview-version that should ship as draft, (b) someone's WIP that needs a "DRAFT" banner before commit, or (c) ready to ship as an accepted ADR. **Quick read recommended.** |
| `scripts/bootstrap_dev.py` | New dev bootstrap script. No record of when added. Probably useful, but worth a 30-sec skim to confirm it doesn't leak secrets or assume a specific local env. |
| `research/honker-vs-dbos-2025/` | The research dir that ADR-002 cites. Definitely keep — this is the citations basis for the architecture. Just include in the engine-landing commit. |

---

## 7. Recommended commit order

The dependency graph is:

```
A (DBOS config delete)  ──────────────────────────┐
                                                  ↓
B (honker engine landing) ──→ C (call-site refactors) ──→ D (this-session work)
                                                              ↓
                                                          E (web polish)
                                                              ↓
                                                          F (after review)
```

Concrete order:
1. **A + B** as one commit or two — either works. `feat(engine): land honker engine + remove DBOS config (ADR-002 Phase 4 + 5e)`.
2. **C** — `refactor: route workflows/routes/services through honker engine`. *Run integration tests first.*
3. **D** as 4 commits (audit, legacy, apple_native, docs). Already verified.
4. **E** after a `git diff web/` skim.
5. **F** files individually after a 5-min review of each.

---

## 8. What NOT to commit yet

Nothing in the working tree is "must not commit." But **commit nothing blindly**:
- `services/calendar.py` (+536) is the largest single-file diff and deserves a 5-min look before shipping.
- `MYSA_MULTI_MAILBOX_UX_ADR.md` — confirm status (draft vs. accepted).
- Integration tests for Group C should run green before C ships.

---

## 9. Open questions for Tyler

1. **Do you want one big commit per group, or smaller per-subsystem commits?** I've recommended one-per-group above, but happy to split further if you prefer atomic history.
2. **Was the web/ polish pass intentional or accidental?** If there's no record of it being requested, worth confirming with whoever was last in that codebase.
3. **Is `MYSA_MULTI_MAILBOX_UX_ADR.md` accepted, or still a draft?** Status banner needed either way before commit.

---

*If you say "ship A+B+D, defer C/E/F" I can stage and commit those right now. Otherwise this doc is here as decision support.*
