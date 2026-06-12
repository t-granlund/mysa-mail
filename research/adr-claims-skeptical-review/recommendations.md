# Recommendations for ADR-001

## P0: Fix materially false/overbroad claims before approval

1. **Do not claim `@DBOS.scheduled` replaces launchd catch-up.**  
   Replace with: “DBOS DB-backed schedules (`create_schedule`/`apply_schedules`) can backfill missed runs when `automatic_backfill=True`; `@DBOS.scheduled` is deprecated and should not be used for catch-up-critical jobs.”

2. **Keep launchd for laptop-local mode.**  
   If the briefing is expected to run when Tyler opens a laptop after sleep, `launchd` remains the correct local scheduler. DBOS is appropriate for always-on hosted/server mode.

3. **Use DBOS dynamic schedules for production briefings.**  
   Implement briefing schedules with `DBOS.apply_schedules([... automatic_backfill=True, cron_timezone="America/Chicago" ...])`, not the decorator. Add tests for: process down over one/multiple slots, first-run with no `last_fired_at`, schedule replacement, timezone/DST, and backlog coalescing policy.

4. **Clarify launchd vs DBOS semantics.**  
   launchd wake behavior coalesces multiple missed intervals into **one** event on wake; DBOS backfill may enqueue **each** missed cron occurrence. Decide which behavior the briefing wants (probably “generate current briefing once,” not generate six stale briefings).

## P1: CalDAV Reminders scope control

5. **Change “fully replaces EventKit” to “sufficient for briefing-grade Reminders access.”**  
   Define supported fields: list, title, due date/time, completion, notes, priority. Explicitly exclude or degrade: tags, smart lists, geofences, attachments, recurrence, subtask order.

6. **Build a local empirical test harness against Tyler’s iCloud account.**  
   Required tests: list VTODO collections, read incomplete/completed todos, create/update/delete a test reminder, recurring reminder read, subtask read, tagged reminder read, rate-limit behavior with polite polling.

7. **Never fail silently on iCloud errors.**  
   Briefing should include a visible section status: “Reminders unavailable; last successful sync at …” Use cached data and partial-success output.

## P1: Web Push as notification layer, not replacement storage

8. **Reframe Web Push as an attention channel.**  
   Keep `/today` as the canonical briefing URL. Keep static HTML/iCloud export as fallback until push reliability is observed over at least 2–4 weeks.

9. **Add subscription health UX.**  
   Store `last_push_attempt_at`, `last_push_success_at`, `last_opened_from_push_at`, endpoint status, permission status when app opens, and show a banner if stale.

10. **For a single-user system, ignore install-funnel drop-off but test lifecycle churn.**  
    Test phone replacement, PWA uninstall/reinstall, iOS upgrade, Focus/DND, Notification Summary, permission revoke, and 404/410 endpoint expiration.

## Suggested ADR wording

> Server mode uses DBOS DB-backed schedules with `automatic_backfill=True` for durable catch-up after application downtime. This is not equivalent to macOS `launchd` wake semantics; local/laptop mode retains `launchd` to fire on wake. The briefing generation workflow is idempotent and coalesces stale missed slots into the latest useful briefing.

> CalDAV VTODO is used for briefing-grade Reminders access. It covers basic reminder fields but does not promise full Reminders.app/EventKit fidelity for tags, smart lists, geofences, attachments, or recurrence.

> Web Push is the primary notification channel for installed PWAs, while `/today` and static HTML export remain access/fallback channels. Push failures are surfaced with subscription health and last-success status.