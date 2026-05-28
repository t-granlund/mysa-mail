# 📊 Mysa Mail — Project Status Dashboard

> **Last Updated:** 2026-05-28 (P1+P2+P7 wiggum-loop session)
> **Current Architecture:** **Honker** (post-DBOS) — see `HONKER_ARCHITECTURE_ADR.md`
> **Active Branch:** `develop` (multiple wiggum-loop phases landed this session)
> **Phase Tracker:** `HONKER_ARCHITECTURE_IMPL.md` §8 is the canonical phase status table
> **Build Roadmap:** `BUILD_GOALS.md` (7-phase) + `GATE_CRITERIA.md` (adversarial gate)
> **Status:** 🟢 **P1, P2, P7 complete** · 🟢 **Phase 5g + 6 + 7a complete** · 🟡 **P3 (Phase 5d auth) pending** · ⏳ **P4/P5/P6, Phase 5f deferred**

---

## 1. 🧠 Project Overview

**Mysa Mail** is a local-first, safety-first personal email command center. Find your calm in the chaos. It provides:

- **Smart Classification** — Multi-signal classification with 5 specialized detectors
- **Action Buckets** — Organize emails by urgency (`ACTION_REQUIRED`, `URGENT`, `FYI`, ...)
- **Storage Buckets** — Route to domains, subscriptions, receipts, automations
- **Daily Briefs** — AI-powered email summaries (cloud opt-in; local Ollama default)
- **Rule Engine** — Custom routing with approval workflows + change sets
- **Multi-Provider** — Microsoft 365 (Graph), Google Gmail (IMAP/CalDAV planned), Apple iCloud (IMAP + local Envelope Index)
- **Privacy-First AI** — Cloud inference is opt-in (`AI_ALLOW_CLOUD_INFERENCE`); local Ollama is the default fallback; every inference call emits an `AI_INFERENCE` audit row with prompt-hash-only (never content)
- **Legacy Data Ingest** — `mysa-mail legacy ingest` imports prior `mail-remediation/` decisions (5,700+ rows) into `legacy_*` tables for de-duplication
- **Modern Web UI** — SvelteKit frontend with demo mode, dark mode, full keyboard nav, WCAG 2.2 AA

**Hard product invariants** (from `requirements.md`): no permanent deletes; no autonomous sends; no auto-unsubscribe; every destructive write goes through approval workflow.

---

## 2. 🏗️ Architecture Summary

### Backend: Python/FastAPI + Honker

```
mysa_mail/
├── api/routes/        # FastAPI endpoints (12 route files, incl. engine routes)
├── ai/                # AI provider abstraction + audit wrapper
│   └── provider.py    # AIProvider ABCs + AuditedAIProvider decorator
├── classifiers/       # Orchestrator + 5 signal detectors
├── engine/            # 🆕 Honker engine (post-DBOS): queues, outbox,
│   ├── core.py        #     scheduled tasks, locks, rate-limits,
│   ├── outbox.py      #     alpha-risk ledger, migrations
│   ├── queues.py      # Replaces DBOS — SQLite-native, single-process
│   ├── scheduled.py   # @periodic_task decorator
│   ├── locks.py       # Cooperative locks per ADR §6.4
│   ├── alpha_risk.py  # Per ADR §7 — risk ledger
│   └── migrations.py
├── legacy/            # 🆕 mail-remediation CSV ingestion (Phase 6)
│   ├── schemas.py     # 6 legacy_* tables incl. ingest_runs
│   └── ingest.py      # IngestTarget registry; SHA-256 idempotency
├── models/            # Pydantic models (6 model files)
├── providers/         # Multi-provider abstraction
│   ├── apple.py       # iCloud IMAP + CalDAV
│   ├── apple_native.py # 🆕 Local Apple Mail Envelope Index reader (Phase 7a)
│   ├── google.py      # Gmail
│   └── microsoft.py   # MS Graph
├── rules/             # Rules engine + change sets
├── security/          # Headers, sanitization, audit, rate limits
│   └── audit.py       # AuditEventType incl. AI_INFERENCE (Phase 5g)
├── services/          # Graph client, auth, email, brief, calendar, CalDAV
├── storage/           # SQLite database + inbox index
├── workflows/         # Approval, automation, subscription (pure-logic now;
│                      #   scheduling moved to engine/scheduled.py)
├── cli/               # Typer CLI (incl. 'legacy ingest' subcommand)
├── config.py          # Environment configuration
└── main.py            # FastAPI app entry point + honker lifespan
```

### Frontend: SvelteKit (Vercel-deployed)

```
web/src/
├── lib/
│   ├── api/           # API client, demo data, endpoints
│   ├── auth/          # MSAL authentication
│   ├── components/    # 150+ Svelte components (15 directories)
│   ├── stores/        # Svelte stores (15 store files)
│   ├── keyboard/      # Shortcut system
│   ├── undo/          # Undo manager + action handlers
│   ├── utils/         # Utilities (a11y, cache, debounce, etc.)
│   └── types/         # TypeScript types
├── routes/(app)/      # 16 SvelteKit pages
└── DESIGN_SYSTEM.md   # Design system documentation
```

### Database: SQLite (single file)

- **Location:** `mysa_mail.db`
- **ORM:** SQLAlchemy 2.0 (async) with aiosqlite
- **Core tables:** `inbox_index`, `rules`, `subscription_cards`, `pending_approvals`, `briefing_runs`, `change_log`, `audit_log`
- **Honker tables:** `engine_queue`, `engine_outbox`, `engine_scheduled_runs`, `engine_locks`, `engine_alpha_risk`
- **Legacy tables (Phase 6):** `legacy_subscription_audit`, `legacy_rule_proposals`, `legacy_outlook_rules`, `legacy_folder_layout`, `legacy_personal_subscriptions`, `legacy_ingest_runs`

---

## 3. ✅ Phase Status Tracker

> **Canonical source:** `HONKER_ARCHITECTURE_IMPL.md` §8. This is a summary view.

| Phase | Description | Status |
|------|-------------|--------|
| 1–4  | DBOS→honker migration core (Phases 1-4 + 5a) | ✅ Done (prior sessions) |
| **5a** | Delete DBOS dependency | ✅ Done |
| **5b** | AI cloud-inference consent gating | ✅ Done |
| **5c** | Local LLM via Ollama (MLX deferred) | ✅ Done |
| **5d** | **Multi-account `auth/` (MSAL + Google + Apple IMAP)** | 🟡 **Pending — next critical path** |
| **5e** | Cleanup / archive DBOS plan | ✅ Done 2026-05-28 |
| **5f** | Per-account cloud-AI opt-in override | ⏳ Blocked on 5d |
| **5g** | `AI_INFERENCE` audit log emission | ✅ Done 2026-05-28 |
| **6**  | Legacy mail-remediation ingest | ✅ Done 2026-05-28 |
| **7a** | Apple Mail Envelope Index reader (read-only) | ✅ Done 2026-05-28 |
| **7b** | AppleScript bridge (write/move/flag) | ⏳ Deferred (separate ADR) |

---

## 4. ✅ Feature Completeness Matrix

### Backend API Endpoints

| Endpoint | Status | Description |
|----------|--------|-------------|
| `/api/v1/brief` | ✅ Complete | Daily email brief |
| `/api/v1/triage/queue` | ✅ Complete | Triage queue with classification |
| `/api/v1/triage/process` | ✅ Complete | Process triage decisions |
| `/api/v1/messages` | ✅ Complete | List, get, update messages |
| `/api/v1/rules` | ✅ Complete | CRUD for routing rules |
| `/api/v1/subscriptions` | ✅ Complete | Subscription management |
| `/api/v1/groups` | ✅ Complete | Microsoft 365 Groups |
| `/api/v1/search` | ✅ Complete | Full-text search |
| `/api/v1/ai` | ✅ Complete | Smart replies, summarization, action items (now audited) |
| `/api/v1/accounts` | 🟡 Backend done | Frontend wiring pending |
| `/api/v1/engine` | ✅ Complete | Honker engine introspection (queue depth, outbox, alpha-risk) |
| `/api/v1/briefing/*` | ✅ Complete | Today / latest briefing endpoints |

### Frontend Pages (16 total) — all routes implemented; see §6 for UAT status

| Page | Route |
|------|-------|
| Dashboard | `/` |
| Triage | `/triage` |
| Message Detail | `/messages/[id]` |
| Automations | `/automations` |
| Receipts | `/receipts` |
| Subscriptions | `/subscriptions` |
| Rules | `/rules` |
| Search | `/search` |
| Groups + Group Detail | `/groups`, `/groups/[id]` |
| Buckets + Bucket Detail | `/buckets`, `/buckets/[bucket]` |
| Changelog | `/changelog` |
| Inbox | `/inbox` |
| Login | `/login` |
| Components (dev) | `/components` |

### Core Systems

| System | Status | Notes |
|--------|--------|-------|
| Classification Orchestrator | ✅ | 5 signal detectors |
| Domain / Automation / Subscription / Actionability / Receipt signals | ✅ | All 5 production-ready |
| Honker engine | ✅ | Queues, outbox, scheduled, locks, alpha-risk all landing in Group B commit |
| AI provider abstraction | ✅ | Disabled / Ollama / Anthropic / OpenAI; all wrapped in `AuditedAIProvider` |
| AI cloud-inference consent gate | ✅ | `ai_allow_cloud_inference` env flag; fallback to Ollama; `AI_INFERENCE_DENIED` audited |
| Audit log subsystem | 🟡 | Built + tested; only AI events wired so far. **Gap:** `EMAIL_DELETE`/`EMAIL_MOVE`/`AUTH_LOGIN` enum values exist but have no emission sites. |
| Legacy data ingest | ✅ | 5,703 rows ready (152 + 185 + 72 + 125 + 5,169); idempotent via SHA-256 |
| Apple Mail local reader | ✅ | Read-only SQLite tap; no live-data smoke test yet |
| Multi-account auth (Phase 5d) | 🟡 | Single-account auth works; multi-account `auth/` module not started |

---

## 5. 🏥 Build Health

### Test Suite

| Suite | Count | Status |
|------|------:|--------|
| `tests/unit/` | ~210+ | ✅ All passing |
| `tests/architecture/` | 26 (+3 skipped — schemathesis not installed) | ✅ All passing |
| `tests/integration/` | unknown count | ⚠️ Not run this session — recommend before merging Groups B/C |
| **Total verified this session** | **267 passed, 3 skipped** | ✅ |

### Coverage Highlights (post-session)

- **AI subsystem:** 15 tests covering all 4 providers, factory branches, audit emission, content-safety invariant, audit-failure resilience, prompt-hash determinism
- **Legacy ingest:** 8 tests covering helpers (int/bool/sha256), full ingest, idempotency, dry-run, missing-file, file-modification re-ingest
- **Apple native reader:** 13 tests covering path resolution, mailbox listing, message filtering, schema mismatch failure, epoch-to-datetime conversion

### Open Quality Gates

| Gate | Status |
|------|--------|
| Unit + architecture tests green | ✅ |
| Integration tests run this cycle | ❌ — not executed this session |
| `release-gate-arbiter` adversarial review | ❌ — not run |
| `qa-kitten` E2E browser tests | ❌ — planned (see §6) |
| `security-auditor` STRIDE review on AI path | ❌ — recommended before any cloud AI consent default change |

---

## 6. 🧪 End-to-End / UAT Coverage Matrix

> **Convention:** ✅ = test exists and passes · 🟡 = test exists but stale/skipped · ❌ = no test, needs writing

### Critical-Path User Flows

| Flow | Backend Test | Frontend Test | Browser E2E |
|------|:------------:|:-------------:|:-----------:|
| **Login → MSAL auth → first inbox sync** | 🟡 unit only | ✅ MSAL wired (last commit) | ❌ — qa-kitten target |
| **Classify single message → assign bucket** | ✅ orchestrator unit | 🟡 | ❌ — qa-kitten target |
| **Triage 10 messages → bulk action** | ✅ workflow unit | ✅ component | ❌ — qa-kitten target |
| **Create rule → approval → apply to backlog** | ✅ approval workflow | 🟡 | ❌ — qa-kitten target |
| **Unsubscribe via subscription card** | ✅ subscription manager | 🟡 | ❌ — qa-kitten target |
| **Daily briefing generation** | ✅ +55 tests (briefing absorption) | ✅ today page | ❌ — qa-kitten target |
| **AI smart reply (cloud opt-in)** | ✅ provider tests | 🟡 frontend AI components pending | ❌ |
| **AI smart reply (cloud opt-out → fallback to local)** | ✅ factory test | ❌ | ❌ |
| **Legacy mail-remediation ingest E2E** | ✅ 8 unit tests + manual dry-run verified | n/a | n/a (CLI-only) |
| **Apple Mail Envelope Index read (live data)** | ✅ synthetic fixture; 🟡 no real Mac.app data on this box | n/a | n/a |
| **Calendar event create via CalDAV/Graph** | 🟡 partial | 🟡 | ❌ |
| **Multi-account switch (Phase 5d)** | ❌ — module doesn't exist yet | ❌ | ❌ |

### Backend Unit Coverage by Subsystem

| Subsystem | Coverage | Notes |
|-----------|---------:|-------|
| AI provider system | ✅ 15 tests | Including audit emission |
| Classification orchestrator + 5 signals | ✅ Strong | Per detector |
| Workflows (approval, subscription) | ✅ +20 tests | Honker-backed |
| Briefing pipeline | ✅ +55 tests | News-Household absorption |
| Legacy ingest | ✅ 8 tests | Including idempotency |
| Apple native reader | ✅ 13 tests | Synthetic fixture |
| Honker engine | 🟡 Architecture tests exist (Group B) | Integration tests in Group B |
| Audit emission | ✅ For AI; ❌ for everything else | Documented gap |

### What `qa-kitten` Will Cover (Phase: scheduled this session)

The browser-based E2E suite will be authored by `qa-kitten` against the running stack and exercise:

1. Login → demo account → inbox loads
2. Open a message → see thread → reply (without sending — confirm safety invariant)
3. Triage view → bulk select 10 → bulk archive (with approval modal)
4. Create a routing rule → confirm preview → apply
5. Open subscription card → trigger unsubscribe (must show approval, never auto-execute)
6. Brief page → load today's brief → expand a card
7. Dark mode toggle → reload → mode persists
8. Keyboard nav: `?` opens shortcuts; `g i` goes to inbox; `j/k` navigates messages

---

## 7. 🚀 Quick Start Commands

### Backend (Python + uv)

```bash
# Install dependencies (uv is the standard now)
uv sync

# Initialize database (creates honker engine tables + legacy_* tables)
.venv/bin/mysa-mail db init

# Authenticate with Microsoft
.venv/bin/mysa-mail auth login

# Start API server
.venv/bin/uvicorn mysa_mail.main:app --reload

# Run tests
.venv/bin/python -m pytest tests/unit tests/architecture
```

### Frontend (npm)

```bash
cd web/
npm ci
npm run dev          # http://localhost:5173
npm run build
npm run check        # type-check
npm run lint
```

### Legacy Data Ingest (new this session)

```bash
# Dry-run to see what would be imported
.venv/bin/mysa-mail legacy ingest --source ~/mail-remediation --dry-run

# List registered ingestion targets
.venv/bin/mysa-mail legacy ingest --list

# Actually ingest (idempotent — re-runs are no-ops)
.venv/bin/mysa-mail legacy ingest --source ~/mail-remediation
```

---

## 8. ⚠️ Known Gaps & Blockers

### Critical Path Blockers

| Item | Why it blocks | Owner |
|------|---------------|-------|
| **Phase 5d — Multi-account auth/ module** | Blocks Phase 5f (per-account AI consent); user can only attach one account today | Next session |
| **Audit subsystem only wired for AI** | `EMAIL_DELETE`/`EMAIL_MOVE`/`AUTH_LOGIN` etc. emit nothing; compliance gap | Next session (after auth/) |
| **Integration tests not run this cycle** | Group B/C commits should run them first | Next session pre-merge |
| **Apple Mail reader has no live verification** | Synthetic-fixture tests only; this Mac has no `~/Library/Mail/` | Verify on a Mac with Mail.app data |

### Uncommitted Work Still in Tree (see `UNCOMMITTED_WORK_TRIAGE.md`)

| Group | Lines | What | Recommendation |
|-------|------:|------|----------------|
| **B** Honker engine landing | ~3,000 | `mysa_mail/engine/`, `api/routes/engine.py`, ADR, fitness tests, integration tests | Commit after `pytest tests/integration` passes |
| **C** DBOS→honker call-site refactors | ~1,500 | `workflows/`, `api/routes/`, `services/calendar.py` (536-line refactor), `main.py`, etc. | Commit with B |
| **E** Web frontend polish | ~30 svelte files | Lint/a11y pass | Independent — ship after `npm run check` clean |
| **F** Review-needed | 3 files | `MYSA_MULTI_MAILBOX_UX_ADR.md` (draft?), `scripts/bootstrap_dev.py`, `research/honker-vs-dbos-2025/` | Eyeball each before commit |

### Product Invariants Still Enforced (verify on every change)

- ❌ No permanent deletes (only "Deleted Items" folder move)
- ❌ No autonomous sends (every reply goes through user approval)
- ❌ No auto-unsubscribe (every unsubscribe is user-initiated)
- ✅ Every destructive write goes through `pending_approvals` table with TTL
- ✅ Every AI inference produces an `audit_log` row

---

## 9. 🗺️ Roadmap

### This Session ✅
- [x] Phase 5e — Archive DBOS plan
- [x] Phase 5g — AI_INFERENCE audit emission
- [x] Phase 6 — Legacy mail-remediation ingest
- [x] Phase 7a — Apple Mail Envelope Index reader

### Next Session (priority order)
1. **Triage Group B/C/E/F commits** per `UNCOMMITTED_WORK_TRIAGE.md`
2. **Phase 5d** — `mysa_mail/auth/` multi-account module (MSAL refresh, Google OAuth, Apple app-password)
3. **Audit wiring** — `EMAIL_DELETE` + `EMAIL_MOVE` + `AUTH_LOGIN` emission sites
4. **`qa-kitten` E2E suite** — browser-based UAT (kicked off this session — see §6)
5. **Phase 5f** — Per-account cloud-AI opt-in override (gated on 5d)

### Medium Term
- [ ] Apple Mail live-data smoke test on Mac with Mail.app
- [ ] WebSocket real-time updates (honker engine publishes; frontend subscribes)
- [ ] PWA / offline support
- [ ] CardDAV contacts integration
- [ ] Frontend AI reply components

### Long Term
- [ ] Mobile native app
- [ ] Browser extension
- [ ] Slack/Teams integration

---

## 10. 📚 Documentation Index

| Document | Role |
|----------|------|
| **`HONKER_ARCHITECTURE_ADR.md`** | ADR-002 — canonical architecture decision (post-DBOS) |
| **`HONKER_ARCHITECTURE_IMPL.md`** | Phase status tracker + implementation playbook |
| **`MYSA_MULTI_MAILBOX_UX_ADR.md`** | Multi-mailbox UX (draft, pending review) |
| **`UNCOMMITTED_WORK_TRIAGE.md`** | Decision sheet for the 60+ pre-session uncommitted files |
| **`PROJECT_STATUS.md`** | This document |
| **`requirements.md`** | Product requirements + safety invariants |
| **`README.md`** | Project front door |
| **`QUICKSTART.md`** | Getting-started guide |
| **`CHANGELOG.md`** | Version history |
| **`DEPLOYMENT_GUIDE.md`** | Backend deployment |
| **`web/DEPLOYMENT.md`** | Vercel frontend deployment |
| **`web/QA_CHECKLIST.md`** | Manual UAT procedures |
| **`web/docs/ACCESSIBILITY.md`** | WCAG compliance |
| **`docs/archive/DBOS_MIGRATION_PLAN.md`** | Historical — superseded by honker ADR |

---

## 11. 🔢 Project Stats

| Metric | Count |
|--------|------:|
| Python source files | ~80 |
| Svelte components | 150+ |
| TypeScript files | ~50 |
| Frontend pages | 16 |
| API endpoints | 12 routes |
| Signal detectors | 5 |
| Email providers (active) | 3 (Microsoft, Google, Apple) + Apple-native reader |
| Honker engine modules | 10 (core, queues, outbox, scheduled, locks, rate_limits, alpha_risk, migrations, notify_ws, jobs/) |
| Legacy ingestion targets | 5 (5,703 rows total) |
| Backend tests verified this session | 267 passed, 3 skipped |
| Documentation files | 14 |

---

*This document is auto-updated by the planning agent + code-puppy after each phase transition. The phase status table in `HONKER_ARCHITECTURE_IMPL.md` §8 is the canonical source for individual phase state.*

*Last revised by Richard (code-puppy-9f499d) on 2026-05-28.*
