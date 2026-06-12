# Apple Reminders Access Alternatives — Raw Findings

> Sources: RFC 5545 (Tier 1 — IETF), Apple Developer docs (Tier 1), Apple Support (Tier 1), python-caldav library (Tier 2), Shortcuts.app docs (Tier 1), AppleScript reference (Tier 1)

## Recap: Reminders is part of EventKit + iCloud CalDAV

Apple Reminders shares storage with Calendar in two places:
1. **macOS local cache:** `~/Library/Reminders/` (in ~Sequoia+, may be elsewhere) backed by `RemindersAgent` and accessible via EventKit (`EKReminder`)
2. **iCloud server:** stored as iCalendar `VTODO` items inside calendars marked with `<C:supported-calendar-component-set><C:comp name="VTODO"/></C:supported-calendar-component-set>`. CalDAV (RFC 4791) accesses these directly.

This means **CalDAV IS a legitimate first-class path to iCloud Reminders**, not a workaround. But there are fidelity gaps detailed below.

## Option 1: iCloud CalDAV (`VTODO`) — **the recommended path for server-side**

Already covered in detail in `03-caldav-vs-eventkit.md`. Summary for Reminders specifically:

**What works well:**
- Reading all reminder lists (each list = one CalDAV calendar with VTODO support)
- Reading per-reminder fields:
  - `SUMMARY` → reminder title
  - `DESCRIPTION` → notes
  - `DUE` / `DTSTART` → due date / start date
  - `STATUS` (NEEDS-ACTION / IN-PROCESS / COMPLETED / CANCELLED) → completion state
  - `COMPLETED` → completion timestamp
  - `PRIORITY` (0-9, 1-3=high, 4-5=medium, 6-9=low) → flag/priority
  - `RRULE` → recurrence
  - `URL` → URL attached to a reminder
  - `GEO` → location coordinates (limited)
- Creating, updating, marking-complete (PUT with updated VTODO)
- Deleting

**What's lossy or missing:**
| Reminders feature | CalDAV mapping | Status |
|---|---|---|
| **Smart Lists** ("Today", "Scheduled", "Flagged") | None — purely UI-side aggregation in Reminders.app | Not accessible; replicate logic in your code |
| **Subtasks / nested reminders** | iCalendar `RELATED-TO;RELTYPE=PARENT` property | **Reads work; writes are inconsistent.** Apple Reminders.app doesn't always honor third-party-written `RELATED-TO` |
| **Tags (#hashtag)** | Apple uses `X-APPLE-STRUCTURED-LOCATION` and tag-related `X-APPLE-` properties; not standardized | Read may parse if you handle X- props; write is unsupported (won't show as tags in Reminders.app) |
| **Sort order within a list** | `X-APPLE-SORT-ORDER` (custom integer) | Honored on read; can be written |
| **Attachments (images, files)** | iCalendar `ATTACH` with URL | iCloud encodes attachments as opaque URLs; downloading the binary requires authenticated requests with private headers |
| **Location-based reminders (geofences)** | `GEO` coords + custom `X-APPLE-STRUCTURED-LOCATION` | Read possible; geofence triggering only works on Apple devices; you can't fire a geofenced alert from a server |
| **Time-based alarms (`VALARM`)** | Standard | Works fully |
| **Shared lists (with another iCloud user)** | Share-acceptance flow runs through iCloud Web / Reminders.app; once accepted, the shared list appears in CalDAV calendar-home-set | Works |
| **Family Reminders** | Same as shared lists | Works |
| **"Remind me at location" with custom locations** | `X-APPLE-STRUCTURED-LOCATION` | Read-only fidelity; write semantics undefined |
| **"Messages — When messaging X"** | Apple-private; not in CalDAV | Inaccessible |
| **Siri / NLP-created reminders** | They become normal VTODOs once stored | Once stored, fully visible via CalDAV |

**Verdict:** for ~90% of "I need to read and react to my reminders programmatically", CalDAV is sufficient. For the remaining 10% (Smart Lists, tags as first-class, location triggering, Messages reminders), you need a Mac-app companion.

## Option 2: AppleScript bridge (`tell application "Reminders"`)

Reminders.app exposes an extensive AppleScript dictionary. Example:

```applescript
tell application "Reminders"
    set output to ""
    repeat with theList in lists
        repeat with theReminder in (every reminder of theList whose completed is false)
            set output to output & (id of theReminder) & tab & ¬
                          (name of theReminder) & tab & ¬
                          (due date of theReminder as string) & linefeed
        end repeat
    end repeat
    return output
end tell
```

You invoke from Python via:

```python
import subprocess
result = subprocess.run(
    ["osascript", "-e", APPLESCRIPT_SOURCE],
    capture_output=True, text=True, check=True
)
parsed = parse_tabular(result.stdout)
```

Or use `appscript`/`py-applescript` (older Python AppleScript bridges; PyObjC is more modern).

**Pros:**
- Gives access to features missing in CalDAV (e.g. some tag info, lock status, completion side-effects that Reminders.app handles)
- Doesn't need extra credentials — uses the logged-in user's Reminders
- Fast (local IPC; sub-100ms)

**Cons:**
- **Requires a logged-in macOS Aqua session** — no Linux, no Docker, no headless
- Reminders.app must be running (or AppleScript will launch it)
- AppleScript triggers a TCC permission prompt the first time — same problem as EventKit on a server
- AppleScript's data types are non-trivial to serialize (you typically convert to tab-delimited text or JSON via `do shell script`)
- Apple has been quietly deprecating AppleScript for years; it still works in macOS 15 (Sequoia, 2024) but is not a strategic platform direction
- No async support — you're calling `osascript` as a subprocess

**When it makes sense:** a macOS desktop companion app for Mysa Mail that the user runs on their own Mac, *separate* from the headless server. AppleScript becomes a clean implementation choice for the desktop side. The desktop talks to the server via your normal API.

## Option 3: Shortcuts automation

Apple Shortcuts (formerly Workflow) is the modern, sanctioned automation surface across iOS / iPadOS / macOS. It has rich Reminders actions:
- Find Reminders (with filters)
- Add New Reminder
- Edit Reminder
- Mark as Completed
- Show in Reminders

You can drive Shortcuts from:
- **Inside Shortcuts.app** (manual or scheduled triggers)
- **`shortcuts run "name"` CLI on macOS** (added in macOS 12 Monterey, 2021)
- **Personal Automations** on iOS (location, time, app-launch triggers)

```bash
shortcuts run "Get Today's Reminders" | python3 -c "import sys, json; print(json.load(sys.stdin))"
```

**Pros:**
- Apple-blessed; less likely to be deprecated than AppleScript
- Cross-device (the same Shortcut runs on iPhone / iPad / Mac)
- Very expressive UI for non-developers
- Can integrate with HomeKit, CarPlay, etc. for ambient triggers
- Can return arbitrary data via "Get Contents of URL" / "Run Shell Script" actions

**Cons:**
- **Still requires a logged-in user** — can't run on a headless server
- The CLI (`shortcuts run`) needs Full Disk Access TCC grant; same UI-permission problem as EventKit
- Output marshaling is awkward (you build the JSON inside Shortcuts; not a clean syscall API)
- Personal Automations on iOS can't be run from a Mac
- Versioning a Shortcut is hard — they're stored as opaque files; not ideal for Git

**When it makes sense:** mobile-first ingestion. If a user creates a reminder on their iPhone and wants Mysa Mail to notice within seconds, a Shortcuts Personal Automation triggered "When a Reminder is added to list X → POST to https://api.mysamail.app/webhooks/reminder" gives near-real-time push, which CalDAV polling cannot match.

## Option 4: Direct EventKit FFI (already covered)

For completeness (full discussion in `03-caldav-vs-eventkit.md`):
- ✅ Highest fidelity to Apple Reminders semantics
- ✅ Push notifications (`EKEventStoreChangedNotification`) — instant updates
- ❌ Requires a logged-in macOS user
- ❌ Headless deployment infeasible

## Option 5: Reverse-engineered iCloud Web APIs (`pyicloud`-style)

Several open-source libraries reverse-engineer Apple's "iCloud Web" private endpoints (the backend of `icloud.com/reminders`):
- `pyicloud` (https://github.com/picklepete/pyicloud) — has reminders support
- `icloudpd` (related, photos-focused)
- Various forks

**Pros:**
- Headless-capable
- Can access some features beyond CalDAV (e.g. shared list metadata, some tag info)

**Cons:**
- ⚠️ **Not Apple-sanctioned.** Apple changes these endpoints without notice. Libraries break frequently.
- Authentication uses private session-cookie / 2FA-token flows that Apple has tightened repeatedly. Expect to manually solve 2FA challenges on each session refresh.
- Terms-of-service grey area; account-suspension risk for high-volume use
- Code quality of these libraries varies widely; security audit for credential handling is on you

**Recommendation:** **don't use this for production.** Use only if CalDAV is genuinely insufficient AND you accept ongoing maintenance burden. Even in personal projects, the upkeep eats more time than the alternative paths.

## Option 6: Native macOS companion app (longer-term)

If the project grows: build a tiny Swift/SwiftUI macOS menu-bar app whose entire job is "use EventKit, push changes to the Mysa Mail server, accept commands back." This is the architecture used by:
- **Things 3** (Cultured Code) — server sync via Things Cloud
- **Fantastical** (Flexibits) — uses EventKit on Mac, syncs via their cloud
- **OmniFocus** — same pattern

The companion app:
- Has TCC permission granted once on installation
- Runs as a normal user-space app (no daemon issues)
- Watches `EKEventStoreChangedNotification` for push updates
- Pushes deltas to the Mysa Mail backend over HTTPS
- Receives commands (e.g. "create reminder X") and writes back to EventKit

This is the **gold-standard pattern** for an Apple-ecosystem personal-assistant. Cost: a Swift codebase (~few hundred LoC for a thin sync layer), notarization & signing, App Store distribution if desired. Worth it if Reminders/Calendar fidelity becomes a core product feature.

## Decision matrix

| Option | Headless? | Real-time push? | Reminders fidelity | Maintenance cost | Apple-sanctioned? |
|---|---|---|---|---|---|
| **iCloud CalDAV (VTODO)** | ✅ | ❌ (poll) | High (~90%) | Low | ✅ |
| **AppleScript** | ❌ | ❌ | Medium-High | Medium | ⚠️ Deprecation drift |
| **Shortcuts CLI** | ❌ | ❌ (or via push from iOS Automation) | Medium | Medium | ✅ |
| **Direct EventKit FFI** | ❌ | ✅ | Highest | High | ✅ |
| **Reverse-engineered iCloud Web** | ✅ | ❌ | Medium | High (constant breakage) | ❌ |
| **macOS companion app** | n/a (server is headless; companion isn't) | ✅ | Highest | High one-time | ✅ |

## Recommended architecture for Mysa Mail (server + optional companion)

1. **Phase 1 (today, server-only):** Use python-caldav (v3.1.0) over iCloud CalDAV. Hit `caldav.icloud.com`, list calendars, filter to those supporting VTODO, read/write standard properties. Poll every 5-15 minutes; respect ETags to avoid clobbering. This covers personal + family reminders for ~90% of feature surface, all from a headless deployment.

2. **Phase 2 (if push latency matters):** Add an iOS Shortcuts Personal Automation: "When a reminder is added to <list> → Run Shortcut: POST {{Reminder ID}} to https://api.mysamail.app/webhooks/reminder". Mysa Mail's webhook handler then does an immediate CalDAV fetch for that ID. Latency drops from "next poll" to "few seconds."

3. **Phase 3 (if Reminders fidelity matters):** Build a tiny macOS companion app (Swift, ~200 LoC) that:
   - Uses EventKit to watch the local Reminders DB
   - Sends deltas to Mysa Mail
   - Accepts commands and writes back

4. **Phase 4 (if scale demands it):** Replace 1-3 with a single iOS/macOS native client that owns the reminders flow entirely; server becomes a synchronization backend. (This is when you've turned Mysa Mail into a real product.)

## Cross-references

- RFC 5545 (iCalendar, defines VTODO): https://www.rfc-editor.org/rfc/rfc5545.html
- RFC 4791 (CalDAV): https://www.rfc-editor.org/rfc/rfc4791.html
- EventKit framework: https://developer.apple.com/documentation/eventkit
- Apple Shortcuts user guide: https://support.apple.com/guide/shortcuts/welcome/ios
- Shortcuts CLI man page: `man shortcuts` on macOS 12+
- AppleScript Reminders dictionary: open Script Editor → File → Open Dictionary → Reminders
- python-caldav v3.1.0 (VTODO support): https://caldav.readthedocs.io/v3.1.0/
- pyicloud (use with caution): https://github.com/picklepete/pyicloud
- Apple — App-specific passwords (HT204397, 2025-10-08): https://support.apple.com/en-us/102654
