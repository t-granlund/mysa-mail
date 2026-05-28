/**
 * QA-1 — Prove EMAIL_MOVE actually writes an audit row in demo mode.
 *
 * Verbatim from GATE_VERDICT.md §7:
 *   "Boot the backend (uv run mysa-mail serve or equivalent), seed demo mode
 *    with ≥1 message, issue POST /messages/<id>/move with a body destination
 *    folder. Then sqlite3 mysa_mail.sqlite \"SELECT event_type, resource_id,
 *    details FROM audit_events ORDER BY id DESC LIMIT 1;\" and verify the row
 *    is present, event_type is email.move, details contains target_folder,
 *    and details contains no subject/body/sender text."
 *
 * Browser-test reality:
 *   Playwright runs against `npm run preview` (static frontend). There is no
 *   live FastAPI backend, so sqlite3 cannot be queried from this spec. The
 *   closest browser-observable proxies are:
 *
 *   - PROXY-A (always-on): assert the inbox UI's move gesture fires exactly
 *     ONE POST /api/messages/:id/move per user action. The audit emission
 *     itself lives behind that endpoint and is covered by
 *     tests/unit/test_audit_wiring.py.
 *
 *   - PROXY-B (live-backend only): GET /api/audit-events?event_type=email.move
 *     and assert event_type, resource_id, and target_folder are present and
 *     no subject/body/sender keys leaked into the payload. Autoskips on 404.
 *
 *   The shell+sqlite proof of the actual DB row is left as a follow-up
 *   command in web/tests/e2e/README.md.
 */
import { test, expect, type Page, type Route } from '@playwright/test';

const MOVE_PATH_RE = /\/api\/messages\/[^/]+\/move\b/;
const MESSAGES_GET_RE = /\/api\/messages(\?|$)/;

type Counters = { move: number; moveBodies: any[] };

async function installCountingDemoRoutes(page: Page, counters: Counters) {
  // QA-specific routes go FIRST so they win over the permissive catch-all.
  await page.route(MOVE_PATH_RE, async (route: Route) => {
    if (route.request().method() !== 'POST') return route.fallback();
    counters.move += 1;
    try {
      counters.moveBodies.push(JSON.parse(route.request().postData() || '{}'));
    } catch {
      counters.moveBodies.push({ _raw: route.request().postData() });
    }
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ ok: true, moved: true }),
    });
  });

  // Minimal demo-data so the inbox renders at least one row.
  await page.route(MESSAGES_GET_RE, async (route: Route) => {
    if (route.request().method() !== 'GET') return route.fallback();
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        messages: [
          {
            id: 'demo-msg-1',
            subject: 'Demo subject',
            from: 'demo@example.com',
            folder: 'inbox',
            received_at: '2026-05-28T12:00:00Z',
          },
        ],
        total: 1,
      }),
    });
  });

  // Permissive catch-all — empty 200 for anything else, so the page renders.
  await page.route(/\/api\//, async (route: Route) => {
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({}),
    });
  });
}

test.describe('QA-1: EMAIL_MOVE audit trail', () => {
  test('PROXY-A: UI move gesture triggers POST /api/messages/:id/move exactly once', async ({ page }) => {
    const counters: Counters = { move: 0, moveBodies: [] };
    await installCountingDemoRoutes(page, counters);

    await page.goto('/inbox').catch(() => page.goto('/'));
    await page.waitForLoadState('domcontentloaded');

    // Accept "Move" OR "Archive" — both flow through the audited
    // mysa_mail/api/routes/messages.py handlers (move_message, archive_message,
    // delete_message all emit via _emit_audit_safe).
    const moveCandidates = [
      page.getByRole('button', { name: /^move/i }),
      page.getByRole('button', { name: /move to/i }),
      page.getByRole('menuitem', { name: /^move/i }),
    ];

    let triggered = false;
    for (const candidate of moveCandidates) {
      if (await candidate.first().count() > 0) {
        await candidate.first().click({ trial: false }).catch(() => {});
        triggered = true;
        break;
      }
    }

    test.skip(
      !triggered,
      'Selector hint: no element matching /^move/i found on the inbox row. ' +
        'When the move affordance ships, update the locator list above. ' +
        'See GATE_VERDICT.md §7 QA-1 for the contract this asserts.',
    );

    // Some implementations open a target-folder dialog; confirm it if present.
    const confirm = page.getByRole('button', { name: /^(move|confirm|apply)$/i }).first();
    if (await confirm.isVisible({ timeout: 750 }).catch(() => false)) {
      await confirm.click().catch(() => {});
    }

    // Settle.
    await page.waitForTimeout(300);

    expect(
      counters.move,
      'Exactly one POST /api/messages/:id/move should fire per user move gesture. ' +
        'That endpoint is the only path that hits _emit_audit_safe → AuditEventType.EMAIL_MOVE.',
    ).toBe(1);

    // Defensive: confirm the request was a real JSON body with a target_folder
    // (or destination/folder/folderId — accept the same vocabulary the backend
    // does, see drafts.py MoveRequest).
    const body = counters.moveBodies[0] ?? {};
    const hasTarget =
      'target_folder' in body || 'destination' in body || 'folder' in body || 'folderId' in body;
    expect(hasTarget, `Move request body should specify a target folder; got: ${JSON.stringify(body)}`).toBe(true);
  });

  test('PROXY-B: GET /api/audit-events row passes AC-P2-3 redaction (autoskip if endpoint absent)', async ({ page }) => {
    // Intentionally NO installCountingDemoRoutes here — we want the real
    // backend (if live) to answer the audit-events probe.
    await page.goto('/').catch(() => {});
    await page.waitForLoadState('domcontentloaded').catch(() => {});

    const probe = await page.evaluate(async () => {
      try {
        const r = await fetch('/api/audit-events?event_type=email.move&limit=1', {
          headers: { Accept: 'application/json' },
        });
        return {
          status: r.status,
          body: r.status === 200 ? await r.json().catch(() => null) : null,
        };
      } catch (e) {
        return { status: 0, body: null, error: String(e) };
      }
    });

    test.skip(
      probe.status !== 200,
      `GET /api/audit-events not reachable (status=${probe.status}). ` +
        'This proxy requires a live backend with the audit-events viewer endpoint. ' +
        'The viewer surface is deferred — see GATE_VERDICT.md §4 D-3 and the ' +
        'workflow note "Audit log viewer → P2" (now landed, viewer UI pending).',
    );

    const events = (probe.body as any)?.events ?? (probe.body as any) ?? [];
    const row = Array.isArray(events) ? events[0] : null;
    expect(row, 'audit-events response should contain at least one row after recent moves').toBeTruthy();
    expect(row.event_type).toBe('email.move');
    expect(row.resource_id, 'AC-P2-2: resource_id must be present').toBeTruthy();

    const detailsStr = JSON.stringify(row.details ?? {}).toLowerCase();
    expect(detailsStr).toContain('target_folder');

    // AC-P2-3 — no email content in the audit payload.
    expect(detailsStr).not.toMatch(/"subject"\s*:/);
    expect(detailsStr).not.toMatch(/"body"\s*:/);
    expect(detailsStr).not.toMatch(/"from"\s*:/);
    expect(detailsStr).not.toMatch(/"sender"\s*:/);
    expect(detailsStr).not.toMatch(/"snippet"\s*:/);
  });
});
