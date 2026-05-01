# python-caldav for iCloud Reminders (VTODO) — Quirks & Reliability (April 2026)

> **Researcher:** web-puppy-2289fe
> **Companion file:** [`03-caldav-vs-eventkit.md`](./03-caldav-vs-eventkit.md) — already covers the broader CalDAV-vs-EventKit decision. **This file is the focused VTODO/Reminders deep-dive.**
> **Use case:** Read AND write Apple Reminders from a server-side Python service via iCloud CalDAV.

---

## TL;DR

✅ **It works.** `python-caldav` (PyPI: `caldav==3.2.0`) can list, create, update, complete, and delete iCloud Reminders as VTODO objects. iCloud's VTODO calendars are first-class CalDAV collections.

⚠️ **There IS a published warning from the maintainer (2017, updated 2021)** in issue #3 stating "it does not seem like it's possible to access [iCloud tasks] through the caldav interface." This statement is now **out of date** — Apple subsequently exposed Reminders calendars over CalDAV with `<C:supported-calendar-component-set><C:comp name="VTODO"/></C:supported-calendar-component-set>`, and the prior `03-caldav-vs-eventkit.md` confirms current empirical success. But the issue is still findable on Google and may mislead.

⚠️ **Round-trip fidelity is partial.** Plain text title, due date, completion, list assignment, priority, notes — all reliable. Sublists, tags (`#hashtag`), location-based geofence reminders, and image attachments use Apple-proprietary properties that don't round-trip cleanly.

---

## 1. Library status (April 2026)

| | |
|---|---|
| Package | `caldav` |
| Latest | **3.2.0** on PyPI |
| Repo | https://github.com/python-caldav/caldav (397★, active) |
| License | GPL-3.0 / Apache-2.0 dual |
| Listed servers | Apple iCloud, Google Calendar, Fastmail, Nextcloud, Radicale, DAViCal, Baikal — iCloud explicitly in **supported** list with documented quirks |
| Async API | Yes — `caldav.aio.get_async_davclient(...)` (used by current `03-` finding) |

---

## 2. The discoverability quirk

iCloud Reminders are stored on calendars whose `supported-calendar-component-set` includes `VTODO` instead of (or in addition to) `VEVENT`. To find Reminders calendars specifically:

```python
from caldav import DAVClient

with DAVClient(
    url="https://caldav.icloud.com",
    username="me@icloud.com",
    password=APP_SPECIFIC_PASSWORD,
) as client:
    principal = client.principal()
    todo_calendars = [
        c for c in principal.calendars()
        if "VTODO" in c.get_supported_components()
    ]
    todos = todo_calendars[0].todos()  # iCalendar VTODO objects
```

`.todos()` returns only incomplete tasks by default; pass `include_completed=True` to get the rest. This is the call pattern that the old issue #3 (2017/2021) said "doesn't work" — it now does.

---

## 3. What round-trips cleanly (write → Reminders.app shows it correctly)

| Field | iCalendar property | Reliable? |
|---|---|---|
| Title | `SUMMARY` | ✅ |
| Notes | `DESCRIPTION` | ✅ |
| Due date / time | `DUE` | ✅ |
| Start | `DTSTART` | ✅ |
| Completed flag | `STATUS:COMPLETED` + `COMPLETED` (timestamp) + `PERCENT-COMPLETE:100` | ✅ |
| Priority | `PRIORITY` (1–9, lower=higher) | ✅ — maps to Reminders' Low/Medium/High/None |
| List assignment | which calendar collection you write to | ✅ |
| Reminder time alert | `VALARM` with `TRIGGER` | ✅ for time-based alerts |
| URL | `URL` | ✅ |

---

## 4. Known quirks & partial-fidelity items

### From the python-caldav maintainer (issue #3, the canonical iCloud quirks list)

> **Source:** https://github.com/python-caldav/caldav/issues/3 (closed Mar 7, 2021, edited summary)

1. **App-specific password required.** Two-factor accounts (the default for years now) cannot use the iCloud password directly. Generate at https://account.apple.com → Sign-In and Security → App-Specific Passwords. iCloud password literal will give 401.
2. **Sharded hostnames.** After auth, the principal URL becomes `https://pXX-caldav.icloud.com/<numeric-uid>/...` where XX (e.g. `p64`, `p120`) is iCloud's regional shard. **Pass `https://caldav.icloud.com/` as the entry point** and let the library follow the redirect. Don't hardcode the shard.
3. **No journal entries (VJOURNAL) supported.** Not relevant for Reminders.
4. **No freebusy queries supported.**
5. **Recurring events are flaky** (test code for them is disabled in the project's iCloud test path). Recurring VTODOs (e.g. "every Monday") are similarly fragile — Reminders.app's repeat rules don't always match what python-caldav writes. **Test recurrence carefully** if your assistant generates recurring tasks.
6. **`object_by_uid` / `event_by_uid` fail on iCloud.** Look up tasks by listing the calendar and filtering, not by UID lookup. Same workaround applies to Google Calendar.
7. **Same-UID-on-two-calendars not allowed** by iCloud (the RFC is unclear, but iCloud rejects).
8. **One PROPFIND test fails / is skipped.** Cosmetic; doesn't affect normal use.
9. **Calendar URL sometimes appears in REPORT responses as if it were an event.** The library has a workaround; if you implement your own CalDAV parsing, watch for this.

### Apple-Reminders-specific iCalendar extensions (NOT in RFC 5545)

Re-stated from the prior research file `03-caldav-vs-eventkit.md` (already validated by this project):

| Reminders feature | How Apple stores it | python-caldav round-trip? |
|---|---|---|
| **Sublists / nested reminders** | `RELATED-TO` parent UID + `X-APPLE-SORT-ORDER` | Read: ✅. Write nested: 🟡 — works inconsistently; ordering rarely round-trips |
| **Tags (`#hashtag`)** | Custom Apple field (not standardized) | Read: ✅. Write: ❌ — tags written via CalDAV may not appear in Reminders.app |
| **Image attachments** | `ATTACH` with URL | List: ✅. Download binary: 🟡 — gated by Apple, may need extra auth |
| **Location-based / geofence reminders** | `GEO` + Apple custom extensions for radius/trigger | Geofence triggering only on Apple devices; you can write `GEO` but the reminder won't fire from CalDAV-only data |
| **Smart Lists / All / Today / Scheduled** | Client-side computed in Reminders.app | Not exposed via CalDAV at all — must compute server-side |
| **Flagged** | Apple-proprietary X- property | 🟡 — read works on recent iCloud; write may not stick |

---

## 5. Operational quirks (latency, redirects, sync tokens)

From `03-caldav-vs-eventkit.md` (cross-referenced and still accurate):

- **Redirects on all verbs.** iCloud aggressively redirects between `caldav.icloud.com` and shard hosts. Use an HTTP client that follows redirects on PROPFIND/REPORT/PUT, not just GET. python-caldav handles this; if you proxy, beware.
- **Sync token expiry ~7 days.** WebDAV-Sync `getctag`/`sync-token` becomes stale after ~7 days of inactivity → server returns 410 Gone → do a full resync. Code defensively.
- **No push from iCloud CalDAV.** No webhook / no SSE. If you want low-latency change detection, you're polling (recommend ≥ 5-minute interval to stay under rate limits).
- **Latency:** typically 100–500 ms per request; WAN-bound. Not viable for hot-path UI; great for scheduled sync workflows.
- **Rate limits are undocumented but real.** Empirically, sustained > ~1 req/sec per account starts seeing `503` and `429` responses. Polite polling: ≤ 1 req every 2–5 seconds per account.

---

## 6. Verdict for this project

For Mysa Mail's documented use case (server-side personal assistant that ingests email and creates tasks for the user):

✅ **Use python-caldav for iCloud Reminders.** It works for the 95% case (text + due + completion + priority + list).
🟡 **Don't promise sublists, tags, or geofence fidelity.** Document the limitation and mirror it in UI.
🟡 **Don't try to replicate Reminders.app's Smart Lists.** Compute "Today / Scheduled / Flagged" views server-side from raw VTODOs.
✅ **Always poll-and-cache.** No push; treat the iCloud calendar as eventually consistent with ~minute granularity.
✅ **Use `caldav.aio` async API** (matches FastAPI + DBOS step model already established in `03-` finding).

---

## 7. Sources & credibility

| Source | Tier | Currency | Notes |
|---|---|---|---|
| `python-caldav/caldav` GitHub repo + issue #3 | 1 (primary, maintainer commentary) | Issue updated 2021-03-08; repo active 2026 | Canonical list of iCloud quirks from the library author |
| `https://pypi.org/project/caldav/` | 1 (primary) | v3.2.0 | Latest release |
| Project's own prior research `03-caldav-vs-eventkit.md` | 1 (project-internal, empirically validated) | April 2026 | Confirms VTODO calendars ARE accessible despite issue #3's outdated phrasing |
| Apple iCloud documentation | 1 (vendor) | Implicit (Apple does not publish a CalDAV spec for iCloud) | iCloud's CalDAV is undocumented but conforms loosely to RFC 4791 |
| RFC 4791 (CalDAV) + RFC 5545 (iCalendar) | 1 (standards) | 2007/2009, stable | Authoritative for VTODO semantics |

**Conflicts noted:** Issue #3's 2021 statement that iCloud tasks "don't work" via CalDAV is contradicted by current empirical use (this project's `03-` finding and Reminders.app's continued use of CalDAV under the hood). Treat the issue text as historical context, not current guidance.
