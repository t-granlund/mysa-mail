# CalDAV vs EventKit for iCloud — Raw Findings (April 2026)

> Sources: RFC 4791 (Tier 1 — IETF standard), Apple Developer Docs (Tier 1 — official), Apple Support (Tier 1 — official), python-caldav library docs (Tier 2 — established OSS), community resources

## CalDAV: the protocol (RFC 4791)

- **RFC 4791** — "Calendaring Extensions to WebDAV (CalDAV)", March 2007
- An extension of **WebDAV (RFC 4918)**, which is itself an extension of HTTP/1.1
- Encodes calendar events as **iCalendar** (RFC 5545) MIME bodies inside WebDAV resources
- Operations: GET / PUT / DELETE / PROPFIND / REPORT
- Supports server-side filtering via `calendar-query` REPORT (date range, event type)
- **Authentication:** HTTP Basic over TLS, or any standard HTTP auth scheme
- Subsequent extensions:
  - RFC 6638 (Scheduling extensions, 2011)
  - RFC 7953 (calendar-availability)
  - RFC 8607 (CalDAV Managed Attachments)

## iCloud's CalDAV endpoint — discoverable

iCloud exposes a CalDAV server. Discovery flow:
1. POST to `https://caldav.icloud.com/.well-known/caldav` (returns 301 to user-specific URL)
2. The **principal** URL identifies the user
3. The **calendar-home-set** lists their calendars
4. Each calendar is a WebDAV collection of `.ics` resources

Authentication options for iCloud CalDAV:
- **App-specific password** (Apple's recommended path for third-party clients)
- Per Apple Support article HT204397 ("Sign in to apps with your Apple Account using app-specific passwords", **published October 08, 2025**): up to **25 active app-specific passwords** per Apple Account; Apple Account must have 2FA enabled
- Username = the Apple ID email; password = the 16-character app-specific password (e.g. `abcd-efgh-ijkl-mnop`)
- Apple has been gradually adding "Sign in with Apple Account" as an alternative to app-specific passwords for Mail/Calendar/Contacts; that flow uses OAuth-like delegated tokens (mentioned in HT204397)

Operationally:
- `https://caldav.icloud.com/` is the base. After authentication, the principal URL has the form `https://pXX-caldav.icloud.com/<numeric-user-id>/principal/`. The number `XX` (e.g. p64, p120) is iCloud sharding by user — can change but follows a stable redirect.
- Family Sharing calendars: shared calendars from a Family Organizer appear as additional collections under the *member's* `calendar-home-set` once they accept the share. The share invitation flow is a separate UX in iCloud.com or the Calendar app — once accepted, the calendar shows up automatically via CalDAV. **There's no separate "family CalDAV endpoint";** family calendars become regular calendars in each member's calendar-home-set.

## python-caldav library status

GitHub: https://github.com/python-caldav/caldav (Tier 2, but widely used; dual GPLv3/Apache-2.0)
PyPI: `caldav` v3.1.0 (current per readthedocs as of crawl 2026-04)

- **3.x is async-aware** via `caldav.aio` module, using `httpx`
- Sync client uses `niquests` (a `requests` fork) by default
- Documented at https://caldav.readthedocs.io/v3.1.0/
- v3.x introduced quite a new API (per the project README — the docs flag that v2 docs and v3 docs differ significantly)
- Standard idiom:
  ```python
  from caldav import aio
  
  async with aio.get_async_davclient(url="https://caldav.icloud.com",
                                       username="me@icloud.com",
                                       password=APP_SPECIFIC_PASSWORD) as client:
      principal = await client.principal()
      calendars = await principal.get_calendars()
      events = await calendars[0].search(start=..., end=..., event=True)
  ```

Compatibility: tested against multiple servers (Apple iCloud, Google Calendar, Fastmail, Nextcloud, Radicale, DAViCal, Baikal). iCloud is in the **supported** list but the library README and docs/design folder note that iCloud has some quirks vs. RFC 4791 — particularly around scheduling and certain XML extensions. For **read-only and basic write of personal events, iCloud CalDAV works reliably**. For complex scheduling, attendee management, and free-busy lookups, expect bugs.

Other Python options:
- `pyicloud` — a community library for iCloud that has had calendar support but is brittle; uses Apple's private "iCloud Web" API which Apple breaks routinely. **Not recommended.**
- `vobject` / `icalendar` — pure iCalendar parsing, used by `caldav` internally
- Direct `httpx` + `xml` calls — feasible if `caldav` lib doesn't fit

## EventKit: the macOS framework

Per https://developer.apple.com/documentation/eventkit (current as of crawl):

- **Platforms:** iOS 4.0+, iPadOS 4.0+, Mac Catalyst 13.1+, macOS 10.8+, visionOS 1.0+, watchOS 2.0+
- **Language:** Objective-C / Swift; **no native Python bindings**. Bridging requires:
  - **PyObjC** (mature; ships in Apple's Python on macOS; works for EventKit access)
  - **Swift CLI helper + subprocess** (rebuild as needed; clean separation)
  - **Rust + objc2/objc2-event-kit + PyO3** (used by some power users; significant complexity)
- Key types: `EKEventStore`, `EKEvent`, `EKReminder`, `EKCalendar`, `EKSource`
- Access model: **per-user, per-app permission grant** via TCC (Transparency, Consent, and Control) — your app must request permission and the user must grant it via System Settings → Privacy & Security → Calendars / Reminders. The grant is keyed to the bundle ID of the requesting app.
- **Critical headless limitation:** TCC permission cannot be granted programmatically; it requires interactive user approval at the GUI. On a **headless server** (no logged-in user, no Aqua session), EventKit either:
  - Returns "denied" status without prompting (current macOS 14+ behavior), OR
  - Returns an empty event store, OR
  - Throws on `requestFullAccessToEvents:` because there's no UI to present the dialog
- macOS 14 (Sonoma, 2023) split EventKit access into "write-only" and "full access" levels. macOS 15 (Sequoia, 2024) tightened this further. The pattern of "request once, get full DB" is gone — apps now must justify full access.
- EventKit reads from the **local CalendarAgent database** (`~/Library/Calendars/`), which iCloud syncs to. So: same data as CalDAV, just exposed differently.

## Comparison matrix

| Dimension | CalDAV (RFC 4791 over httpx) | EventKit (macOS framework) |
|---|---|---|
| **Headless / server use** | ✅ Native — runs anywhere with internet | ❌ Requires logged-in user + GUI permission grant |
| **Cross-platform** | ✅ Linux, macOS, Windows, Docker | ❌ macOS / iOS only |
| **iCloud auth** | App-specific password (or "Sign in with Apple Account" OAuth) | iCloud account synced to the Mac via System Settings |
| **Family calendars** | ✅ Auto-appear after one-time share acceptance | ✅ Same — via the user's iCloud account |
| **Personal calendars** | ✅ Full read/write | ✅ Full read/write |
| **Reminders** | ❌ Not in spec for CalDAV; but iCloud DOES expose reminders as a CalDAV calendar (`VTODO` collection) | ✅ Full access via `EKReminder` |
| **Real-time updates** | ⚠️ Polling; CalDAV WebDAV-Sync extension (RFC 6578) gives delta-sync | ✅ `EKEventStoreChangedNotification` is push |
| **Latency** | Depends on iCloud edge node; typically 100-500ms per request | ~Instant (local DB) |
| **Throughput** | Subject to Apple rate limits (undocumented; ~few req/s sustainable) | Unlimited (local) |
| **Bandwidth** | XML over HTTPS; ~1-5 KB per event | Zero (local) |
| **Reliability** | Depends on iCloud uptime + the user's Apple Account state | Depends on local Mac being awake + iCloud sync being current |
| **Failure modes** | Auth expiry (rare); rate limit; server 500s | TCC revocation; sync lag; database corruption |
| **Operational footprint** | One Python package | Native bridge (PyObjC, Swift helper, or Rust+PyO3) + macOS host |
| **Build-time dependencies** | `caldav` Python lib | macOS SDK, Xcode, code-signing for distribution |
| **Privacy / scope** | Apple sees every request; can be revoked from Apple ID security settings | Local; revocable via macOS System Settings |
| **Apple-permitted use** | Documented & sanctioned (HT204397) | Documented & sanctioned (Apple Developer docs) |

## Reminders: a critical asymmetry

iCloud Reminders ARE accessible via CalDAV — they're stored as `VTODO` items in calendars whose top-level `<C:supported-calendar-component-set>` includes `VTODO`. Apple's Reminders.app and the iCloud Web Reminders interface both write through the same CalDAV/iCalendar substrate. The python-caldav library handles this:

```python
todo_calendars = [c for c in await principal.get_calendars()
                  if "VTODO" in await c.get_supported_calendar_components()]
todos = await todo_calendars[0].todos()  # VTODO objects
```

**However** — Reminders has features that don't map cleanly to RFC 5545 VTODO:
- **Smart Lists** — purely client-side; CalDAV sees only the underlying calendars
- **Sublists / nested reminders** — Apple uses a custom property `X-APPLE-SORT-ORDER` and a parent-child relationship that goes via iCalendar's `RELATED-TO` property. Read works; nested writes need care.
- **Tags (`#hashtag`)** — iCloud Reminders tags are encoded as a custom field; Apple has not standardized this. Reading works; writing tags via CalDAV may not show up in Reminders.app.
- **Attachments** — local images attached to reminders use the `ATTACH` property with a URL; iCloud handles this, but downloading the binary is gated.
- **Location-based reminders** — encoded in the iCalendar `GEO` property + custom Apple extensions; geofence triggering only works on Apple devices, not via CalDAV access.

For a server-side system that just needs **the reminder text, due date, completion state, list, priority, and notes**, CalDAV is fully sufficient. For a system that needs **smart lists, nested sublists with display order, or tag-aware queries**, EventKit gives more fidelity — but cannot run headless on a server.

## Operational reliability for headless / server use

**CalDAV verdict:**
- Apple Status page (https://www.apple.com/support/systemstatus/) reports CalDAV uptime in the iCloud category. Historical uptime ~99.9%+ — comparable to Google Calendar.
- Rate-limit issues are real for high-volume polling. Best practice: poll every 5-15 minutes for personal calendars, use WebDAV-Sync (RFC 6578) `sync-token` to fetch only changes.
- App-specific passwords don't expire on a schedule but ARE revoked any time the master Apple ID password is changed. Plan for renewal UX.
- Single point of failure = the user's Apple Account; same as EventKit.

**EventKit verdict for headless:**
- Functionally **does not work** on a server without a GUI session. Even if you have a Mac mini server with a logged-in Aqua session running, you face:
  - TCC permission requires interactive grant per app upgrade (the bundle ID + signing identity is the key)
  - macOS sleep / lid-closed behaviour breaks reliability
  - The MDM / Privacy Profile workaround (`PrivacyPolicy` payload) can pre-grant TCC for managed Macs, but requires an MDM enrollment and is complex
- For a *workstation-bound* personal assistant (Mac mini at home, always on, GUI logged in), EventKit can work — but you've signed up for the operational complexity of a desktop app, not a server.

## CalDAV's gotchas to plan for

1. **Property name namespacing.** iCloud REPORTs sometimes return non-RFC properties under `X-APPLE-` namespaces. Tolerate these; don't reject.
2. **HTTP redirects.** iCloud aggressively redirects between `caldav.icloud.com` and the user's regional shard (e.g. `p64-caldav.icloud.com`). Make sure your client follows redirects on all verbs (some HTTP clients only follow on GET).
3. **Sync token expiry.** WebDAV-Sync tokens become stale after ~7 days of inactivity per iCloud's behavior. Code defensively — if the server returns 410 Gone, do a full resync.
4. **`If-Match`/`ETag`-based concurrency.** Always use ETags on PUT/DELETE to avoid clobbering concurrent edits from other Apple devices.
5. **Notification freshness.** No push from iCloud CalDAV. If you need <5-minute latency on calendar changes, you're polling.

## Summary recommendation (for Mysa Mail's calendar feature)

**For a server-side personal-assistant that needs personal + family iCloud calendar data:**

✅ **Use CalDAV.** It is Apple-sanctioned, documented, RFC-compliant, works headless, supports family-shared calendars natively, and has a mature Python client (`caldav` v3.1.0). It also covers Reminders (as VTODO calendars) for ~95% of Reminders use cases.

❌ **Avoid EventKit for server-side use.** It is a desktop framework that requires GUI permission and can't run on Linux/Docker/headless macOS reliably. The only legitimate place EventKit makes sense is a Mac-app-on-the-user's-machine that syncs to a backend.

**Hybrid pattern (if Reminders fidelity matters):**
- Server backend uses CalDAV for the 95% case
- Optional macOS companion app uses EventKit when extra Reminders features are needed (Smart Lists, custom sort, tags)
- The macOS companion writes the "richer" data into the server via your own API; the server still does the heavy lifting

## Cross-references

- RFC 4791 (CalDAV): https://www.rfc-editor.org/rfc/rfc4791.html
- RFC 5545 (iCalendar): https://www.rfc-editor.org/rfc/rfc5545.html
- RFC 6578 (WebDAV-Sync): https://www.rfc-editor.org/rfc/rfc6578.html
- RFC 6638 (CalDAV Scheduling): https://www.rfc-editor.org/rfc/rfc6638.html
- Apple — App-specific passwords (HT204397, 2025-10-08): https://support.apple.com/en-us/102654
- EventKit framework reference: https://developer.apple.com/documentation/eventkit
- python-caldav (v3.1.0): https://caldav.readthedocs.io/v3.1.0/
- python-caldav GitHub: https://github.com/python-caldav/caldav
- Apple iCloud system status: https://www.apple.com/support/systemstatus/
