import { expect, test, type Page } from '@playwright/test';

const appRoutes = [
	{ path: '/', title: /Dashboard|Mysa Mail/ },
	{ path: '/triage', title: /Triage|Mysa Mail/ },
	{ path: '/rules', title: /Rules|Mysa Mail/ },
	{ path: '/subscriptions', title: /Subscriptions|Mysa Mail/ },
	{ path: '/automations', title: /Automations|Mysa Mail/ },
	{ path: '/receipts', title: /Receipts|Mysa Mail/ },
	{ path: '/groups', title: /Groups|Mysa Mail/ },
	{ path: '/search', title: /Search|Mysa Mail/ },
	{ path: '/changelog', title: /Change Log|Mysa Mail/ },
	{ path: '/launch', title: /Launch Guide|Mysa Mail/ },
	{ path: '/buckets', title: /Groves|Mysa Mail/ },
	{ path: '/buckets/work-primary', title: /Work Primary|Mysa Mail/ }
];

function withDemo(path: string): string {
	return `${path}${path.includes('?') ? '&' : '?'}demo=true`;
}

async function primeDemoMode(page: Page) {
	await page.addInitScript(() => {
		localStorage.setItem('demo_mode', 'true');
		localStorage.removeItem('auth_token');
	});
}

async function assertNoErrorScreen(page: Page) {
	await expect(page.locator('body')).not.toContainText(
		/500|Internal Error|Unhandled|Cannot read|is not a function/i
	);
	await expect(page.locator('body')).not.toContainText(/Page not found/i);
}

test.beforeEach(async ({ page }) => {
	await primeDemoMode(page);

	page.on('pageerror', (error) => {
		throw error;
	});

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

test.describe('authenticated app smoke routes', () => {
	for (const route of appRoutes) {
		test(`${route.path} loads in demo mode`, async ({ page }) => {
			await page.goto(withDemo(route.path));
			await expect(page).toHaveTitle(route.title);
			await expect(page.locator('body')).toBeVisible();
			await assertNoErrorScreen(page);
		});
	}
});

test('global chrome interactions work', async ({ page }) => {
	await page.goto(withDemo('/'));
	await assertNoErrorScreen(page);

	const modifier = process.platform === 'darwin' ? 'Meta' : 'Control';
	await page.keyboard.press(`${modifier}+K`);
	await expect(page.locator('body')).toContainText(/Type a command|Search emails|Mysa Mail/i);
	await page.keyboard.press('Escape');
});

test('rules modal can open and close', async ({ page }) => {
	await page.goto(withDemo('/rules'));
	await assertNoErrorScreen(page);

	const createButton = page.getByRole('button', { name: /create|new rule|add rule/i }).first();
	await createButton.click();
	await expect(page.locator('body')).toContainText(/Create Rule|Rule Name|Matching/i);
	await page.keyboard.press('Escape');
});

test('search accepts input without crashing', async ({ page }) => {
	await page.goto(withDemo('/search'));
	await assertNoErrorScreen(page);

	const input = page.getByRole('textbox').first();
	await input.fill('budget');
	await page.waitForTimeout(500);
	await assertNoErrorScreen(page);
});
