# v1.2.0 Remediation Status

> Living doc tracking the post-merge cleanup on `wip/v1.2.0-snapshot`.
> Last updated: this session.

---

## TL;DR

Somebody declared v1.2.0 "✅ Production Ready" in `PROJECT_STATUS.md`
while there were **349+ TypeScript errors** and **35 backend test failures**.
We fixed them all.

| Metric                       | Start | Current | Delta        |
|------------------------------|------:|--------:|-------------:|
| TypeScript errors (`tsc`)    |   349 |       0 | **-100%** ✅ |
| Backend tests passing        |   272 |     294 | **+22** ✅   |
| Backend tests failing        |    12 |       0 | **-100%** ✅ |
| Backend test errors          |    23 |       0 | **-100%** ✅ |

---

## Commit log (8 commits on top of origin)

```
072a05a  chore: fix .gitignore — dedupe lib/ patterns + ignore generated artifacts
e6a9e05  wip(v1.2.0): snapshot of post-merge alignment fixes
fd0ffda  docs: add research notes and beads tracker metadata
f87164e  fix(web): align API client, cache utils, and StorageBucket with call sites
431bcb4  fix(web): add missing types, demo stubs, cache methods, ApiError
e5729eb  docs: add REMEDIATION.md — honest status of v1.2.0 cleanup
398d0d3  fix(web): resolve all 94 TS errors — zero-error build
bce6e86  fix(backend): resolve all 35 test failures — 294 pass, 0 fail, 0 error
```

---

## What was fixed

### Frontend — 349 → 0 TypeScript errors

**Root cause**: endpoint modules were written against a **Microsoft-Graph-shaped**
message model (nested `from.emailAddress.address`, camelCase `receivedDateTime`,
`bodyPreview`, `conversationId`) while the domain types use a **snake_case flat**
model (`from: EmailAddress`, `received_at`, `preview`, `thread_id`).

**Resolution**: Normalized to snake_case flat everywhere.

Key changes in `398d0d3`:

- **Message shape**: `from.emailAddress.address` → `from.email`,
  `bodyPreview` → `preview`, `receivedDateTime` → `received_at`
- **`MessageClassification` type** added (bucket, overlayTags, confidence, reasons)
  replacing `classification?: any`
- **Demo data**: aligned `DailyBriefData`, `demoUnreadCounts`,
  `demoWeeklySummary` shapes to match real types
- **Toast store**: replaced circular re-export stub with real implementation
- **Keyboard shortcuts**: replaced empty stub with real module (shortcuts list,
  `parseKeyString`, `isKeySequence`, `ShortcutDefinition`)
- **Calendar**: `start`/`end` Date objects → `start_time`/`end_time` ISO strings
- **Triage**: added `messageId` to `TriageDecision`/`TriageResult`, fixed
  changelog entry shapes
- **Groups**: `participants` (string[]) instead of `members` (object[])
- **Stores barrel**: removed non-existent re-exports, aligned with actual exports
- **Retry API**: return type `T|null` (match underlying client) not `T|undefined`

### Backend — 35 failures/errors → 0

**Root cause**: tests were written against an aspirational API shape that
diverged from production code.

Key changes in `bce6e86`:

- **test_ai.py**: use `ReplyContext.from_email_data()` factory instead of
  wrong constructor; test against real prod code (no-API-key demo mode)
  instead of patching nonexistent `_call_ai()`
- **test_caldav.py**: aligned with real `CalDAVClient(username, password,
  base_url)` signature, `CalDAVCalendar(href, name)` fields, `organizer`
  (not `organizer_email`), `to_dict()` (not `to_ics()`); patch
  `_ensure_discovered` for client methods requiring discovery
- **reply_service.py**: added missing `from datetime import UTC, datetime`
  import — `NameError` in `from_email_data()` factory
- **test_microsoft_oauth.py**: wrap `AuthService()` in try/except in
  fixtures so missing Azure creds → SKIP not ERROR

---

## What's still to do

### Code quality (not blockers, but tech debt)

1. **`mysa_mail/ai/summarize.py`** has 3× duplicated `httpx.AsyncClient` +
   Anthropic auth blocks. Extracting a shared `_call_ai(prompt, schema)`
   helper would be a DRY win (~30 min).

2. **`web/src/lib/types/api.ts`** still has a few `@deprecated` camelCase
   aliases on `CalendarEvent`/`Calendar` for backward compat during the
   transition. These can be removed once all Svelte components that might
   import them are audited.

3. **Integration tests** (`test_microsoft_oauth.py`) are now properly
   SKIP'd when Azure creds aren't configured. They should be moved to a
   separate `integration/` marker that's opt-in in CI.

### Process improvements

4. **Reopen lying `beads` issues**: PHASE2-3 (caldav) and PHASE2-4 (ai)
   were marked ✓ closed but tests never passed. Now they DO pass — but
   the old closure was dishonest. Consider reopening + re-closing with
   a passing CI run.

5. **Update `PROJECT_STATUS.md`**: remove "✅ Production Ready" claims
   that were made while 349+ TS errors existed. Add a "Known Tech Debt"
   section.

6. **Adopt "closed = CI green" rule**: no `bd` issue should be closed
   until the related tests pass.

---

## Untracked runtime files we added to `.gitignore`

- `openapi.json` (FastAPI serves it; regenerable)
- `.beads/daemon.lock`, `.beads/daemon.pid`, `.beads/daemon.log`,
  `.beads/.local_version`, `.beads/last-touched`, `.beads/bd.sock`,
  `.beads/*.db-shm`, `.beads/*.db-wal`
