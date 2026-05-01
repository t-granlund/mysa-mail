# Architecture Decisions Research — Mysa Mail (April 2026)

> **Researcher:** web-puppy-ecc28b
> **Project context:** Mysa Mail (FastAPI 0.115 + SQLAlchemy async + Python 3.11), mid-DBOS-migration, considering calendar/reminders integration and Rust subsystem absorption.
> **Crawl date:** April 2026

---

## TL;DR — Six findings that change the plan

### 1. **DBOS now supports SQLite as the system DB** (since v2.10, Jan 2026)

The `DBOS_MIGRATION_PLAN.md` §2.4 assumption that "DBOS still requires Postgres for its system DB" is **outdated**. DBOS 2.x defaults to SQLite if no connection string is provided, and `use_listen_notify=False` is required for SQLite (forces 1-second polling instead of `LISTEN/NOTIFY`). For dev, this means **no Docker Postgres needed**. For prod, Postgres is still preferred for lower notification latency.

**Also:** `@DBOS.scheduled` is now **deprecated** (since v2.13, Feb 2026). The new pattern is `DBOS.apply_schedules([...])` at startup, with runtime-managed schedules (pause/resume/backfill). The migration plan's Phase 5 should be updated to use the new API.

→ See [`raw-findings/01-dbos-python.md`](raw-findings/01-dbos-python.md)

### 2. **PyO3 is rock-solid but operationally heavy**

PyO3 0.28.3 (Apr 2026) is mature; powers pydantic-core, polars, cryptography, tokenizers, orjson, tiktoken, ruff. **15.6k stars, weekly releases.** But the operational cost (wheel matrix, multi-stage Docker builds, debugging across the FFI boundary) is justified only for hot loops and large data exchange. For Mysa Mail's I/O-bound calendar/email workloads, **subprocess to a Rust binary is operationally simpler** — or just rewrite in Python.

→ See [`raw-findings/02-pyo3-production.md`](raw-findings/02-pyo3-production.md)

### 3. **CalDAV fully replaces EventKit for headless server use**

Apple sanctions third-party CalDAV access via app-specific passwords (Apple Support HT204397, updated 2025-10-08). iCloud's CalDAV server (`caldav.icloud.com`) supports personal + family-shared calendars natively. python-caldav v3.1.0 has solid async support via `caldav.aio`. **EventKit is a dead-end for headless deployments** — TCC permission requires a logged-in macOS GUI session; you cannot grant it programmatically.

→ See [`raw-findings/03-caldav-vs-eventkit.md`](raw-findings/03-caldav-vs-eventkit.md)

### 4. **FastAPI hardening: 7 specific gaps Mysa Mail should close**

Circuit breakers (purgatory), tenacity retries with proper layering, **RFC 9457 problem-details** error contracts (published Jul 2023, supersedes RFC 7807), correlation-ID middleware, Prometheus metrics, DBOS Queue rate limits, and Sunset/Deprecation headers for v1→v2 transitions. Concrete code patterns in the analysis doc.

→ See [`raw-findings/04-fastapi-hardening.md`](raw-findings/04-fastapi-hardening.md)

### 5. **Rust → Python migration: big-bang with diff-validation, not strangler-fig**

The Strangler Fig pattern (Martin Fowler, updated Aug 2024) is gold-standard for big systems, but for a personal-scale Rust subsystem (<2000 LoC of meaningful logic), a **big-bang rewrite with rigorous output diffing** ships in a fraction of the time. Public case studies of Rust→Python absorption are scarce because companies don't broadcast deletions, but adjacent service-consolidation patterns apply directly.

→ See [`raw-findings/05-rust-to-python-migration.md`](raw-findings/05-rust-to-python-migration.md)

### 6. **For Apple Reminders on a headless server: CalDAV first, optional iOS Shortcuts webhook for push**

Reminders are exposed as `VTODO` items in iCloud CalDAV — read/write at ~90% fidelity. Smart Lists, hashtag-tags, and location triggers don't survive the round-trip. For real-time push (eliminating poll latency), wire an **iOS Personal Automation in Shortcuts** that POSTs to a Mysa Mail webhook on reminder creation. **Avoid `pyicloud`-style reverse-engineered APIs** — frequent breakage, ToS grey area.

→ See [`raw-findings/06-reminders-alternatives.md`](raw-findings/06-reminders-alternatives.md)

---

## Files in this research bundle

```
research/architecture-decisions-2026/
├── README.md                     ← you are here (executive summary)
├── analysis.md                   ← cross-cutting multi-dimensional analysis
├── recommendations.md            ← project-specific action items
├── sources.md                    ← all sources with credibility scoring
└── raw-findings/
    ├── 01-dbos-python.md         ← DBOS 2.19 patterns, SQLite system DB, scheduled-workflow API
    ├── 02-pyo3-production.md     ← PyO3 0.28.3, production users, op cost vs subprocess
    ├── 03-caldav-vs-eventkit.md  ← RFC 4791 + iCloud, family calendars, EventKit headless gap
    ├── 04-fastapi-hardening.md   ← Circuit breakers, RFC 9457, versioning, prod stack
    ├── 05-rust-to-python-migration.md  ← Strangler Fig, big-bang criteria, anti-patterns
    └── 06-reminders-alternatives.md   ← VTODO, AppleScript, Shortcuts, EventKit, companion app
```

---

## Verdict at a glance

| Topic | Verdict for Mysa Mail | Confidence |
|---|---|---|
| **DBOS Python patterns** | Continue migration; update plan to SQLite-system-DB-friendly + new `apply_schedules()` API | High — primary docs |
| **PyO3 production readiness** | Excellent technically, but **don't add it just to keep Rust** | High — extensive prod evidence |
| **CalDAV vs EventKit for iCloud** | **CalDAV** for the server; EventKit only inside an optional Mac companion app | High — RFC + Apple docs |
| **FastAPI hardening** | Add 7 specific patterns; existing code is 70% there | High — primary docs |
| **Rust → Python migration** | If Rust subsystem is <2000 LoC and I/O-bound: **big-bang rewrite with diff validation** | Medium — synthesized from adjacent canonical sources |
| **Apple Reminders** | **iCloud CalDAV (VTODO)** + optional iOS Shortcuts webhook for push | High — RFC + Apple sanctioning |

See `recommendations.md` for the prioritized action plan.
