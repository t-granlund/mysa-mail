# Mysa Mail Technical Launch Guide

_Last updated from `develop` after the DBOS briefing integration and quality-gate cleanup._

## Product Positioning

Mysa Mail is becoming a personal operations layer for email-heavy work. The app combines:

- inbox triage and decision support
- durable personal briefings
- calendar/todo integration seams
- approval workflows with persisted state
- undoable user actions and changelog history
- demo-mode review surfaces for local validation

The local visual launch guide is available in the web app at:

```txt
/launch
```

It is designed as an executive/product review page plus an architecture guide so Tyler can inspect what exists without spelunking through routes like some kind of cave raccoon.

## Current Validation Snapshot

Known passing gates from the latest cleanup pass:

```txt
Backend tests:          374 passed, 17 skipped
Frontend E2E smoke:     15 passed
Svelte check:           0 errors, 0 warnings
Frontend lint:          exits 0, 72 warnings remain
Repo-wide MyPy:         106 errors in 12 files remain
```

Scoped backend MyPy/Ruff now passes for the briefing slice and the latest typed cleanup files.

## Architecture Overview

### Experience Layer

Stack:

- SvelteKit
- app shell + sidebar navigation
- command palette
- keyboard contexts
- Playwright smoke tests
- demo-mode app review

Responsibilities:

- present inbox, triage, rules, groups, buckets, subscriptions, and launch guide surfaces
- support local product review without requiring live Microsoft credentials
- keep core app routes smoke-tested in Chromium

### API Layer

Stack:

- FastAPI
- typed dependency injection helpers
- route modules
- security headers
- rate limiting
- websocket events

Responsibilities:

- expose briefing, message, calendar, AI, websocket, and app-support routes
- keep integration boundaries explicit
- support staged type cleanup without pretending the whole repo is already perfect

### Workflow Layer

Stack:

- DBOS
- scheduled workflow modules
- approval expiry workflows

Responsibilities:

- persist workflow intent
- survive process restarts
- make scheduled personal briefings durable instead of “hope the process stayed alive” theater

### Service Layer

Stack:

- Microsoft Graph client seams
- CalDAV client/todo services
- provider adapters
- output formatting
- briefing service orchestration

Responsibilities:

- isolate external provider weirdness
- make product flows testable
- provide typed seams for API and workflow callers

## What Shipped Recently

Recent `develop` commits include:

- DBOS briefing and app stabilization integration
- scoped Ruff gate for the briefing slice
- scoped MyPy gate for briefing code
- frontend lint warning reduction from 90 to 72
- backend MyPy baseline reduction from 130 errors / 25 files to 106 errors / 12 files
- launch-grade local technical guide route at `/launch`

## Remaining Technical Debt

Largest repo-wide MyPy sources currently:

```txt
50 mysa_mail/api/routes/calendar.py
21 mysa_mail/models/group.py
18 mysa_mail/providers/apple.py
15 mysa_mail/models/email.py
```

Recommended order:

1. Clean model parsing errors in `models/email.py` and `models/group.py`.
2. Fix provider typing seams for Apple/Google where behavior is already clear.
3. Reconcile `api/routes/calendar.py` with the actual `CalendarService` contract.
4. Continue frontend lint burn-down while preserving useful XSS/a11y warnings.

## Review Instructions

From the repository root:

```bash
cd web
npm run dev -- --host 127.0.0.1
```

Then open:

```txt
http://127.0.0.1:5173/launch
```

Use `/launch` as the product/technical overview, then review core app routes:

```txt
/
/triage
/rules
/subscriptions
/groups
/search
/changelog
```

## Engineering Principles

- Keep files under 600 lines unless cohesion genuinely demands otherwise.
- Prefer small typed cleanup commits over heroic “fix everything” mudslides.
- Do not mute lint/type warnings unless the warning is demonstrably wrong.
- Split modules for cohesion, not line-count cosplay.
- DRY where it clarifies; YAGNI where abstraction smells like resume-driven development.
