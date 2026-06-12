# Skeptical Architecture Review: DBOS Scheduling, CalDAV VTODO, iOS Web Push

**Date:** 2026-04-30  
**Researcher:** web-puppy-cdf272  
**Project context:** Mysa Mail / ADR-001 proposes absorbing a local Rust `launchd`-scheduled briefing generator into Python/FastAPI + DBOS + CalDAV + PWA/Web Push.

## Bottom line

| Claim | Verdict | Why |
|---|---|---|
| **1. DBOS as launchd replacement** | **Partially false / overclaimed** | DBOS dynamic schedules (`create_schedule`/`apply_schedules`) support manual and automatic backfill, but deprecated `@DBOS.scheduled` does **not**. DBOS cannot run while the host machine is off/asleep; it backfills only when the DBOS app process starts/resumes. launchd is a local OS scheduler with wake coalescing semantics; DBOS is an application/runtime scheduler. |
| **2. CalDAV VTODO as EventKit Reminders replacement** | **Mostly viable for briefing reads, not full replacement** | VTODO is the standards-based to-do component and iCloud has real-world CalDAV support, but Apple does not publish a strong iCloud CalDAV contract. Maintainer evidence documents iCloud quirks, missing/freebusy, recurrence problems, object lookup failures, and uncertain task behavior. Missing Reminders fidelity (tags, smart lists, subtask order, geofences, attachments) usually does **not** block a read-only briefing, but it blocks “fully replaces EventKit.” |
| **3. Web Push/PWA as iCloud HTML replacement** | **Viable notification enhancement, weak replacement** | Apple supports Web Push for Home-Screen web apps and iOS 18.4 adds Declarative Web Push. Real-world developer reports still show non-delivery confusion, silent failures, DND/Focus issues, home-screen requirement friction, and debugging difficulty. For a single developer, “30–50% install drop-off” is mostly a red herring; the real question is whether push adds enough UX over a bookmark/static HTML fallback. |

## High-priority ADR corrections

1. Replace “DBOS `@DBOS.scheduled` provides missed-run backfill” with: **DBOS dynamic schedules support automatic backfill when `automatic_backfill=True`; deprecated decorator schedules do not appear to backfill.**
2. Keep **dual-mode scheduling**: hosted/server DBOS for always-on scheduling; local laptop mode should retain `launchd` if laptop wake semantics matter.
3. Replace “CalDAV VTODO fully replaces EventKit Reminders” with: **CalDAV VTODO is sufficient for basic reminder read/write fields; advanced Apple Reminders fidelity is partial and iCloud behavior is undocumented/quirky.**
4. Replace “Web Push replaces iCloud HTML” with: **Web Push is a notification layer; keep `/today` bookmark and/or static HTML export fallback with visible last-success status.**

## Evidence vs assumption discipline

- **EVIDENCE** = directly verified from official docs/specs/source code, project files, or named developer/forum reports.
- **ASSUMPTION** = inference from evidence, unverified empirical estimates, or architectural judgment not directly guaranteed by sources.

See `analysis.md` for the claim-by-claim evidence/assumption matrix and `sources.md` for source credibility.