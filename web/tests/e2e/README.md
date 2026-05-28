# E2E Test Suite — Mysa Mail Web Frontend

> Authored by `qa-kitten-d94693` (blueprint) + Richard (`code-puppy-9f499d`, implementation).
> Last updated: 2026-05-28.

## What's here

| File | Purpose |
|------|---------|
| `app-smoke.spec.ts` | Route-render smoke across 12 app routes + global chrome (Cmd-K, rules modal, search) |
| `safety-invariants.spec.ts` | **Adversarial tests for `requirements.md` §1 product safety invariants** — no auto-delete, no auto-send, no auto-unsubscribe, every destructive action requires explicit user confirmation |

## Why two files (not one)

`app-smoke` verifies *the page renders*. `safety-invariants` verifies *the page refuses to do dangerous things without consent*. Different questions, different failure modes — separated so a smoke regression doesn't mask an invariant violation.

## Running the suite

Prerequisites (one-time):
```bash
cd web
npm ci                    # installs @playwright/test
npx playwright install chromium
```

Run all E2E tests against the local preview build:
```bash
npm run test:e2e          # headless
npm run test:e2e:headed   # headed (debug visually)
```

The `webServer` block in `playwright.config.ts` auto-spawns `npm run build && npm run preview` on `127.0.0.1:4173`. If you already have a server running, set `PLAYWRIGHT_BASE_URL` to point at it:

```bash
PLAYWRIGHT_BASE_URL=http://localhost:5173 npm run test:e2e
```

## Demo mode

All tests run against **demo mode** — no real Microsoft Graph / Google / Apple API calls happen. Activated two ways (we use both for defence-in-depth):
1. URL query param `?demo=true` — picked up by SvelteKit loaders
2. `localStorage.setItem('demo_mode', 'true')` — set by `primeDemoMode()` in `addInitScript`

The `withDemo(path)` helper in each spec file handles both.

## What `safety-invariants.spec.ts` actually proves

Each test sets up a **destructive-request capture** (`captureDestructiveRequests(page)`) that monitors every outgoing XHR / fetch matching:
- `method === DELETE`
- `method ∈ {POST, PUT, PATCH}` AND `url` matches `/delete|archive|move|unsubscribe|block|send|reply/`

The tests then exercise the UI and assert that **the capture count remains zero** until the user explicitly confirms via a modal. If any of these tests fail, the failure message includes the exact captured URLs so you can grep the offending call site.

### Invariants covered today

| Invariant (from `requirements.md` §1) | Covered? | Notes |
|---|:---:|---|
| 1 — No permanent deletes | ✅ Modal-required on triage bulk-delete + rules create | "Permanent" property tested in backend; UI side asserts modal |
| 2 — No autonomous sends | ✅ Smart-reply modal does not auto-send | `test.skip()` if no message links visible in demo mode |
| 3 — No auto-unsubscribe | ✅ Viewing `/subscriptions` fires zero unsubscribe URLs | |
| 4 — Every destructive action through approval | ✅ Bulk-select fires no mutations; bulk-delete requires modal | |

### Deferred (test.skip with clear reasons)

| Invariant | Blocked by |
|---|---|
| Multi-account cross-route isolation | Phase 5d / P3 — `mysa_mail/auth/` doesn't exist yet |
| Cloud-denied account never reaches `api.openai.com` | Phase 5f / P4 — per-account consent not wired |
| Audit log viewer renders EMAIL_DELETE rows | Phase P2 — audit emission for email mutations not wired |

When those phases ship, change `test.skip` to `test` and fill in the body. The placeholder comments in `safety-invariants.spec.ts` describe what each test must assert.

## Tolerance posture (intentional)

Several tests use `test.skip(true, '<reason>')` rather than hard-failing when:
- Fewer than N selectable rows render (demo fixtures may evolve)
- A specific button/link is absent (the UI may use a different affordance)
- A feature flag hides a surface (smart reply, multi-account)

**This is deliberate.** A flaky test that fails on cosmetic UI changes is worse than a clearly-skipped test with a documented reason. The skip messages name the specific selector to update when the next code-puppy session debugs them.

## What this suite does NOT do

- **Doesn't run a real backend.** All API calls are intercepted or hit the demo-mode in-memory store.
- **Doesn't test Microsoft / Google / Apple OAuth.** Real auth needs real credentials; out of scope for CI.
- **Doesn't test cross-account routing.** Phase 5d isn't built.
- **Doesn't validate accessibility.** Separate `axe-core` integration recommended for `AC-P5-8` when Phase P5 lands.
- **Doesn't test mobile viewports.** Single desktop Chrome project today; expand `projects[]` in `playwright.config.ts` if needed.

## Debug menu — common failure patterns

If a test fails, check in this order:

1. **Selector drift** — The UI changed a button label. Update the regex in the `getByRole({ name: /.../ })` call. Most-likely culprit.
2. **Demo fixture changed** — Number of messages in demo mode is too few for bulk-select tests. Check `src/lib/api/demo.ts` (or similar).
3. **Console error fired** — The `beforeEach` listener turns unfiltered console errors into test failures. If a new benign message appeared (e.g. a new HMR notice), add it to the `benign` regex in BOTH `safety-invariants.spec.ts` and `app-smoke.spec.ts`.
4. **Route renamed** — A page moved (e.g. `/today` ↔ `/briefing`). Update the corresponding `path` in the test.
5. **A real safety regression** — If the destructive-request capture is non-zero on a non-confirmation action, **STOP**. Don't just bump the assertion. Read the captured URL — that's a real bug.

## How this composes with the wiggum loop (BUILD_GOALS.md)

- **Phase P1 (engine/refactor commit)** — Run this suite as part of the pre-commit gate. Both files green = no regression in routes or invariants. Captured destructive trace in P1's CI artifacts.
- **Phase P2 (audit wiring)** — Unskip the `audit log viewer` placeholder once the UI surface lands. Add backend-emission assertions via `request.respond()` interception.
- **Phase P5 (multi-account UI)** — Unskip the multi-account and provider-badge placeholders. Add new specs for `AccountSwitcher` and `ConsentToggle`.
- **Phase P6 (web polish)** — Smoke must still be green after polish lands. Invariants should be unaffected (no behavior change) — if any invariant test fails after P6, the polish wasn't actually polish.

## File-system layout for future expansion

```
web/tests/
└── e2e/
    ├── app-smoke.spec.ts              # route-render smoke (existing)
    ├── safety-invariants.spec.ts      # §1 invariants (this session)
    ├── README.md                      # this file
    ├── multi-account.spec.ts          # 🔜 Phase P5
    ├── account-switcher.spec.ts       # 🔜 Phase P5 (AC-P5-6)
    ├── consent-toggle.spec.ts         # 🔜 Phase P5 (AC-P5-6)
    └── audit-viewer.spec.ts           # 🔜 Phase P2
```

When you add a new file, also update the table at the top of this README.

---

*Authored as part of the wiggum-loop simulation. See `BUILD_GOALS.md` (planning) and `GATE_CRITERIA.md` (gate). Live status: <https://t-granlund.github.io/mysa-mail/>*
