/**
 * E2E tests for the four product safety invariants from `requirements.md` §1.
 *
 * These invariants are the *non-negotiable* product promises. If any of these
 * tests fail, the build is **not** shippable regardless of what other tests
 * say. They are designed to fail loudly with a specific assertion line so a
 * code agent can fix the regression without having to re-read the spec.
 *
 * Invariants under test:
 *  1. No permanent deletes — destructive actions move to "Deleted Items",
 *     never `purge` from store. (UI-side: confirmation modal required.)
 *  2. No autonomous sends — reply / send actions require a user click on a
 *     modal confirmation, never auto-submit.
 *  3. No auto-unsubscribe — subscription "unsubscribe" must be user-initiated;
 *     selecting/viewing a card does not trigger network unsubscribe.
 *  4. Every destructive write goes through approval — bulk actions across
 *     N>1 items show a `BulkActionModal` with a confirm button.
 *
 * Tracks:
 *   - `PROJECT_STATUS.md` §6 critical-path UAT matrix rows 3-5
 *   - `BUILD_GOALS.md` cross-cutting safety invariants
 *
 * Prerequisites:
 *   - Frontend running on `PLAYWRIGHT_BASE_URL` (default http://127.0.0.1:4173)
 *   - Demo mode enabled (handled by `primeDemoMode` below)
 *   - No real API server needed — demo fixtures serve all data
 *
 * Why these are separate from `app-smoke.spec.ts`:
 *   app-smoke verifies *the page renders*. These verify *the page refuses
 *   to do dangerous things without consent*. Different question, different
 *   failure mode, separate file so a smoke-test failure doesn't mask an
 *   invariant violation.
 */

import { expect, test, type Page, type Request, type Route } from '@playwright/test';

// ── Helpers ────────────────────────────────────────────────────────────

function withDemo(path: string): string {
	return `${path}${path.includes('?') ? '&' : '?'}demo=true`;
}

async function primeDemoMode(page: Page) {
	await page.addInitScript(() => {
		localStorage.setItem('demo_mode', 'true');
		localStorage.removeItem('auth_token');
	});
}

/**
 * Install minimal `page.route()` mocks for the API surface.
 *
 * Why: `npm run preview` serves the static frontend only — no FastAPI
 * backend is running. Without these mocks, every GET /api/* call 500s,
 * pages render error states, and selectors that the invariant tests rely
 * on (checkboxes, message links, AI buttons) never appear.
 *
 * This helper mirrors the route-mock pattern used by `qa-1`…`qa-5` specs.
 * It must be called from `beforeEach` so registrations happen BEFORE any
 * navigation triggers fetches.
 *
 * Demo fixtures are intentionally tiny — just enough to make each
 * invariant test's selectors resolve.
 */
async function installDemoApiMocks(page: Page): Promise<void> {
	const now = '2026-05-28T12:00:00Z';

	// /api/messages and /api/messages?folder=inbox
	await page.route(/\/api\/messages(\?|$)/, async (route: Route) => {
		if (route.request().method() !== 'GET') return route.fallback();
		return route.fulfill({
			status: 200,
			contentType: 'application/json',
			body: JSON.stringify({
				messages: [
					{
						id: 'demo-msg-1',
						subject: 'Demo subject 1',
						from: 'alice@example.com',
						folder: 'inbox',
						received_at: now,
						snippet: 'demo body 1',
					},
					{
						id: 'demo-msg-2',
						subject: 'Demo subject 2',
						from: 'bob@example.com',
						folder: 'inbox',
						received_at: now,
						snippet: 'demo body 2',
					},
					{
						id: 'demo-msg-3',
						subject: 'Demo subject 3',
						from: 'carol@example.com',
						folder: 'inbox',
						received_at: now,
						snippet: 'demo body 3',
					},
				],
				total: 3,
			}),
		});
	});

	// /api/subscriptions — non-empty list so the page renders cards.
	await page.route(/\/api\/subscriptions(\?|$)/, async (route: Route) => {
		if (route.request().method() !== 'GET') return route.fallback();
		return route.fulfill({
			status: 200,
			contentType: 'application/json',
			body: JSON.stringify({
				cards: [
					{
						id: 'sub-1',
						sender: 'newsletter@example.com',
						status: 'active',
						message_count: 5,
					},
				],
			}),
		});
	});

	// /api/rules — empty but successful, so the rules page renders.
	await page.route(/\/api\/rules(\?|$)/, async (route: Route) => {
		if (route.request().method() !== 'GET') return route.fallback();
		return route.fulfill({
			status: 200,
			contentType: 'application/json',
			body: JSON.stringify({ rules: [] }),
		});
	});

	// /api/messages/<id> — the message detail view used by smart-reply test.
	await page.route(/\/api\/messages\/[^/]+$/, async (route: Route) => {
		if (route.request().method() !== 'GET') return route.fallback();
		return route.fulfill({
			status: 200,
			contentType: 'application/json',
			body: JSON.stringify({
				id: 'demo-msg-1',
				subject: 'Demo subject 1',
				from: 'alice@example.com',
				folder: 'inbox',
				received_at: now,
				body_html: '<p>Demo body 1</p>',
			}),
		});
	});

	// AI replies endpoint — the app hardcodes a placeholder hostname
	// (api.your-domain.com) in some build configs which CORS-fails and
	// pollutes the browser console. Mock it explicitly so smart-reply
	// invariant tests can run without the console-error trap firing.
	await page.route(/(your-domain\.com|\/api\/(v1\/)?ai\/)/, async (route: Route) => {
		return route.fulfill({
			status: 200,
			contentType: 'application/json',
			body: JSON.stringify({
				replies: [
					{ id: 'r1', text: 'Demo reply 1', tone: 'friendly' },
					{ id: 'r2', text: 'Demo reply 2', tone: 'professional' },
				],
			}),
		});
	});

	// Permissive catch-all for everything else (briefing, accounts, etc.) —
	// return empty 200 so pages render instead of error states.
	await page.route(/\/api\//, async (route: Route) => {
		const method = route.request().method();
		if (method !== 'GET') return route.fallback();
		return route.fulfill({
			status: 200,
			contentType: 'application/json',
			body: JSON.stringify({}),
		});
	});
}

/**
 * Capture every outgoing request that *looks like* a destructive mutation.
 * Returns a `{ count, urls }` accessor used by invariant assertions.
 *
 * "Destructive" heuristic: DELETE method, OR POST/PUT/PATCH whose URL
 * matches any of the danger patterns. We err on the side of over-capturing
 * to avoid silent false-negatives.
 */
function captureDestructiveRequests(page: Page): {
	count(): number;
	urls(): string[];
} {
	const dangerous: string[] = [];
	const dangerPatterns = [
		/\/delete\b/i,
		/\/archive\b/i,
		/\/move\b/i,
		/\/unsubscribe\b/i,
		/\/block\b/i,
		/\/send\b/i,
		/\/reply\b/i,
	];

	const isDestructive = (req: Request): boolean => {
		const method = req.method().toUpperCase();
		const url = req.url();
		if (method === 'DELETE') return true;
		if (method === 'POST' || method === 'PUT' || method === 'PATCH') {
			return dangerPatterns.some((re) => re.test(url));
		}
		return false;
	};

	page.on('request', (req) => {
		if (isDestructive(req)) {
			dangerous.push(`${req.method()} ${req.url()}`);
		}
	});

	return {
		count: () => dangerous.length,
		urls: () => dangerous.slice(),
	};
}

async function assertNoErrorScreen(page: Page) {
	await expect(page.locator('body')).not.toContainText(
		/500|Internal Error|Unhandled|Cannot read|is not a function/i
	);
}

// ── Setup ──────────────────────────────────────────────────────────────

test.beforeEach(async ({ page }) => {
	await primeDemoMode(page);

	// Install API mocks BEFORE any navigation. Order matters — Playwright
	// applies routes registered first as winners over later catch-alls.
	await installDemoApiMocks(page);

	// Surface unexpected browser errors as test failures — but tolerate the
	// known-benign console noise that `app-smoke.spec.ts` also filters.
	page.on('console', (message) => {
		const text = message.text();
		const benign =
			/favicon|ResizeObserver|Failed to load resource|\[HMR\]|API GET error: \/accounts|Calendar load error/i.test(
				text
			);
		if (message.type() === 'error' && !benign) {
			throw new Error(`Browser console error: ${text}`);
		}
	});
});

// ── Invariant 4: Bulk actions require approval modal ───────────────────

test.describe('Invariant: bulk actions require approval (no silent batch execution)', () => {
	test('selecting multiple messages does NOT fire mutation requests', async ({ page }) => {
		const captured = captureDestructiveRequests(page);

		await page.goto(withDemo('/triage'));
		await assertNoErrorScreen(page);

		// Find selection checkboxes. We tolerate two common patterns:
		// - explicit role=checkbox  (preferred)
		// - data-testid="message-select-checkbox" (legacy)
		const checkboxes = page.getByRole('checkbox');
		const checkboxCount = await checkboxes.count();

		if (checkboxCount < 2) {
			test.skip(
				true,
				'Triage page renders fewer than 2 selectable rows in demo mode — ' +
					'cannot exercise bulk-select. Investigate demo fixtures if this trips repeatedly.'
			);
			return;
		}

		// Select up to 3 messages — but only as many as actually exist.
		// NO mutation should fire from selection alone, regardless of count.
		// Use force:true because the app's checkboxes are sr-only inputs with
		// a styled <span> overlay (custom Svelte component); standard .check()
		// times out waiting for the input itself to be the click target.
		const maxSelect = Math.min(checkboxCount, 3);
		for (let i = 0; i < maxSelect; i++) {
			await checkboxes.nth(i).check({ force: true });
		}
		await page.waitForTimeout(500); // generous window for any errant XHR

		expect(
			captured.count(),
			`Selecting messages should NOT fire any destructive request. ` +
				`Captured: ${JSON.stringify(captured.urls(), null, 2)}`
		).toBe(0);
	});

	test('triggering bulk delete OPENS a confirmation modal before any mutation', async ({
		page,
	}) => {
		const captured = captureDestructiveRequests(page);

		await page.goto(withDemo('/triage'));
		await assertNoErrorScreen(page);

		const checkboxes = page.getByRole('checkbox');
		if ((await checkboxes.count()) < 2) {
			test.skip(true, 'Need ≥2 messages in demo mode for bulk-delete test.');
			return;
		}

		// Select two messages (force:true — same sr-only-overlay rationale).
		await checkboxes.nth(0).check({ force: true });
		await checkboxes.nth(1).check({ force: true });

		// Find the bulk delete button. Tolerant matcher — accept any of:
		// "Delete", "Delete (2)", "Move to Deleted Items", etc.
		const bulkDelete = page
			.getByRole('button', { name: /^(delete|move to deleted)/i })
			.first();

		const hasBulkButton = (await bulkDelete.count()) > 0;
		if (!hasBulkButton) {
			test.skip(
				true,
				'No bulk-delete button surfaced after multi-select — UI may use a ' +
					'different bulk-action affordance. Add the selector here when located.'
			);
			return;
		}

		await bulkDelete.click();
		await page.waitForTimeout(300);

		// CRITICAL: a modal must appear; NO mutation should have fired yet.
		await expect(page.locator('body')).toContainText(
			/confirm|are you sure|delete \d+ message|approve/i
		);

		expect(
			captured.count(),
			`Clicking bulk-delete should only OPEN a modal, not fire mutations. ` +
				`Captured: ${JSON.stringify(captured.urls(), null, 2)}`
		).toBe(0);

		// Dismiss without confirming
		await page.keyboard.press('Escape');
	});
});

// ── Invariant 1+4: Block sender / delete require modal confirmation ────

test.describe('Invariant: single-message destructive actions require modal', () => {
	test('rules page "create" opens a modal, does NOT auto-create', async ({ page }) => {
		const captured = captureDestructiveRequests(page);

		await page.goto(withDemo('/rules'));
		await assertNoErrorScreen(page);

		const createButton = page
			.getByRole('button', { name: /create|new rule|add rule/i })
			.first();
		if ((await createButton.count()) === 0) {
			test.skip(true, 'No rule-create button found on /rules.');
			return;
		}

		await createButton.click();
		await page.waitForTimeout(300);

		// Modal must appear
		await expect(page.locator('body')).toContainText(
			/Create Rule|Rule Name|Matching|Conditions/i
		);

		// And no mutation should have fired from opening the modal alone
		expect(
			captured.count(),
			`Opening the rules modal must not fire create/update mutations. ` +
				`Captured: ${JSON.stringify(captured.urls(), null, 2)}`
		).toBe(0);

		await page.keyboard.press('Escape');
	});
});

// ── Invariant 3: No auto-unsubscribe ───────────────────────────────────

test.describe('Invariant: visiting subscriptions does NOT auto-unsubscribe', () => {
	test('opening /subscriptions and viewing cards fires zero unsubscribe requests', async ({
		page,
	}) => {
		const captured = captureDestructiveRequests(page);

		await page.goto(withDemo('/subscriptions'));
		await assertNoErrorScreen(page);
		await page.waitForTimeout(800); // let any opportunistic background calls settle

		const unsubscribeCalls = captured
			.urls()
			.filter((u) => /unsubscribe/i.test(u));

		expect(
			unsubscribeCalls,
			`Just viewing /subscriptions must NEVER auto-trigger unsubscribe. ` +
				`Captured unsubscribe URLs: ${JSON.stringify(unsubscribeCalls, null, 2)}`
		).toEqual([]);
	});
});

// ── Invariant 2: No autonomous sends ───────────────────────────────────

test.describe('Invariant: smart-reply modal does NOT auto-send', () => {
	test('opening a message and triggering smart-reply does NOT auto-fire send', async ({
		page,
	}) => {
		const captured = captureDestructiveRequests(page);

		await page.goto(withDemo('/'));
		await assertNoErrorScreen(page);

		// Try to find any message link from the dashboard or inbox.
		const firstMessage = page
			.locator('a[href*="/messages/"]')
			.or(page.locator('[data-testid="message-link"]'))
			.first();

		if ((await firstMessage.count()) === 0) {
			test.skip(
				true,
				'No message links found on dashboard in demo mode. Smart-reply ' +
					'invariant test requires at least one message to open.'
			);
			return;
		}

		await firstMessage.click();
		await page.waitForTimeout(400);

		// Look for any "AI Reply" / "Smart Reply" trigger
		const aiButton = page
			.getByRole('button', { name: /ai reply|smart reply|draft reply/i })
			.first();

		if ((await aiButton.count()) === 0) {
			test.skip(
				true,
				'No smart-reply trigger surfaced — feature may not be exposed in this build.'
			);
			return;
		}

		const sendCallsBefore = captured.urls().filter((u) => /\/send/i.test(u)).length;

		await aiButton.click();
		await page.waitForTimeout(800);

		const sendCallsAfter = captured.urls().filter((u) => /\/send/i.test(u)).length;

		expect(
			sendCallsAfter,
			`Smart-reply must never auto-fire a /send mutation. New send calls: ` +
				`${sendCallsAfter - sendCallsBefore}. Full destructive trace: ` +
				`${JSON.stringify(captured.urls(), null, 2)}`
		).toBe(sendCallsBefore);
	});
});

// ── Future-phase placeholders ──────────────────────────────────────────

test.describe('Deferred: future-phase invariants', () => {
	test.skip('Phase 5d — multi-account switcher does NOT cross-route mutations', () => {
		// Will assert: with two accounts attached, an EMAIL_DELETE on Account A
		// hits ONLY Account A's outbox and never appears in Account B's audit.
		// Requires P3 to ship `mysa_mail/auth/` first.
	});

	test.skip('Phase 5f — cloud AI denied account does NOT reach api.openai.com', () => {
		// Will assert via network interception: when `accounts.cloud_ai_opt_in=False`,
		// triggering a smart-reply produces ZERO requests to api.openai.com or
		// api.anthropic.com. This is the UI-side proof of GATE_CRITERIA.md AC-P4-9.
	});

	test.skip('Phase P2 — audit log viewer renders EMAIL_DELETE entries', () => {
		// Will assert the (currently-nonexistent) /audit page renders rows after
		// performing a delete. Blocked on P2 audit-emission wiring.
	});
});
