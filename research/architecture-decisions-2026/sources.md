# Sources & Credibility Assessment

> Researcher: web-puppy-ecc28b · Crawl date: April 2026

## Tier 1 — Highest authority (official docs, IETF RFCs, primary repos)

| Source | URL | Used for | Currency | Notes |
|---|---|---|---|---|
| **DBOS Python docs** | https://docs.dbos.dev/python/programming-guide | Workflow patterns, SQLite system DB, scheduled API | Live (matches v2.19, Apr 2026) | Apache-2.0 OSS, official maintainer-controlled docs |
| **DBOS GitHub releases** | https://github.com/dbos-inc/dbos-transact-py/releases | Version history, deprecations, SQLite isolation level | Through v2.19.0 (Apr 2026) | GPG-signed releases; transparent changelogs |
| **DBOS configuration reference** | https://docs.dbos.dev/python/reference/configuration | `system_database_url`, `application_database_url`, `use_listen_notify`, all knobs | Live | Authoritative knob list |
| **DBOS scheduled-workflows tutorial** | https://docs.dbos.dev/python/tutorials/scheduled-workflows | New `apply_schedules` API, deprecated `@DBOS.scheduled` | Live | Explicit deprecation labelling |
| **DBOS step / workflow tutorials** | https://docs.dbos.dev/python/tutorials/{step,workflow}-tutorial | At-least-once semantics, idempotency, async limitations | Live | Workflow-guarantees section is the canonical idempotency contract |
| **PyO3 user guide** | https://pyo3.rs/v0.28.3/ | Build patterns, FFI surface, Python version matrix | Live (v0.28.3, Apr 2026) | David Hewitt-maintained; matches GitHub releases |
| **PyO3 GitHub releases** | https://github.com/PyO3/pyo3/releases | Version timeline, Python 3.14 support, breaking-change cadence | Through v0.28.3 (Apr 2026) | Soundness-fix transparency (0.28.0/0.28.1 yank documented) |
| **RFC 4791 (CalDAV)** | https://www.rfc-editor.org/rfc/rfc4791 | CalDAV protocol semantics | Stable since 2007 | IETF Standards Track |
| **RFC 5545 (iCalendar)** | https://www.rfc-editor.org/rfc/rfc5545 | VTODO, VEVENT, RRULE | Stable since 2009 | IETF Standards Track |
| **RFC 6578 (WebDAV-Sync)** | https://www.rfc-editor.org/rfc/rfc6578 | Delta-sync token semantics | Stable since 2012 | IETF Standards Track |
| **RFC 9457 (Problem Details)** | https://www.rfc-editor.org/rfc/rfc9457 | HTTP error contract | Published Jul 2023 (supersedes RFC 7807) | IETF Standards Track |
| **RFC 8594 (Sunset header)** | https://www.rfc-editor.org/rfc/rfc8594 | API deprecation header semantics | Published May 2019 | IETF Standards Track |
| **Apple — EventKit framework** | https://developer.apple.com/documentation/eventkit | EKEventStore, EKEvent, EKReminder, TCC permission model | Live (continuously updated) | Authoritative; matches macOS 14+ TCC behavior |
| **Apple Support — App-specific passwords** | https://support.apple.com/en-us/102654 | iCloud CalDAV auth contract; 25-password limit; 2FA requirement | Last updated 2025-10-08 | Apple-published policy doc |
| **FastAPI deployment concepts** | https://fastapi.tiangolo.com/deployment/concepts/ | Workers, lifespan, middleware, health checks | Live (v0.115+) | Sebastián Ramírez-maintained |
| **FastAPI exception handling** | https://fastapi.tiangolo.com/tutorial/handling-errors/ | Custom handlers, validation errors | Live | Pairs with RFC 9457 patterns |
| **HTTPX advanced transports** | https://www.python-httpx.org/advanced/transports/ | Pool, retry, timeout knobs | Live (v0.28+) | Encode-maintained |
| **Martin Fowler — Strangler Fig** | https://martinfowler.com/bliki/StranglerFigApplication.html | Canonical migration pattern | Updated 2024-08-22 | Industry-canonical; cited in every legacy-modernization article |

## Tier 2 — High authority (established libraries, recognized blogs)

| Source | URL | Used for | Currency | Notes |
|---|---|---|---|---|
| **python-caldav library** | https://github.com/python-caldav/caldav | iCloud CalDAV client implementation; quirks documented in design folder | v3.1.0 (current per ReadTheDocs) | Mature OSS; dual GPLv3/Apache-2.0; tested against iCloud |
| **python-caldav docs** | https://caldav.readthedocs.io/v3.1.0/ | API surface, async usage | v3.1.0 | Author flags doc QA in progress (AI-assisted) — note for users |
| **purgatory (circuit breaker)** | https://github.com/mardiros/purgatory | Async circuit-breaker implementation, alternatives list | Active 2024-2026 | Built for the Blacksmith microservice library; fully typed; in-memory + Redis backends |
| **tenacity** | https://github.com/jd/tenacity | Retry library | Active | Used by Airflow, Apache projects; canonical Python retry tool |
| **asgi-correlation-id** | https://github.com/snok/asgi-correlation-id | Request tracing middleware | Active | Snok-maintained; widely deployed |
| **prometheus-fastapi-instrumentator** | https://github.com/trallnag/prometheus-fastapi-instrumentator | Metrics middleware | Active | Most-recommended FastAPI metrics lib |
| **PyO3 articles list** | https://pyo3.rs/ | Production case studies (Pydantic V2, River, Vortexa, etc.) | Curated by maintainers | Tier 2 because individual articles are by various authors at varying credibility |
| **Discord engineering blog** | https://discord.com/blog/why-discord-is-switching-from-go-to-rust | Counter-direction case study (Go→Rust) | Feb 2020 | Detailed methodology; useful for technique even though direction is reversed |

## Tier 3 — Medium authority (community, supporting evidence)

| Source | URL | Used for | Currency | Notes |
|---|---|---|---|---|
| **Pydantic V2 / Rust article** | (linked from pyo3.rs) | Real-world production migration narrative | Feb 2023 | By Samuel Colvin (Pydantic author); strong primary-experience source but blog format |
| **"Making Python 100x faster" (Ohad Ravid)** | (linked from pyo3.rs) | Concrete benchmark | Mar 2023 | Personal blog; verifiable code |
| **"Incrementally porting a small Python project to Rust" (Davis Silverman)** | (linked from pyo3.rs) | Migration technique (incremental) | Apr 2021 | Personal blog; useful technique even though direction is opposite |

## Tier 4 — Used cautiously / for negative recommendation only

| Source | Notes |
|---|---|
| **`pyicloud` library** | Reverse-engineered Apple Web APIs; cited specifically as a path **NOT to take** for production due to frequent breakage and ToS grey area. |
| **AppleScript reference** | Still works (macOS 15) but Apple is in slow-deprecation drift. Cited as a viable bridge for Mac-companion apps, not server-side use. |

## Sources we tried but bounced off

| Source | What happened | Why it didn't matter |
|---|---|---|
| `datatracker.ietf.org` (RFC 4791) | Cloudflare challenge page | Used `rfc-editor.org` mirror instead — same canonical content |
| `caldav.readthedocs.io/en/latest/` | RTD version-not-found redirect | Used the v3.1.0 versioned URL instead |
| `icloud.com/.well-known/caldav` | 404 (the well-known URI is on `caldav.icloud.com`, not `icloud.com`) | Documented in raw-findings/03 |
| `apple.com/support/120694` | Different topic (DFU port, not Reminders) | Used HT204397 (102654) for the auth-method content instead |

## Cross-validation summary

For each major claim, we verified across ≥2 independent sources:

| Claim | Source A | Source B |
|---|---|---|
| DBOS supports SQLite as system DB | docs.dbos.dev configuration page | GitHub release 2.10.0 ("SQLite Isolation Level") |
| `@DBOS.scheduled` is deprecated | docs.dbos.dev scheduled-workflows page (explicit "Deprecated" header) | Release 2.13.0 ("Workflow Schedules" — new API) and 2.17.0 ("Fix Apply Schedules Signature") |
| iCloud supports CalDAV third-party access | Apple Support HT204397 | python-caldav library docs (which lists iCloud as supported) |
| CalDAV gives access to Reminders as VTODO | RFC 5545 §3.6.2 | python-caldav `todos()` method documentation |
| EventKit requires user TCC grant | Apple Developer EventKit docs | macOS 14 release notes / Apple privacy guide |
| PyO3 used by pydantic-core in production | pyo3.rs articles list | pydantic-core GitHub repo (`Cargo.toml` has `pyo3` dependency) |
| RFC 9457 supersedes RFC 7807 | RFC 9457 abstract | rfc-editor.org status table |

No major claim is sourced from a single point.
