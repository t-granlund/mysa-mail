# Integration Status — Develop

_Last updated by `code-puppy-5c1b53` after merging `dbos-migration/phase-1` into `develop`._

## Branch state

- Integration branch: `develop`
- Remote: `origin/develop`
- Merge commit: `a784c28 merge: integrate DBOS briefing and app stabilization`
- Working tree after validation: clean
- `main` was **not** updated. Use `develop` for integrated testing first.

## Validated gates

These passed on `develop` after the merge:

```bash
poetry run pytest -q
# 374 passed, 17 skipped

cd web
npm run check
# svelte-check found 0 errors and 0 warnings

npm run build
# passed

npm run lint
# passed with 0 errors, 72 warnings

npm run test:e2e
# 14 passed
```

## Known caveats

### Frontend lint warnings remain

`npm run lint` exits successfully, but reports 72 warnings. Most are legacy/cleanup items:

- `any` usage
- unused imports/variables
- `{@html}` XSS warnings where sanitized HTML rendering needs explicit review
- DOM globals flagged by ESLint config, e.g. `RequestInit`, `ScrollBehavior`, `EventListener`
- a few unused `svelte-ignore` comments

### Backend Ruff is scoped, not repo-wide yet

`poetry run ruff check .` still reports repo-wide legacy debt. Do **not** run a giant repo-wide auto-fix casually; that would create a noisy diff and risk masking real behavior changes.

The new briefing/integration slice now has a clean scoped Ruff check:

```bash
poetry run ruff check \
  mysa_mail/briefing \
  mysa_mail/api/routes/briefing.py \
  mysa_mail/cli/briefing.py \
  mysa_mail/services/caldav_todo.py \
  mysa_mail/storage/briefing_runs.py \
  mysa_mail/workflows/scheduled.py \
  tests/unit/test_briefing_service.py \
  tests/unit/test_scheduled.py \
  tests/integration/test_api_personal_briefing.py
# All checks passed
```

### MyPy is scoped, not repo-wide yet

Python dev dependencies were normalized into `[dependency-groups].dev`, and the active Poetry environment now has MyPy/Ruff/Black installed.

The new briefing/integration slice now has a clean scoped MyPy check:

```bash
poetry run mypy \
  mysa_mail/briefing \
  mysa_mail/api/routes/briefing.py \
  mysa_mail/cli/briefing.py \
  mysa_mail/services/caldav_todo.py \
  mysa_mail/storage/briefing_runs.py \
  mysa_mail/workflows/scheduled.py
# Success: no issues found in 22 source files
```

Repo-wide MyPy is still not a passing gate:

```bash
poetry run mypy mysa_mail
# Found 106 errors in 12 files
```

Recommended next step: continue burning MyPy down by package/module, prioritizing provider/service seams.

### Large files/refactor debt

Files currently over the preferred 600-line threshold include:

```txt
1669 mysa_mail/cli/commands.py
 960 mysa_mail/services/graph_client.py
 951 web/src/lib/components/compose/ComposeModal.svelte
 901 mysa_mail/services/email_service.py
 882 web/src/lib/components/layout/CommandPalette.svelte
 832 tests/integration/test_api_messages.py
 823 mysa_mail/services/brief_service.py
 800 mysa_mail/rules/change_set.py
 767 mysa_mail/providers/apple.py
 765 tests/integration/test_api_brief.py
 742 mysa_mail/services/caldav_client.py
 739 web/src/lib/components/layout/Sidebar.svelte
 684 web/src/lib/stores/commands.ts
 676 web/src/routes/(app)/messages/[id]/+page.svelte
 675 web/src/lib/components/layout/TopBar.svelte
 668 mysa_mail/api/routes/drafts.py
 649 tests/conftest.py
 642 mysa_mail/services/output_formatter.py
 633 mysa_mail/storage/inbox_index.py
 632 web/src/lib/stores/triage.ts
 607 mysa_mail/api/routes/messages.py
 602 mysa_mail/providers/google.py
 601 mysa_mail/api/routes/brief.py
```

Refactor these by cohesion, not by arbitrary line-count slicing. DRY and SOLID, not file confetti.

## Recommended next sequence

1. Test `origin/develop` manually/in preview with real-ish credentials and demo mode.
2. Fix deployment/environment config issues found during that test.
3. Normalize Python dependency groups so dev tools install reliably.
4. Add scoped backend lint gates, likely starting with changed/new briefing modules before expanding repo-wide.
5. Burn down frontend lint warnings, prioritizing `{@html}` review and ESLint DOM global config.
6. Split oversized files only where a cohesive boundary is obvious.
7. Promote `develop` to `main` only after integrated manual/preview testing passes.
