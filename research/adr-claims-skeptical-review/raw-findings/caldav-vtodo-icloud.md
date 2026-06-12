# Raw findings: CalDAV VTODO and iCloud Reminders

## Standards

### RFC 5545 iCalendar

Source: https://www.rfc-editor.org/rfc/rfc5545

- `VTODO` is the to-do calendar component.
- VTODO properties include `DTSTAMP`, `UID`, `CLASS`, `COMPLETED`, `CREATED`, `DESCRIPTION`, `DTSTART`, `GEO`, `LAST-MODIFIED`, `LOCATION`, `ORGANIZER`, `PERCENT-COMPLETE`, `PRIORITY`, `RECURRENCE-ID`, `SEQUENCE`, `STATUS`, `SUMMARY`, `URL`, `RRULE`, `DUE`, `DURATION`, `ATTACH`, `ATTENDEE`, `CATEGORIES`, `COMMENT`, `CONTACT`, `EXDATE`, `RELATED-TO`, `RDATE`, custom `x-prop`/`iana-prop`, and `VALARM`.
- A VTODO represents an action item or assignment.

### RFC 4791 CalDAV

Source: https://www.rfc-editor.org/rfc/rfc4791

- CalDAV collection property `CALDAV:supported-calendar-component-set` specifies what component types a collection accepts.
- Example contains both `<C:comp name="VEVENT"/>` and `<C:comp name="VTODO"/>`.
- Clients should discover VTODO-supporting collections rather than assume all collections accept VTODO.

## python-caldav / iCloud maintainer evidence

Source: https://github.com/python-caldav/caldav/issues/3

Maintainer summary, updated 2021-03-08:

- Library can be used for basic access into events on calendars in iCloud and to save changes.
- Maintainer states Apple has never clearly/officially said they support CalDAV in iCloud.
- iCloud uses some variant of Apple CalendarServer; maintainer warns about regression issues and limited future work.
- App-specific passwords may be required.
- iCloud does not support freebusy requests.
- Maintainer historically wrote that iCloud has a “task” system but it did not seem possible to access through CalDAV, asking users to try `.objects()` rather than `.todos()`.
- Recurring event tests were disabled; recurring support was problematic.
- iCloud uses sharded URLs such as `https://p12-caldav.icloud.com/...`; recommended entry point is `https://caldav.icloud.com/` and library discovery handles the rest.
- `object_by_uid` / `event_by_uid` fail on iCloud.
- Calendar URL sometimes appears in event-list responses and must be filtered out.

Later issue comments:

- 2022 user report: changing `todos()` filter to simple `CompFilter("VTODO")` allowed retrieval of todos from iCloud; otherwise a 500 error occurred.
- 2025 references mention iCloud tests passing in a related fork/commits, but this is not Apple official documentation.

## Evidence gaps

- No Apple official iCloud CalDAV VTODO API contract found.
- No Apple official VTODO vs VEVENT rate-limit documentation found.
- No production SLA for iCloud CalDAV found.
- No authoritative measured “90% fidelity” source found.

## Project relevance

For a read-only or mostly read-only briefing, the required field set is much smaller than full EventKit/Reminders.app fidelity. However, claiming “fully replaces EventKit” is too broad unless the product explicitly excludes Apple-specific Reminders features.