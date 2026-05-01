# Sources and Credibility Assessment

## Tier 1: Official docs / standards / source code

1. **DBOS Docs — Scheduling Workflows**  
   URL: https://docs.dbos.dev/python/tutorials/scheduled-workflows  
   Tier: 1 (official vendor docs)  
   Currency: Page copyright 2026; fetched 2026-04-30.  
   Key evidence: DB-backed schedules are stored in database; `create_schedule`, `apply_schedules`; `backfill_schedule`; `automatic_backfill=True`; `@DBOS.scheduled` section is labeled deprecated.

2. **DBOS PyPI source tarball `dbos==2.19.0`**  
   URL: https://pypi.org/project/dbos/ and source distribution for 2.19.0  
   Tier: 1 (primary source code)  
   Currency: Latest version verified from PyPI JSON as 2.19.0 on 2026-04-30.  
   Key evidence: `_scheduler.py` dynamic schedule loop uses `automatic_backfill` only when `last_fired_at` exists; `backfill_schedule` enumerates cron times and skips existing deterministic workflow IDs; `_scheduler_decorator.py` does not backfill missed runs.

3. **Apple/Darwin `launchd.plist(5)` manpage mirror**  
   URL: https://www.manpagez.com/man/5/launchd.plist/  
   Tier: 1/2 (Apple/Darwin manpage mirrored; not current Apple developer docs but primary OS manpage text)  
   Currency: OSX 10.9-era page, but launchd wake coalescing behavior is longstanding; fetched 2026-04-30.  
   Key evidence: `StartInterval` and `StartCalendarInterval` start on wake if asleep and coalesce multiple missed intervals into one event.

4. **RFC 5545 — iCalendar**  
   URL: https://www.rfc-editor.org/rfc/rfc5545  
   Tier: 1 (IETF standard)  
   Currency: Stable standard, 2009.  
   Key evidence: Defines `VTODO` to-do component and its properties.

5. **RFC 4791 — CalDAV**  
   URL: https://www.rfc-editor.org/rfc/rfc4791  
   Tier: 1 (IETF standard)  
   Currency: Stable standard, 2007.  
   Key evidence: Defines `CALDAV:supported-calendar-component-set` for discovering collections that support `VEVENT`/`VTODO`.

6. **WebKit Blog — Web Push for Web Apps on iOS and iPadOS**  
   URL: https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/  
   Tier: 1 (Apple/WebKit official)  
   Date: 2023-02-16.  
   Key evidence: iOS/iPadOS 16.4 Web Push support for Home-Screen web apps; user interaction requirement; APNs; no Apple Developer Program needed; `*.push.apple.com`.

7. **WebKit Blog — WebKit Features in Safari 18.4**  
   URL: https://webkit.org/blog/16574/webkit-features-in-safari-18-4/  
   Tier: 1 (Apple/WebKit official)  
   Date: 2025-03-31.  
   Key evidence: Declarative Web Push available on iOS/iPadOS 18.4 for Home-Screen web apps.

8. **Project ADR and code**  
   Files: `docs/adr/ADR-001-absorb-news-household.md`, `mysa_mail/workflows/scheduled.py`  
   Tier: 1 (project primary source)  
   Currency: 2026-04-30.  
   Key evidence: ADR claims DBOS backfill replaces launchd; current code uses `@DBOS.scheduled`; ADR keeps dual-mode local launchd vs server DBOS table.

## Tier 2/3: Maintainer/community evidence

9. **python-caldav GitHub issue #3 — “iCloud not fully supported”**  
   URL: https://github.com/python-caldav/caldav/issues/3  
   Tier: 2/3 (maintainer comments + user reports; not Apple official)  
   Currency: Opened 2017; summary updated 2021; comments through 2025; fetched 2026-04-30.  
   Key evidence: Basic iCloud event access works; Apple has not officially documented strong CalDAV support; app-specific password, shard URL, no freebusy, recurrence failures, object lookup failures, VTODO uncertainty, 2022 user workaround retrieving iCloud todos with `CompFilter("VTODO")`.

10. **Apple Developer Forums search: Web Push / PWA iOS notifications**  
    URL: https://developer.apple.com/forums/search/?q=Web%20Push%20PWA%20iOS%20notifications  
    Tier: 3 (developer forum reports; includes at least one Apple reply in result snippet)  
    Currency: Results include 2023–2025 posts; fetched 2026-04-30.  
    Key evidence: Real-world reports of iOS PWA push non-delivery, “works then stops,” Focus/DND causing apparent non-delivery, requirement that PWA be installed to Home Screen.

## Bias / limitations

- DBOS docs naturally emphasize DBOS capabilities; source code was inspected to verify actual mechanism and edge cases.
- Apple/WebKit docs describe supported features, not delivery SLAs or failure rates.
- Developer forum reports are anecdotal and sometimes user-error/configuration issues, but they are valuable for reliability-risk discovery.
- No authoritative Apple documentation found for iCloud CalDAV VTODO rate limits or separate VTODO vs VEVENT throttling.
- No authoritative public dataset found quantifying iOS Web Push delivery failure rates in 2025–2026.