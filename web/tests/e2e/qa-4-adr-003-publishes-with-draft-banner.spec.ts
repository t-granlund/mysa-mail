/**
 * QA-4 — Prove ADR-003 actually publishes to Pages with the Draft banner intact.
 *
 * Verbatim from GATE_VERDICT.md §7:
 *   "Curl https://t-granlund.github.io/mysa-mail/adr-003.html and grep the
 *    response body for Draft — Not Implemented. If the banner renders as
 *    anything else (e.g., a stripped or normalized version), the AC-P7-2
 *    PASS in §1 is conditional on what Tyler sees, not what is on disk. This
 *    validates the publish pipeline, not just the source file."
 *
 * Browser-test reality:
 *   This one is genuinely browser-shaped. We point Playwright at the
 *   published GitHub Pages URL and assert both the page renders AND the
 *   banner text is present in the DOM. We additionally assert the page
 *   title contains "ADR-003" to catch the failure mode where the publish
 *   pipeline serves the right HTML but at the wrong slug.
 *
 *   This spec hits the public internet. It is OK to flake on network
 *   errors — wrap in a try/catch and skip with a network-failure note
 *   rather than reporting a false negative against the publish pipeline.
 */
import { test, expect } from '@playwright/test';

const ADR_URL = 'https://t-granlund.github.io/mysa-mail/adr-003.html';

test.describe('QA-4: ADR-003 publish pipeline', () => {
  test('ADR-003 publishes to GitHub Pages with Draft banner intact', async ({ page }) => {
    let response;
    try {
      response = await page.goto(ADR_URL, { waitUntil: 'domcontentloaded', timeout: 15_000 });
    } catch (e) {
      test.skip(true, `Network error reaching ${ADR_URL}: ${e}. Re-run when online.`);
      return;
    }

    expect(response, 'page.goto must return a Response object').toBeTruthy();
    expect(response!.status(), `Expected 200 from ${ADR_URL}; got ${response!.status()}`).toBe(200);

    // Title sanity-check: the publish pipeline served the right slug.
    await expect(page).toHaveTitle(/ADR-003/i);

    // The actual banner string from HONKER_ARCHITECTURE_ADR_003_APPLESCRIPT_BRIDGE.md L3.
    // Note the em-dash (—) — the publish pipeline must NOT normalize it to a hyphen.
    const banner = page.getByText(/Draft — Not Implemented/);
    await expect(banner, 'Banner "Draft — Not Implemented" must appear verbatim in the rendered HTML').toBeVisible();

    // Spot-check that MADR section headings survived the markdown→HTML conversion.
    await expect(page.getByRole('heading', { name: /Context/i }).first()).toBeVisible();
    await expect(page.getByRole('heading', { name: /Decision/i }).first()).toBeVisible();
    await expect(page.getByRole('heading', { name: /Consequences/i }).first()).toBeVisible();
    await expect(page.getByRole('heading', { name: /Alternatives Considered/i }).first()).toBeVisible();
  });
});
