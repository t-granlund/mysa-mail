# v1.2.0 Remediation Status

> Living doc tracking the post-merge cleanup on `wip/v1.2.0-snapshot`.
> Last updated: this session.

---

## TL;DR

Somebody declared v1.2.0 "✅ Production Ready" in `PROJECT_STATUS.md`
while there were **869 TypeScript errors** and **35 backend test failures**.
This doc is the honest version.

| Metric                       | Start | Current | Delta  |
|------------------------------|------:|--------:|-------:|
| TypeScript errors (`tsc`)    |   349 |      94 | **-73%** |
| Backend tests passing        | 272   |     272 |   0    |
| Backend tests failing        |    12 |      12 |   0    |
| Backend test errors          |    23 |      23 |   0    |

*(TS "start" of 349 was already down from a reported 869 in an earlier pass.)*

---

## What was done this session

Five commits on top of `origin/wip/v1.2.0-snapshot`:

```
072a05a  chore: fix .gitignore — dedupe lib/ patterns + ignore generated artifacts
e6a9e05  wip(v1.2.0): snapshot of post-merge alignment fixes
fd0ffda  docs: add research notes and beads tracker metadata
f87164e  fix(web): align API client, cache utils, and StorageBucket with call sites
431bcb4  fix(web): add missing types, demo stubs, cache methods, ApiError
```

### Highlights

- **`.gitignore`**: a duplicate `lib/` rule under the Python section was
  silently overriding `!/web/src/lib/`, causing SvelteKit files to be hidden
  from git. One previously-ignored orphan (`stores/demoData.ts`) was deleted
  (unused; duplicated `api/demoData.ts`).
- **`api/client.ts`** was rewritten to match how it's actually used:
  axios-style `api.{get,post,put,patch,delete}` with `RequestConfig` (query
  params), functional `apiGet/apiPost/...` helpers, `ApiError` class with
  semantic getters, and `*WithDemoFallback` helpers that accept either a
  value or a thunk as the demo factory.
- **`StorageBucket`** type now matches the backend `StrEnum` values
  (`htt_brands`, `receipts_invoices`, …) — underscores, not hyphens.
  Hyphenated URL paths remain a route-layer presentation concern.
- **Missing types added**: `Rule`, `RuleInput`, `RuleTestResult`,
  `SubscriptionCard`/`Status`/`Action`/`Update`, `SearchQuery`,
  `SearchFacets`, `RequestOptions`, `ApiError`.
- **`utils/cache.ts`** grew an `apiCache`/`cacheKeys`/`cacheTTL` facade
  expected by `cachedApi.ts`, plus `apiCache.invalidate(prefix)` for
  write-through invalidation.
- **Demo-data stubs** added: `demoRules`, `demoSubscriptions`,
  `demoSubscriptionStats`, `demoGroups`. Intentionally minimal —
  demo mode will render empty states rather than crashing.

---

## What's still broken

### Frontend — 94 TS errors remaining

All of these have **one root cause**: endpoint modules were written against
a **Microsoft-Graph-shaped** message model (nested `from.emailAddress.address`,
camelCase `receivedDateTime`, `bodyPreview`, `conversationId`) while the
domain types use a **snake_case flat** model (`from: EmailAddress`,
`received_at`, `preview`, `thread_id`).

`types/api.ts` currently has BOTH forms as a survival strategy. That's a
DRY violation. **Picking one canonical shape and refactoring the call sites
is the real fix** — it's a separate, focused PR.

#### Recommended direction

Pick **snake_case flat** (matches backend Python models, Pydantic serialization,
and `StorageBucket` enum). Then:

1. Delete the camelCase aliases from `ClassifiedMessage`, `EmailAddress`.
2. In `api/client.ts`, add a response normalizer (one place) that converts
   `from: { emailAddress: { address, name } }` → `from: { email, name }`
   for responses from Graph-shaped endpoints.
3. Update the ~10 endpoint modules to consume the normalized shape.

Rough blast radius: 10 endpoint files + ~5 components that accessed
camelCase directly. Probably a half-day of focused work.

### Backend — 12 failed + 23 errors, all in two files

#### `tests/unit/test_caldav.py`

Tests describe an **aspirational CalDAV API that doesn't exist**:

- `CalDAVCalendar(id=..., owner=..., is_default=...)` — production uses
  `href=, name=, color=, ...`. No `id`, `owner`, or `is_default` fields.
- `CalDAVEvent(organizer_email=...)` — production uses `organizer: str`.
- `client.create_event(calendar_id=..., event=...)` — production's method
  takes separate `summary=, description=, ...` args.
- `client.discover_calendars()` — doesn't exist; actual method is
  `list_calendars()`.

The `beads` tracker shows issue `PHASE2-3: Fix test_caldav.py alignment`
as **✓ closed**, but the tests have never passed. They were likely
generated from a design doc and the issue was closed on "file exists"
rather than "tests pass".

#### `tests/unit/test_ai.py`

Same pattern. Tests patch `mysa_mail.ai.summarize._call_ai` and
`AIReplyService._call_ai` — neither exists. Production code has inline
`httpx.AsyncClient(...)` blocks in each function (a legitimate DRY
violation — extracting `_call_ai` would be a real refactor win).

Tests construct `ReplyContext(message_id=..., subject=..., sender_name=...,
sender_email=..., body=...)` but the dataclass takes an `email: EmailMessage`
object. The WIP snapshot *did* add `ReplyContext.from_email_data(...)`
classmethod with this exact signature — but the tests call the constructor,
not the classmethod.

Issue `PHASE2-4: Fix test_ai.py alignment` is also closed in `beads`.

#### Recommended direction

Two legitimate paths. I'd lean toward **A** because the tests describe a
cleaner API:

- **A. Refactor production to match tests (~2 hours)**
  - Extract `_call_ai(prompt, response_schema)` helpers in
    `mysa_mail/ai/{reply_service,summarize}.py` — removes ~3× duplication
    of the `httpx.AsyncClient` + Anthropic auth block.
  - Flatten `ReplyContext` to `(message_id, subject, sender_name,
    sender_email, body, thread_messages)` — simpler, test-friendly.
  - Add a cleaner wrapper around CalDAVClient: `id` for calendars (use
    href as the id), `owner`/`is_default` fields, `calendar_id` on
    create/get/delete methods. Keep the raw CalDAV methods for internals.

- **B. Rewrite tests against current production (~1 hour)**
  - Faster, but sacrifices test quality. The tests as-written are
    objectively better API descriptions.

---

## The `beads` tracker is lying

`bd list --status all` shows 13 issues, **all closed (✓)**. At least two
are demonstrably not done (PHASE2-3 caldav, PHASE2-4 ai). Recommend:

- Reopen PHASE2-3 and PHASE2-4.
- Add a new P1: `v1.2.0-normalize-message-shape` tracking the 94 TS errors.
- Adopt a "closed means CI is green for this change" rule going forward.

---

## Also: `PROJECT_STATUS.md` lies

It claims "✅ Production Ready" and "✅ Complete" next to every feature.
At minimum:

- Don't ship v1.2.0 with 94 TS errors and 35 backend test failures.
- Add a "Known Broken" section with the contents of this doc.
- Don't close `bd` issues before the tests pass.

---

## Untracked runtime files we ignored

Added to `.gitignore` this session:

- `openapi.json` (FastAPI serves it from `/openapi.json`; regenerable)
- `.beads/daemon.lock`, `.beads/daemon.pid`, `.beads/daemon.log`,
  `.beads/.local_version`, `.beads/last-touched`, `.beads/bd.sock`,
  `.beads/*.db-shm`, `.beads/*.db-wal`

Committed (they're the durable state of the tracker):

- `.beads/metadata.json`
- `.beads/issues.jsonl` (was already tracked — we just noticed it had
  content when the gitignore bug was fixed)
