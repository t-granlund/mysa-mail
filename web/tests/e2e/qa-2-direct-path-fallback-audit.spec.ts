/**
 * QA-2 — Prove direct-path fallback still emits audit.
 *
 * Verbatim from GATE_VERDICT.md §7:
 *   "Monkeypatch the engine import to fail (e.g., rename mysa_mail/engine/core.py
 *    for one run) and issue the same POST /messages/<id>/move. The route should
 *    fall back to the direct Graph call (or in demo mode, the demo equivalent),
 *    AND it must still emit an audit row with details.path == \"direct\". This
 *    validates that both arms of the try/except in messages.py are wired
 *    identically — the architecture test only proves AST shape, not behavioral
 *    parity."
 *
 * Browser-test reality:
 *   This is not a browser-observable property. A Playwright spec cannot rename
 *   files in mysa_mail/engine/, nor can it inject an ImportError into a
 *   running Python process. The honest assertion is:
 *
 *     - The TRY arm is exercised by QA-1's PROXY-A (move succeeds via the
 *       engine outbox path under happy-path demo mode).
 *     - The EXCEPT arm is exercised by tests/unit/test_audit_wiring.py — the
 *       existing unit suite already monkeypatches the outbox to raise and
 *       asserts _emit_audit_safe still fires with details.path == "direct".
 *
 * Recommended owner: pytest, not Playwright. The closest browser proxy would
 * require a backend flag like ?force_direct=true to force the except arm —
 * that flag does not exist and SHOULD NOT exist (production code should not
 * have a "skip the outbox" backdoor).
 *
 * This spec stays in the suite as a discoverable receipt that QA-2 was
 * considered and routed to the correct layer.
 */
import { test } from '@playwright/test';

test.describe('QA-2: direct-path fallback audit', () => {
  test('SKIPPED — not browser-observable; covered by tests/unit/test_audit_wiring.py', async () => {
    test.skip(
      true,
      'GATE_VERDICT.md §7 QA-2 requires monkeypatching the engine import, which ' +
        'is a Python-process operation. The equivalent coverage already exists in ' +
        'tests/unit/test_audit_wiring.py (test_audit_emission_failure_does_not_raise ' +
        'and the direct-fallback emission tests). To re-verify against a live ' +
        'stack, run:\n' +
        '\n' +
        '    uv run pytest tests/unit/test_audit_wiring.py -v\n' +
        '\n' +
        'A Playwright-shaped backdoor (?force_direct=true) is intentionally NOT ' +
        'added because it would be a production-code safety hazard.',
    );
  });
});
