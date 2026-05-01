# Analysis: Evidence vs Assumption by Claim

## Claim 1: “DBOS as launchd replacement”

### Evidence

**EVIDENCE — DBOS dynamic schedules support backfill, including automatic backfill.**  
DBOS official scheduling docs state: “If a schedule was paused or your application was offline, you can backfill missed executions using `DBOS.backfill_schedule`” and “you can set `automatic_backfill=True` when creating a schedule so that missed executions are automatically backfilled whenever your application starts or a paused schedule is resumed.” Source: DBOS docs, Scheduling Workflows.

**EVIDENCE — `@DBOS.scheduled` is now documented as deprecated and is separate from DB-backed schedules.**  
The same DBOS page has a section titled “Decorator-Based Scheduling (Deprecated)” for `@DBOS.scheduled`. The backfill section is under DB-backed schedules (`create_schedule`, `apply_schedules`), not the deprecated decorator section.

**EVIDENCE — DBOS source confirms automatic backfill only for DB-backed schedules and only if `last_fired_at` exists.**  
In `dbos==2.19.0`, `_scheduler.py` dynamic scheduler loop checks:

```python
if schedule.get("automatic_backfill") and schedule.get("last_fired_at"):
    last_fired = datetime.fromisoformat(schedule["last_fired_at"])
    now = datetime.now(timezone.utc)
    if last_fired < now:
        backfill_schedule(sys_db, schedule_name, last_fired, now)
```

This means first-ever runs with no `last_fired_at` are not automatically backfilled from schedule creation time. Source: PyPI source tarball `dbos-2.19.0`.

**EVIDENCE — DBOS `backfill_schedule` skips already-created workflow executions by deterministic workflow ID.**  
Source code uses `workflow_id = f"sched-{schedule_name}-{next_time.isoformat()}"` and enqueues only if `sys_db.get_workflow_status(workflow_id)` is false. Docs also say “Already-executed times are automatically skipped.”

**EVIDENCE — DBOS `@DBOS.scheduled` decorator has no persistent missed-run scan/backfill.**  
`_scheduler_decorator.py` initializes `croniter(cron, datetime.now(timezone.utc))` at process start, waits until the next future execution, and enqueues with deterministic workflow ID. There is no persisted schedule row, `last_fired_at`, or backfill call in the decorator loop.

**EVIDENCE — launchd explicitly coalesces missed sleep intervals and fires on wake.**  
`launchd.plist(5)` says for both `StartInterval` and `StartCalendarInterval`: if the system is asleep, the job starts the next time the computer wakes; if multiple intervals transpire, those events are coalesced into one event upon wake. This is not “backfill every missed run”; it is wake coalescing.

**EVIDENCE — current project code uses `@DBOS.scheduled`.**  
`mysa_mail/workflows/scheduled.py` defines `rescore_subscription_engagement` and `generate_daily_briefs` with `@DBOS.scheduled(...)`. ADR-001 also references `@DBOS.scheduled` for briefing generation.

### Assumptions / inferences

**ASSUMPTION — DBOS on a closed laptop cannot fire until the machine wakes and the DBOS process is running.**  
This is architectural inference: an application-level scheduler cannot execute while its host OS is asleep/off unless an external always-on process runs elsewhere. DBOS docs describe backfill on application start/resume, not hardware wake.

**ASSUMPTION — there is a missed-run window for dynamic DBOS schedules if the process dies between the cron fire time and `last_fired_at` update.**  
Source shows `_ScheduleThread` enqueues then calls `update_last_fired_at`. If enqueue succeeds but `last_fired_at` update fails, future automatic backfill may re-check the interval, but deterministic workflow ID prevents duplicates. If enqueue fails before `last_fired_at`, backfill from previous `last_fired_at` should catch it later. This looks resilient, but exact transactional guarantees require deeper DBOS database inspection/testing.

**ASSUMPTION — decorator schedules can permanently miss executions during downtime.**  
This follows from source: the decorator initializes from `now` at startup and never scans the past. Verified by code structure, but not by running an integration test.

### Answer to research questions

- **Does DBOS support automatic backfill?** Yes, **for DB-backed schedules** (`create_schedule` / `apply_schedules`) with `automatic_backfill=True`; not for deprecated `@DBOS.scheduled` based on docs/source.
- **Exact mechanism?** It stores schedule rows with `last_fired_at`; when the dynamic scheduler sees an active schedule without a running thread, it calls `backfill_schedule(last_fired_at, now)`. Backfill enumerates cron times and enqueues missing deterministic workflow IDs.
- **Edge cases?** No `last_fired_at` means no automatic backfill; backlog may enqueue many runs if machine/server was down a long time; time zones depend on `cron_timezone`; schedule changes via `apply_schedules` may reset/replace schedule metadata and need testing.
- **Machine off / laptop closed?** DBOS cannot execute while the process/host is not running. It can catch up after start if dynamic schedules have `automatic_backfill=True`, but this is not the same as launchd starting a local job on wake.
- **Architectural mismatch?** Yes. launchd is a local OS scheduler; DBOS is an app/runtime scheduler requiring the app to be alive eventually. Hosted DBOS is good for always-on server mode; local laptop wake semantics still need launchd.
- **Process restarts?** Dynamic schedules can backfill after restart; decorator schedules likely miss downtime permanently.

## Claim 2: “CalDAV VTODO as EventKit Reminders replacement”

### Evidence

**EVIDENCE — VTODO is the standard iCalendar to-do component.**  
RFC 5545 defines `VTODO` as a component “that describe[s] a to-do” with properties including `SUMMARY`, `DESCRIPTION`, `DTSTART`, `DUE`, `COMPLETED`, `PRIORITY`, `STATUS`, `URL`, `RRULE`, `ATTACH`, `RELATED-TO`, and `VALARM`.

**EVIDENCE — CalDAV servers can advertise whether a collection supports VTODO.**  
RFC 4791 defines `CALDAV:supported-calendar-component-set` and gives an example containing `<C:comp name="VEVENT"/>` and `<C:comp name="VTODO"/>`. A client should discover VTODO-capable collections rather than assume every calendar supports tasks.

**EVIDENCE — python-caldav maintainers document iCloud support but also many iCloud quirks.**  
Issue #3 says basic event access and saving changes works, but Apple has not clearly/officially said iCloud supports CalDAV; iCloud has regression issues; app-specific passwords may be required; iCloud does not support freebusy; VTODO/task access was uncertain historically; recurring events tests were disabled; `object_by_uid`/`event_by_uid` fail; iCloud redirects to account-specific shard URLs; and some tests were skipped.

**EVIDENCE — recent community evidence says iCloud todos can be retrieved by changing the VTODO filter.**  
A 2022 comment in python-caldav issue #3 says setting the `todos()` filter to simply `CompFilter("VTODO")` allowed retrieval of todos from an iCloud account, avoiding a 500 error. This is real-world but not an official guarantee.

**EVIDENCE — Apple app-specific passwords are a documented requirement for third-party access when 2FA is enabled.**  
Apple support documentation linked by python-caldav says app-specific passwords are used to sign in to apps not provided by Apple.

**EVIDENCE — iCloud outages are publicly visible but not programmatically guaranteed to your app.**  
Apple maintains System Status pages, including iCloud services. If iCloud Calendar/Reminders has an outage or partial degradation, a briefing system using iCloud CalDAV can fail unless the app surfaces errors and uses cached/partial output.

### Assumptions / inferences

**ASSUMPTION — “90% fidelity” is a rough qualitative estimate, not a measured number.**  
No authoritative source found quantifying CalDAV VTODO vs EventKit Reminders fidelity as 90%. The gap can be described by features, not a verified percentage.

**ASSUMPTION — missing 10% probably does not block a read-only briefing system.**  
For a briefing, likely needed fields are list, title, due date/time, completion status, notes, priority. Missing advanced features (tags, smart lists, attachments, geofences, subtask ordering, Apple-specific flags) matter less unless the briefing promises exact Reminders.app parity.

**ASSUMPTION — iCloud may throttle VTODO similarly to VEVENT because both use CalDAV/WebDAV endpoints.**  
No authoritative evidence found that Apple rate-limits VTODO differently from VEVENT. Treat rate limits as undocumented and empirically test.

**ASSUMPTION — iCloud failure could be silent only if the app swallows exceptions.**  
CalDAV HTTP failures should be detectable. Silent failure is an implementation risk, not an inherent protocol requirement.

### Fidelity gap: what is in the “missing 10%”?

| Feature | Evidence status | Briefing impact |
|---|---|---|
| Basic title / due date / completion / notes / priority | Standards-supported by VTODO; project prior research says works | High value; likely sufficient |
| Reminder lists | CalDAV collections can represent lists; must discover VTODO collections | High value; likely sufficient with allowlist |
| Recurring reminders | python-caldav iCloud issue says recurring event tests disabled / flaky | Medium; recurring household tasks may be misrepresented |
| Tags / hashtags | Apple-specific; not standardized in RFC 5545 | Low–medium depending on user workflow |
| Smart Lists (“Today”, “Scheduled”, “Flagged”) | Client-side in Reminders; not standard VTODO collections | Medium; briefing must compute these itself |
| Subtasks / ordering | Possible via `RELATED-TO` and Apple extensions, but ordering is proprietary | Medium if household tasks use subtasks heavily |
| Geofence/location reminders | VTODO has `GEO`/`LOCATION`, but iOS geofence triggering is Apple client behavior | Low for briefing display; high if writing reminders |
| Attachments/images | `ATTACH` exists but iCloud auth/download behavior is uncertain | Low for briefings |

## Claim 3: “Web Push/PWA as iCloud HTML replacement”

### Evidence

**EVIDENCE — iOS/iPadOS support Web Push only for Home-Screen web apps.**  
WebKit says iOS/iPadOS 16.4 added Web Push for web apps added to the Home Screen. A web app can request permission only in response to direct user interaction. Notifications appear on Lock Screen, Notification Center, and paired Apple Watch. Uses APNs. No Apple Developer Program membership required; allow `*.push.apple.com`.

**EVIDENCE — Safari 18.4 added Declarative Web Push for iOS/iPadOS 18.4 Home-Screen web apps.**  
WebKit says Declarative Web Push is available on iOS/iPadOS 18.4 for web apps added to the Home Screen and can display push notifications without a Service Worker.

**EVIDENCE — developer reports show real-world reliability/confusion issues.**  
Apple Developer Forums search results include:
- “PWA PUSH NOTIFICATION ISSUES IOS 16.4+” — reports push works for a while then stops; Android works; iOS users do not receive pushes; 19 replies / 12k views.
- “PWA push notifications on iOS” — customers complain they do not receive notifications; developer saw feature disabled in experimental features on iOS 16.5.1.
- “PWA Web Push not arriving on iOS 18.0 - solved” — server response 201 and subscription succeeded, but no notification due to Do Not Disturb; demonstrates successful send does not equal user-visible alert.
- “Can I enable push notifications in an iOS app built from a web app URL using PWA Builder?” — Apple reply states PWA push is supported only when user granted permission and app added to Home Screen; remote web app inside native shell/WebView is not equivalent.

**EVIDENCE — Web Push is best-effort notification, not content storage.**  
The Push API sends messages to a service worker/declarative notification path; the durable content still needs to live at `/today`, in cache, or in storage. iCloud static HTML is a durable file-delivery mechanism; push is an attention mechanism.

### Assumptions / inferences

**ASSUMPTION — “30–50% home-screen install drop-off” is irrelevant for a single-user developer system.**  
For one motivated user, onboarding conversion metrics are mostly irrelevant. The relevant risk is whether the single user forgets/loses the install, changes phone, revokes permission, or stops receiving notifications without noticing.

**ASSUMPTION — iOS Web Push reliability in 2025–2026 is adequate for non-critical reminders but not guaranteed.**  
Apple has improved the platform, but public developer reports show enough issues that a briefing system should not rely on push as the only delivery path.

**ASSUMPTION — subscription churn can be detected server-side via 404/410 from push endpoints, but silent user-visible failure remains possible.**  
Standard web-push practice is to delete expired subscriptions on 404/410. However DND/Focus, Notification Summary, permission changes, and OS bugs can produce “sent but not seen” cases that server cannot fully detect.

### Answer to research questions

- **Actual iOS Web Push reliability in 2025–2026?** Official support is real; public developer evidence remains mixed. There is no authoritative public delivery SLA. Treat as best-effort.
- **30–50% drop-off for single user?** Mostly red herring. For Tyler alone, it is a one-time setup task, not funnel economics.
- **Silent subscription expiration?** Server should mark 404/410 dead and expose a health banner. But not all non-delivery is detectable; Focus/DND and user notification settings can hide alerts despite successful push send.
- **Better than open bookmark?** Push improves awareness if timely and visible. It does not replace bookmark/static HTML for access, history, offline reading, or guaranteed availability. For a single-user briefing, the best UX is push notification + stable `/today` bookmark + fallback export/last-success indicator.