/**
 * QA-3 — Prove the integration suite is honestly green when the network-bound
 * subset is excluded.
 *
 * Verbatim from GATE_VERDICT.md §7:
 *   "Run uv run pytest tests/integration --ignore=tests/integration/test_apple_native.py
 *    --ignore=tests/integration/test_microsoft_oauth.py -q --timeout=60 (with
 *    pytest-timeout installed) and report the pass count + the wall-clock time.
 *    If anything other than those two files fails or times out, that is a P1
 *    regression and the verdict must be revisited. This closes the AC-P1-5
 *    caveat with an empirical measurement."
 *
 * Browser-test reality:
 *   This is a pytest run, not a Playwright run. It belongs in CI as a separate
 *   job (`uv run pytest ...`), not under `npm run test:e2e`. This spec exists
 *   as a discoverable breadcrumb so a future qa-kitten reading
 *   `web/tests/e2e/` understands that QA-3 was deliberately routed away from
 *   Playwright.
 *
 *   Once caveat C-2 (pytest -m "not network" marker) lands, the spec
 *   docstring should be updated to recommend the marker-based command:
 *
 *     uv run pytest tests/integration -m "not network" -q --timeout=60
 */
import { test } from '@playwright/test';

test.describe('QA-3: integration suite honest-green', () => {
  test('SKIPPED — pytest task, not Playwright', async () => {
    test.skip(
      true,
      'GATE_VERDICT.md §7 QA-3 requires a pytest invocation against the live ' +
        'Python codebase. Run from the repo root:\n' +
        '\n' +
        '    uv run pytest tests/integration \\\n' +
        '      --ignore=tests/integration/test_apple_native.py \\\n' +
        '      --ignore=tests/integration/test_microsoft_oauth.py \\\n' +
        '      -q --timeout=60\n' +
        '\n' +
        'Caveat C-2 in GATE_VERDICT.md §6 prescribes a @pytest.mark.network ' +
        'marker; once that lands, prefer `pytest -m "not network"` over ' +
        '--ignore. Report pass count + wall-clock time to the orchestrator.',
    );
  });
});
