# ADR-001: Absorb News-Household into Mysa Mail via Adapter-Assisted Python Subsumption

**Status:** Accepted — implementation started (P0/P1/P2 foundation partially landed)
**Date:** 2026-04-30
**Authors:** Tyler Granlund (driver), Solutions Architect 🏛️ (backend review), Experience Architect 🎨 (UX review)
**Tags:** absorption, briefing, pwa, dbos, caldav, deprecation

---

## Context and Problem Statement

Tyler operates two independent personal-intelligence systems:

1. **Mysa Mail** — Python/FastAPI email triage system (~25k LOC, 319 tests, DBOS durable workflows, CalDAV calendar integration, SvelteKit frontend, Microsoft Graph + AI features).
2. **News-Household** — Rust briefing generator (~2.5k LOC) producing static HTML files 3× daily via `launchd`, covering weather, news, calendar, reminders, NWA local, Walmart updates.

These systems share conceptual overlap (daily briefings, calendar awareness, actionable summaries) but no code or infrastructure. Maintaining two languages, two build systems, two scheduling mechanisms, and two delivery channels creates operational burden disproportionate to the value delivered.

The Rust system's EventKit FFI for calendar/reminders access is **unfinished** (stubs returning empty data). Its core value lies in the *content model* (8-section briefing with "why it matters" pattern) and the *scheduling resilience* (launchd catch-up on laptop wake), not the implementation.

## Decision Drivers

1. **Single-stack simplification** — eliminate Rust from the maintenance matrix
2. **Feature reuse** — Mysa Mail already has CalDAV, DBOS scheduling, AI summarization, and a web frontend
3. **Reliability** — DBOS is the preferred server-side scheduler, while launchd/local CLI remains important for laptop wake/login behavior
4. **Privacy** — CalDAV calendar/list allowlisting is more portable than EventKit, but Reminders parity must be proven against Tyler's real data
5. **Delivery** — PWA `/today` + Web Push is the preferred app/notification path, while static HTML export remains the durable iCloud/local fallback
6. **Evidence discipline** — prior research supports avoiding PyO3 and moving toward Python, but DBOS catch-up semantics, CalDAV VTODO compatibility, and Web Push reliability require proof gates before decommissioning Rust/launchd/static HTML

## Considered Options

| # | Option | Description |
|---|---|---|
| 1 | **Subsume (rewrite)** | Port to Python, merge as `mysa_mail/briefing/` module, drop Rust entirely |
| 2 | **Federate (microservice)** | Keep News-Household as Rust binary, Mysa Mail calls via local CLI/HTTP |
| 3 | **Embed (PyO3 FFI)** | Link Rust crate into Python via PyO3 bindings |
| 4 | **Adapter pattern** | `BriefingSource` protocol, multiple implementations including Rust |

### Evaluation Matrix (ATAM-lite)

| Option | Reliability | Simplicity | Privacy | Score |
|---|---|---|---|---|
| **1. Subsume** | 🟢 DBOS durability | 🟢 One stack | 🟢 Server-side filtering | **8.5/10** |
| 2. Federate | 🟡 Two failure domains | 🔴 Two stacks | 🟢 Local-first option | 4/10 |
| 3. Embed | 🔴 Build complexity | 🔴 Most complex | 🟢 In-process | 2/10 |
| 4. Adapter only | 🟡 N points of failure | 🟡 Verbose | 🟢 Per-source control | 6/10 |

## Decision Outcome

**Chosen final architecture: Option 1 (Subsume) with Option 4's internal architecture.** Rewrite all functionality in Python and use the `BriefingSource` protocol internally for extensibility.

**Chosen migration strategy: adapter-assisted / parallel validation.** Keep the Rust implementation as an oracle and/or temporary fallback while Python sources are rewritten and validated. Do not decommission Rust, launchd, or static HTML until the proof gates below pass.

### Target Module Structure

```
mysa_mail/briefing/
  __init__.py
  protocol.py          # BriefingSource ABC
  service.py           # BriefingService orchestrator
  sources/
    __init__.py
    weather.py          # Open-Meteo via httpx
    rss.py              # RSS/Atom via feedparser
    calendar.py         # CalDAV events (wraps caldav_client)
    reminders.py        # CalDAV VTODO (wraps caldav_client)
    email_intel.py      # Wraps existing brief_service.py
  renderer.py           # Jinja2 HTML + JSON output
  scheduler.py          # @DBOS.scheduled hook (3× daily)
```

### Dual-Mode Scheduling

| Mode | Scheduler | When it runs | Handles offline? |
|---|---|---|---|
| **Server mode** (prod/hosted) | `@DBOS.scheduled` | 3× daily (9 AM / 2 PM / 10 PM CT) | Expected, but must be validated for missed-run/backfill, coalescing, DST, and duplicate suppression |
| **Local mode** (dev/laptop) | OS-native (launchd on macOS) calling `mysa-mail briefing generate` | Same schedule | Yes — launchd fires on wake/login and remains first-class for local-only operation |

Both modes invoke the **same** `BriefingService.generate()` method; only the scheduler differs.

### Delivery

- **Canonical app surface:** authenticated PWA route `/today`; service worker pre-caches the latest briefing for offline glance.
- **Primary notification channel:** Web Push to installed PWA (iOS 16.4+, Android, desktop), with **no sensitive content in push payloads**.
- **Durable/local fallback:** `mysa-mail briefing export --format html --output ~/Library/Mobile\ Documents/...` writes static HTML to iCloud Drive (preserves News-Household's offline-friendly path).

### Privacy Model

- **Calendar/list allowlist** — stable CalDAV href/UID allowlists preferred; display-name allowlists acceptable for early single-user local mode. Work calendars excluded by default.
- **Reminders via CalDAV VTODO** — preferred for portable, briefing-grade read access, but not assumed to be full EventKit parity until validated against Tyler's actual iCloud Reminders.
- **Local-first constraints** — local `mysa-mail briefing generate/export` remains supported; AI summarization is opt-in per source; allowlist filtering happens before persistence/rendering; service-worker cache clears on logout/account removal.
- iCloud app-specific password stored as Tier-1 secret (secrets manager in prod, `.env` in dev only).

## Consequences

### ✅ Good
- Single language, single build, single CI pipeline
- Reuses DBOS durability for hosted/server-side scheduling
- Reuses CalDAV client for calendar events and, after validation, Reminders (VTODO)
- Reuses Anthropic/OpenAI integration for AI summarization of news
- SvelteKit `/today` route preserves the 8-section briefing layout
- Web Push notifies the phone without requiring iCloud Drive for the primary path
- 319 existing tests continue to pass; new sources get independent unit tests
- Privacy: calendar allowlist by name, configurable per-user

### ❌ Bad
- ~2-3 weeks engineering effort for the rewrite
- Loss of Rust's compile-time safety (mitigated by Pydantic + mypy + tests)
- Temporary dual-running complexity: Rust and Python paths must be diffed until parity gates pass
- Web Push on iOS requires PWA installed to Home Screen (not all users discover this)

### ➖ Neutral
- Open-Meteo called via httpx instead of reqwest — functionally identical
- RSS parsed by `feedparser` (Python) instead of `rss` (Rust) — same capability
- Handlebars templates replaced by Jinja2 — same expressiveness

## Migration Sequence

| Phase | Scope | Duration | Risk |
|---|---|---|---|
| **P0** | Define evidence/proof gates and golden-master parity harness. Rust remains oracle/fallback. | 1-2 days | ✅ Partially landed: `mysa_mail/briefing/parity.py` + tests |
| **P1** | Add `mysa_mail/briefing/` module: models + protocol + service shell. Unit tests. No UI. | 2-3 days | ✅ Landed: models, protocol, service + tests |
| **P2** | Port low-risk sources first: WeatherSource, RSSSource, renderer/static export. Diff against Rust output. | 3-4 days | ✅ Landed: WeatherSource, RSSSource, static renderer/export, CLI/API surfaces + tests; Rust fixture diffing still pending |
| **P3** | Add VTODO (Reminders) support to `caldav_client.py`; validate against real iCloud lists. Add stable calendar/list allowlists. | 2-4 days | 🟡 Parser/source scaffolding landed (`caldav_todo.py`, `RemindersBriefingSource`) with fixture tests; calendar source + CalDAV event loader seam landed; real iCloud credential/fetch validation still pending |
| **P4** | Wire `BriefingService` to `@DBOS.scheduled` for 3× daily and local CLI/launchd mode. Add `briefing_runs` table + idempotency key `briefing:{user}:{date}:{slot}`. | 3-4 days | 🟡 Local CLI, `briefing_runs` persistence, and 3× daily DBOS workflow hooks landed; production auth/source config still pending |
| **P5** | `/api/v1/briefing/today` endpoint + SvelteKit `/today` route. Web Push integration. | 3-4 days | 🟡 API JSON/HTML + `/latest` persisted endpoint and Svelte `/today` page landed; Web Push still pending |
| **P6** | Decommission News-Household. Remove launchd plists. Archive Rust repo. Diff-validate 7-30 days of parallel runs. | 1-2 days | Low — if proof gates pass |

**Total:** ~3-4 weeks with proof gates and parallel validation. Can be parallelized with FastAPI hardening PRs (see ADR-002 if/when written).

### Implementation Checkpoint — 2026-04-30

Landed in Mysa Mail:

- `mysa_mail/briefing/models.py` — typed briefing contracts with `schema_version` and `idempotency_key`
- `mysa_mail/briefing/protocol.py` — `BriefingSource` ABC
- `mysa_mail/briefing/service.py` — partial-failure-tolerant orchestrator
- `mysa_mail/briefing/sources/weather.py` — Open-Meteo source port
- `mysa_mail/briefing/sources/rss.py` — RSS/Atom source port using stdlib XML
- `mysa_mail/briefing/renderer.py` — dependency-free static HTML renderer
- `mysa_mail/briefing/export.py` — atomic archive + `Current.html` exporter with cleanup
- `mysa_mail/briefing/parity.py` — golden-master normalization/diff helper
- `mysa_mail/briefing/defaults.py` — Bella Vista defaults + default News-Household feed config + deterministic sample briefing
- `mysa_mail/cli/briefing.py` — `mysa-mail briefing generate/print/status`
- `mysa_mail/api/routes/briefing.py` — `/api/v1/briefing/today` JSON + `/api/v1/briefing/today.html`
- `mysa_mail/services/caldav_todo.py` — fixture-tested VTODO parser for briefing-grade Reminders
- `mysa_mail/briefing/sources/reminders.py` — injectable Reminders source grouping overdue/today/soon
- `mysa_mail/briefing/sources/calendar.py` — injectable Calendar source with allowlist filtering, today/tomorrow sections, and conflict detection
- `mysa_mail/briefing/sources/email_intel.py` — provider-neutral email-intelligence source seam for urgent/action/waiting/subscription review items
- `mysa_mail/briefing/loaders/email_graph.py` — Graph inbox + existing classifier adapter for live email-intel sections
- `mysa_mail/briefing/loaders/calendar_caldav.py` — existing CalDAV event API adapter for Calendar briefing sections
- `mysa_mail/storage/briefing_runs.py` + `BriefingRunDB` — persisted briefing payloads keyed by `briefing:{user}:{date}:{slot}`
- `mysa_mail/workflows/scheduled.py` — 3× daily DBOS briefing workflow hooks and testable generation helper
- API/CLI live email flags: `/api/v1/briefing/today?email=true` with Bearer token, and `mysa-mail briefing ... --email`
- API persisted fetch: `/api/v1/briefing/latest`
- Svelte `/today` page with latest→sample fallback, typed frontend endpoint, and sidebar navigation entry
- Sample briefing expanded to full 8-section News-Household-style structure
- Tests: +55 focused briefing/API/CLI/VTODO/calendar/email-intel/persistence tests, full suite now `374 passed, 17 skipped`; frontend targeted Prettier passed, full `npm run check` remains blocked by pre-existing app-shell/message type drift unrelated to `/today`


## Evidence vs Assumptions

| Statement | Status |
|---|---|
| News-Household EventKit calendar/reminder collectors are currently stubs/incomplete | Proven from Rust source |
| Mysa Mail currently supports CalDAV calendar events (`VEVENT`) | Proven from current service structure |
| Mysa Mail currently supports CalDAV Reminders (`VTODO`) | **Not proven** — must be implemented and tested |
| DBOS scheduled workflows can register cron-like jobs | Proven from current `workflows/scheduled.py` |
| DBOS missed-run/backfill semantics exactly match our briefing needs | **Assumption requiring validation** |
| Web Push can notify installed PWAs on modern iOS/macOS | Supported by research, but **requires Tyler-device test** |
| Web Push is durable content delivery | False — it is a notification channel only |
| Static HTML/iCloud export is still valuable for local-first resilience | True by product constraints |
| Python rewrite can match Rust output | **Assumption requiring golden-master parity harness** |

## Decommission Gates

Rust/launchd/static-HTML may be decommissioned only after:

1. Python Weather/RSS/rendered-output parity passes against Rust fixtures with no unapproved diffs.
2. CalDAV VTODO reads Tyler's real iCloud reminder lists correctly (overdue, due today, due soon, priority, completion, recurrence/shared-list behavior where relevant).
3. DBOS scheduled workflow behavior is validated for missed runs, duplicate suppression, timezone/DST, and manual replay.
4. Local `mysa-mail briefing generate/export` works via launchd on wake/login.
5. `/today` PWA auth/cache/logout behavior is tested; service-worker cache clears on logout/account removal.
6. Web Push reliability is tested on Tyler's actual iPhone/Mac setup, with non-sensitive push payloads only.
7. Static HTML export to iCloud Drive works as fallback.
8. Rollback is rehearsed.
9. Tyler approves intentional content/format differences after 7-30 days of parallel runs.

### What Can Be Deferred
- AI summarization of news items (use RSS descriptions initially)
- Apple Shortcuts notification trigger (Web Push replaces this)
- Deduplication / relevance scoring across runs (Phase 4+)
- NWA local news beyond RSS (web scraping, etc.)

## STRIDE Security Analysis

| Threat | Component | Risk | Mitigation |
|---|---|---|---|
| **Spoofing** | RSS feed sources | Medium | Pin feed URLs in config (not user-editable). Sanitize all HTML. Validate TLS. |
| **Spoofing** | CalDAV (iCloud) | Low | Store password in secrets manager. Apple enforces TLS. Scope to calendar+reminders only. |
| **Tampering** | Briefing output | Low | iCloud Drive fallback should checksum. Primary path (PWA) is server-rendered. |
| **Tampering** | Open-Meteo response | Low | Validate schema. Anomaly-detect extreme values. |
| **Repudiation** | Briefing runs | Medium | DBOS workflow persistence + `briefing_runs` table with status, duration, errors. |
| **Info Disclosure** | Calendar data | Medium | CalDAV allowlist (Personal+Family only). PWA requires auth. |
| **Info Disclosure** | iCloud password | **High** | Tier-1 secret. Encrypt at rest. Never log. Audit access. |
| **DoS** | Open-Meteo | Low | Cache 30 min. 3 calls/day << 10k limit. |
| **DoS** | RSS feeds | Low | 10s timeout per feed. Per-feed circuit breaker. Partial-success briefing. |
| **Elevation** | CLI command | Low | No privilege escalation; runs as local user. |

## Alignment Between Reviewers

| Question | Solutions Architect | Experience Architect | Aligned? |
|---|---|---|---|
| Mysa Mail becomes primary surface | ✅ | ✅ | ✅ |
| Briefing layout in `/today` | ✅ | ✅ | ✅ |
| 3× daily cadence preserved | ✅ via DBOS | ✅ via cron + Push | ✅ |
| Rust generator deprecated | ✅ | ✅ | ✅ |
| Static HTML deprecated | ✅ (with CLI fallback) | ✅ | ✅ |
| Web Push as primary delivery | ✅ | ✅ | ✅ |
| Dual-mode scheduling (server + laptop) | ✅ | (not addressed) | SA-only |

The reviews **converge** on Subsume + PWA + Web Push, with the SA adding dual-mode scheduling and the EA adding the IA-collapse + WCAG 2.2 floor as gating preconditions.

## Pre-Conditions (P0 — must land before or alongside P1)

These are not strictly part of the absorption but the architects flagged them as ship-blockers:

1. **Demo-mode trust fix** (EA A7) — silent fallback on empty-success creates trust/privacy risk. Demo mode must be deliberate, not automatic.
2. **JSON payload schema versioning** (SA A1.1) — `subscription_cards.payload` has no version column or migration story.
3. **Idempotency keys on Graph mutations** (SA A2.1) — retries currently aren't safe.
4. **Circuit breaker on Graph API** (SA A2.2) — cascading 30s hangs on outage.
5. **JWT validation on Bearer tokens** (SA A3.2) — backend doesn't verify token audience/signature.
6. **Token leak prevention in logs** (SA A3.1) — DEBUG logging may expose tokens.
7. **Generated TS types from OpenAPI** (EA A8) — kill the two-source-of-truth API contract drift.
8. **WCAG 2.2 baseline upgrade** (EA A3) — EU EAA regulatory floor as of June 2025.

## Research References

| # | Document | Key Finding |
|---|---|---|
| 1 | `research/architecture-decisions-2026/raw-findings/02-pyo3-production.md` | PyO3 unjustified for I/O-bound work — don't use FFI |
| 2 | `research/architecture-decisions-2026/raw-findings/03-caldav-vs-eventkit.md` | CalDAV replaces EventKit with zero platform lock-in |
| 3 | `research/architecture-decisions-2026/raw-findings/05-rust-to-python-migration.md` | <2500 LoC → big-bang rewrite with diff harness |
| 4 | `research/architecture-decisions-2026/raw-findings/06-reminders-alternatives.md` | CalDAV VTODO recommended for Reminders |
| 5 | `research/architecture-decisions-2026/raw-findings/07-dbos-scheduled-api.md` | `@DBOS.scheduled` is current API |
| 6 | `research/architecture-decisions-2026/raw-findings/08-web-push-ios-pwa.md` | Web Push works on iOS 16.4+ for installed PWAs |
| 7 | `research/architecture-decisions-2026/raw-findings/09-openmeteo-python.md` | Use httpx for Open-Meteo (SDK overkill) |
| 8 | `research/architecture-decisions-2026/raw-findings/10-caldav-icloud-vtodo.md` | python-caldav 3.2.0 reads/writes iCloud Reminders |
| 9 | `research/mysa-uxstrategy/recommendations.md` | EA's full UX recommendations |
| 10 | `research/mysa-uxstrategy/raw-findings/topic3-wcag22-manual.md` | WCAG 2.2 manual audit checklist |

## Open Questions

1. Service-principal auth for unattended cron-driven brief generation (currently each user's Bearer token drives the brief) — must be resolved before P3.
2. Where do RSS feed URLs live as config — `.env`, DB table, YAML file? (Suggest: DB table for runtime editability without redeploy.)
3. iCloud Reminders allowlist UX — does Tyler want all reminder lists or only specific ones?
4. PWA install funnel — how do we get Tyler (and any future user) to install to Home Screen for Web Push to work on iOS?
5. Briefing archive retention — News-Household keeps 90 days; what's the policy in Mysa?
