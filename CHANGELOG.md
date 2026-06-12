# Changelog

All notable changes to Mysa Mail will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased] — P1/P2/P7 Close-out Session (2026-05-28)

This entry covers the 18-commit session that closed every BLOCKING caveat
raised by `release-gate-arbiter` across round-1 (`GATE_CRITERIA.md`),
round-2 (`GATE_VERDICT.md`), and round-3 (`GATE_VERDICT_R3.md`). The
develop branch is now authorized for merge to main.

### Security

- **Closed 3 HIGH-severity runtime CVEs** in Starlette (CVE-2025-54121,
  PYSEC-2026-161, CVE-2025-62727) by bumping Starlette `0.46.2 → 1.2.0`
  and FastAPI `0.115.14 → 0.136.3` (the FastAPI bump was required because
  Starlette 1.x removed the deprecated `on_startup` Router kwarg).
- **Closed 5 additional CVEs** by bumping urllib3 `2.6.3 → 2.7.0`, idna
  `3.13 → 3.17`, pygments `2.19.2 → 2.20.0`, markdown `3.6 → 3.9.x`, and
  pinning cryptography `>= 46.0.6` (closes CVE-2024-12797, CVE-2026-26007,
  PYSEC-2026-35).
- **OAuth tokens-at-rest encryption (AC-P3-13/14):** new
  `mysa_mail/security/secrets.py` ships `SecretBox` over Fernet with
  sentinel-prefixed ciphertext (`enc::v1::`) and idempotent migration of
  legacy plaintext rows. `providers/manager.py` now encrypts on
  INSERT/UPDATE and decrypts on read for `access_token` and
  `refresh_token` columns.
- **SecretBox strict-mode reader (closes C-R3-4 — `Personal-Assistant-gct`):**
  `SecretBox.decrypt()` is now flag-gated by `Settings.secrets_strict`
  (env: `MYSA_SECRETS_STRICT`, default `False`). In permissive mode
  (default, the migration window) legacy plaintext flows through but
  every read increments the `mysa_secrets_legacy_plaintext_reads_total`
  counter and — once per process per `secret_key` — emits a `WARN` log
  + `SECRET_LEGACY_PLAINTEXT_READ` audit event. In strict mode any
  non-sentinel value raises `SecretBoxStrictViolation` (subclass of
  `SecretBoxError`). Audit payload schema is pinned to
  `{caller, secret_key, sentinel_expected}` — no plaintext, no hash,
  no prefix, no length, enforced by
  `test_secretbox_audit_payload_excludes_plaintext`. Full rollout plan
  in `SECURITY_BASELINE.md`.
- **Final pip-audit posture:** 5 CVEs (was 13). All 5 remaining are
  dev-tooling only (black, pip×3, pytest) and do not load into the
  production FastAPI runtime.

### Auditing

- **`EMAIL_SEND` audit event** wired into `drafts.py::send_draft` with
  mandatory `confirm=true` query parameter (closes round-2 C-3).
- **`AUTH_LOGIN` audit event** wired into all three account-add routes
  (`add_microsoft_account`, `add_google_account`, `add_apple_account`).
- **`AUTH_LOGOUT` audit event** wired into `remove_account` with a
  defensive read of the provider label (closes round-3 C-R3-3).
- **Architecture fitness function** in `tests/architecture/` expanded
  from 3 to 8 destructive handlers across 3 route files; auth-contracts
  fitness expanded to 3 SQL verbs × 3 credential columns = 9 cells
  (closes round-3 C-R3-2).
- **`SECRET_LEGACY_PLAINTEXT_READ` audit event** added to `AuditEventType`
  with a pinned `{caller, secret_key, sentinel_expected}` payload schema
  and a dedicated no-value-leak test. Emitted by `SecretBox.decrypt()`
  in permissive mode (see Security section).

### Testing

- **53 architecture tests** (up from 33 at session start, +60%).
- **26 new security/encryption unit tests** for the SecretBox subsystem.
- **safety-invariants E2E suite** migrated to the route-mock pattern
  used by qa-N specs: 21 passed / 10 skipped (by design) / 0 failed
  in 27.2s. Three distinct fixes: missing API mocks for the no-backend
  preview server, `force: true` clicks on sr-only-overlay checkboxes,
  explicit mock for the hardcoded `api.your-domain.com` URL that
  bypassed `/api/` mocks.
- **`pytest.mark.network` marker** introduced (`pyproject.toml`) so the
  canonical CI command is now `pytest -m "not network"` — no more
  `--ignore` flags.
- **pytest-asyncio state-leak resolved** (`test_engine_outbox.py` +
  `test_api_subscriptions::test_list_requires_auth`). Two-part fix:
  (1) `mysa_mail/storage/database.py::close_db()` now NULLs its
  `_engine` and `_session_factory` globals after disposing — previously
  it left stale references that poisoned the next test's `init_db()`;
  (2) new `tests/integration/conftest.py` adds an autouse function-scoped
  fixture that resets all module-level engine / DB / settings globals
  after every integration test. Full integration suite now
  **159 pass / 0 fail in <4s** under full-suite ordering.

### Testing

- **Pytest no longer hangs post-summary (`Personal-Assistant-89p`):** root
  cause was `AppleNativeReader.__aenter__` opening an aiosqlite connection
  before `_verify_schema()` could raise `EnvelopeIndexSchemaMismatch`. When
  `__aenter__` raises, Python does NOT call `__aexit__` — so the connection
  was leaked, leaving the aiosqlite worker thread alive and preventing the
  process from exiting. Fix: wrap the post-connect logic in `try/except
  BaseException` inside `__aenter__` to close on any failure path before
  re-raising. Added regression test
  `test_schema_mismatch_closes_aiosqlite_connection` that asserts
  `reader._conn is None` after a failed enter. Full test suite (`pytest
  tests/ -m 'not network'`) now exits cleanly in ~6s real wall time
  (was: prints summary then hangs for minutes).

### Supply chain

- **Migrated to Poetry as canonical install path:** `poetry.lock` is now
  tracked (was gitignored); the stale `uv.lock` has been deleted. A fresh
  clone now reproduces the secure dependency tree with `poetry install`.
  Closes round-3 C-R3-1 (HIGH severity supply-chain integrity finding).
- **PEP 621 migration (`Personal-Assistant-1qr`):** `pyproject.toml` metadata
  fields (`name`, `version`, `description`, `authors`, `readme`, `license`,
  `keywords`, `classifiers`, `requires-python`) moved from `[tool.poetry]` to
  the PEP 621 `[project]` table. Entry points moved from
  `[tool.poetry.scripts]` to `[project.scripts]`. Dependencies remain in
  `[tool.poetry.dependencies]` (Poetry caret/tilde format) with
  `dependencies` declared in `[project.dynamic]`. `poetry check` now
  reports zero warnings (was 9). Poetry-specific config (`packages`)
  stays in `[tool.poetry]`. `pip install .` still works; `poetry.lock`
  regenerated.

### Documentation

- New file `GATE_VERDICT_R3.md` capturing the round-3 release-gate
  verdict (`CONDITIONAL_PASS` → all blocking caveats subsequently closed).
- `SECURITY_BASELINE.md` rewritten with closed/remaining CVE tables.
- `PROJECT_STATUS.md` test-count tables reconciled against
  `pytest --collect-only` (closes round-3 C-R3-5).
- GitHub Pages dashboard rebuilt; new `/verdict-r3.html` slug.

### Deferred to P3 (tracked in beads — `bd list` to see live status)

All P3 follow-ups are now first-class beads tickets with planning-agent-blessed
sequencing (`gct` → `1qr` → `y44`, plus `89p` as an independent low-priority
track). Run `bd ready` to see what's currently unblocked.

| Bead ID | P | Title | Origin |
|---|---|---|---|
| ✅ `Personal-Assistant-gct` | P1 | ~~C-R3-4: SecretBox strict-mode reader~~ — **CLOSED this session, see Security above** | Round-3 verdict caveat |
| ✅ `Personal-Assistant-1qr` | P2 | ~~PEP 621 migration~~ — **CLOSED this session, see Supply chain above** | Poetry deprecation |
| `Personal-Assistant-y44` | P2 | OAuth token-rotation lifecycle audit (rotation, refresh-on-401, refresh-failure-rollback, revocation) | AC-P3-13/14 extension |
| ✅ `Personal-Assistant-89p` | P3 | ~~pytest hangs ~minutes post-summary~~ — **CLOSED this session, see Testing below** | Discovered during commit 560bb4e |

### Tooling — beads tracker reinitialized

- **`bd init`** on `develop` re-established the local issues database after it
  had drifted into an unconfigured state (issue_prefix missing). Historical
  13 issues restored from `.beads/beads.left.jsonl`. The four P3 follow-up
  tickets above were filed cleanly, with `blocks` dependencies wired per the
  planning-agent's 2026-05-28 sequencing.
- Side-effect of `bd init`: added `.beads/hooks/`, `.beads/config.yaml`,
  `.beads/README.md`, `.claude/settings.json`, and refreshed `CLAUDE.md` with
  beads integration. All auto-committed in `911944b`.

---

## [1.1.0] - 2025-01-XX - UI Modernization Release

### 🎉 Highlights

This release brings major improvements to the frontend experience, including two new full-featured pages (Automations & Receipts), premium confirmation modals, a comprehensive demo mode system, and accessibility enhancements across the board.

---

### Added

#### New Pages

- **Automations Page** (`/automations`) - Full-featured automation management:
  - "Needs Review" and "Low Priority" tabs for categorizing automated emails
  - Stats cards (total automated, routed today, time saved)
  - Alert keyword detection for flagged content
  - Quick actions (view, archive, create rule from pattern)
  - Full demo mode support with realistic sample data

- **Receipts Page** (`/receipts`) - Comprehensive receipt tracking:
  - Merchant detection from 45+ known domains (Amazon, Uber, Apple, etc.)
  - Amount extraction from email subjects using regex patterns
  - Date range filtering (week, month, 3 months, all time)
  - Search by merchant name or subject line
  - Stats cards (total receipts, this month count, total amount)
  - Full demo mode support with realistic sample data

#### Premium Modals

- **Block Sender Modal** - Replaces native `confirm()` dialog:
  - Danger styling with red accent
  - Preview of sender being blocked
  - Clear action buttons with proper UX
  - Accessible with keyboard navigation

- **Delete Message Modal** - Replaces native `confirm()` dialog:
  - Danger styling with red accent
  - Preview of message being deleted
  - Undo hint in confirmation
  - Accessible with keyboard navigation

#### Demo Mode System

- **Centralized Demo Data** (`demoData.ts`):
  - ~50 realistic demo messages for each category
  - Consistent data structure across all pages
  - Realistic timestamps, senders, and content
  - Business-appropriate sample content

- **DemoModeBanner Component**:
  - Amber/gold styling for visibility
  - Shows when API is unavailable
  - Non-intrusive placement
  - Dark mode compatible

- **Demo Mode Integration**:
  - Dashboard: Shows demo widgets and stats
  - Triage: Shows demo queue items
  - Messages: Shows demo message detail
  - Automations: Shows demo automated emails
  - Receipts: Shows demo receipts with mock merchants

#### Accessibility Improvements

- **Touch Targets**: 44px minimum on all interactive elements
- **ARIA Labels**: Added to all icon-only buttons across all pages
- **Focus Management**: Proper focus trapping in modals
- **Keyboard Navigation**: Full support throughout application
- **Skip Links**: Skip to main content link on all pages
- **Screen Reader**: Live regions for dynamic content

#### Design System Compliance

- **IconName Type Export**: Exported from `Icon.svelte` with 100+ Lucide icons
- **Dark Mode Tokens**: Applied to all error components and banners
- **Empty States**: Unified pattern with icon, title, and description
- **Typography Scale**: Consistently applied across all pages

#### QA Tooling

- **Automated QA Script** (`scripts/qa-checklist.ts`):
  - Route accessibility verification
  - Component existence checks
  - TypeScript compilation validation
  - Automated reporting

- **Manual QA Checklist** (`QA_CHECKLIST.md`):
  - Page-by-page testing procedures
  - Keyboard shortcut testing
  - Dark mode verification
  - Mobile testing breakpoints
  - Accessibility quick checks

---

### Changed

- **Dashboard**: Now uses centralized demo data when API unavailable
- **Triage Page**: Now uses centralized demo data when API unavailable
- **Message Detail**: Now uses centralized demo data when API unavailable
- **Sidebar Navigation**: Items now properly typed with `IconName` type
- **Rule Creation Flow**: From Subscriptions now navigates to Rules page with pre-filled data
- **CommandPalette**: Email search results polished with staggered animations
- **URL Paths**: Standardized `/messages/[id]` format (previously `/message/[id]`)

---

### Fixed

- **Block Sender**: Used native `confirm()` - now uses premium Modal component
- **Delete Message**: Used native `confirm()` - now uses premium Modal component
- **URL Path Typo**: `/message/` corrected to `/messages/` for consistency
- **Memory Leak**: Bucket filter subscription pattern changed to `get()` to prevent leak
- **Missing ARIA Labels**: Added to Automations page quick action buttons
- **Missing ARIA Labels**: Added to Receipts page action buttons
- **Null Safety**: Added defensive null coalescing in receipts data loader
- **Icon Type Safety**: `NavItem` interfaces now use proper `IconName` typing

---

### Technical

- Exported `IconName` type from `Icon.svelte` for type-safe icon usage
- `NavItem` interfaces updated with proper `IconName` typing
- Defensive null coalescing (`??`) added to all data loaders
- Proper `onDestroy` cleanup for all event listeners
- Consistent error boundary patterns across pages

---

### Documentation

- `DESIGN_SYSTEM.md`: Comprehensive design system documentation
- `ACCESSIBILITY.md`: Full accessibility guidelines
- `QA_CHECKLIST.md`: Manual UAT procedures
- `DEPLOYMENT.md`: Deployment guide for the web app

---

## [1.0.0] - 2025-01-XX - Initial Release

### Added

#### Backend (Python/FastAPI)

- **Microsoft Graph Integration**:
  - OAuth 2.0 authentication via MSAL
  - Device code flow for CLI authentication
  - Full mailbox read/write access
  - Token caching and refresh

- **Classification System**:
  - Multi-signal orchestrator for email classification
  - 5 specialized signal detectors:
    - Domain Signal: Business domain routing
    - Automation Signal: Bot/automated email detection
    - Subscription Signal: Newsletter/subscription detection
    - Actionability Signal: Action-required detection
    - Receipt Signal: Invoice/receipt detection
  - Confidence scoring with explanation codes
  - Bucket assignment (Action, Storage, Overlay tags)

- **Rules Engine**:
  - Domain-based routing rules
  - Pattern matching rules
  - Priority ordering
  - Change set generation for batch operations

- **Services**:
  - Daily Brief generation with AI summaries
  - Email service for CRUD operations
  - Output formatter for CLI and API responses

- **Storage**:
  - SQLite database for local persistence
  - Inbox indexing for fast lookups
  - Rule and subscription storage

- **CLI Interface**:
  - Typer-based CLI with rich output
  - Authentication commands (login, logout, status)
  - Triage command for inbox processing
  - Brief command for daily summaries
  - Rules management (list, add, test)
  - Subscription review workflow

- **API Endpoints**:
  - RESTful FastAPI server
  - OpenAPI documentation at `/docs`
  - Brief, Triage, Rules, Subscriptions, Search, Groups endpoints
  - Proper error handling and validation

#### Frontend (SvelteKit)

- **Core Pages**:
  - Dashboard with widgets
  - Triage queue with bulk actions
  - Message detail with thread view
  - Rules management with modal
  - Subscriptions management
  - Search with filters
  - Groups/conversations view
  - Changelog with undo center
  - Bucket views

- **Component Library**:
  - UI primitives (Button, Badge, Card, Modal, etc.)
  - Layout components (AppShell, Sidebar, TopBar)
  - Feature components (EmailRow, RuleCard, etc.)
  - Error handling components
  - Loading states and skeletons

- **State Management**:
  - Svelte stores for all features
  - API client with retry logic
  - Cached API layer
  - Selection management

- **Authentication**:
  - MSAL.js integration
  - Auth guard for protected routes
  - Token refresh handling

- **Keyboard Shortcuts**:
  - Vim-style navigation (j/k)
  - Global navigation (`g` + key)
  - Action shortcuts
  - Command palette (`Cmd/Ctrl + K`)

- **Undo System**:
  - Multi-action undo support
  - Toast notifications for undo
  - Undo manager with timeout

---

### Bucket System

**Action Buckets (Overlay Tags)**:
- `ACTION_REQUIRED` - Needs explicit response
- `URGENT` - Time-sensitive, immediate attention
- `WAITING_ON` - Awaiting external response
- `DELEGATE` - Should be delegated
- `READ_LATER` - Non-urgent reading
- `FYI` - Informational only

**Storage Buckets**:
- `WORK_PRIMARY` - Work Primary emails
- `WORK_BRAND_A` - Work Brand A business
- `WORK_BRAND_B` - Lash Lounge business
- `WORK_BRAND_C` - Work Brand C business
- `SUBSCRIPTIONS_REVIEW` - Pending subscription review
- `SUBSCRIPTIONS_KEPT` - Approved subscriptions
- `AUTOMATIONS_LOW_PRIORITY` - Low-priority automated
- `AUTOMATIONS_NEEDS_REVIEW` - Automated needing review
- `RECEIPTS_INVOICES` - Receipts and invoices
- `REFERENCE` - Reference materials
- `ARCHIVE` - General archive

---

### Known Issues

- Graph API rate limiting can affect large mailbox sync
- Thread view may be slow for very long conversations (50+ messages)

---

[1.1.0]: https://github.com/yourusername/mysa-mail/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/yourusername/mysa-mail/releases/tag/v1.0.0
