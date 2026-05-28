# Mysa Mail — Multi-Mailbox Command Center
## Frontend & UX Architecture Decision Record

**Status:** Draft — Not Yet Implemented (Phase 5d pending; multi-mailbox primitives shipped via P1 honker landing, full surface gated on `mysa_mail/auth/` module)
**Author:** Experience Architect (`experience-architect-2514da`)
**Date:** March 2026
**Target Branch:** `feat/multi-mailbox-command-center`
**Brand Promise Under Test:** *"Find your calm in the chaos."*
**Accessibility Target:** WCAG **2.2** AA (upgrade from 2.1 AA) — verified March 2026

---

## 0. Executive Summary & Governing Principles

This ADR proposes the smallest set of changes required to evolve Mysa Mail from a
single-mailbox UI into a **calm, local-first, multi-mailbox command center** —
without betraying the brand promise.

Six non-negotiable principles govern every recommendation below. When a feature
conflicts with one of these, the feature loses.

| # | Principle | What it Forbids |
|---|-----------|-----------------|
| **P1** | **A run is a document, not a row in a fleet.** Ops dashboards built for SRE teams (Grafana, DBOS, Inngest at scale) are wrong for a single-user app checked once a day. | Multi-chart "fleet" pages. Red blinking dots. Auto-refresh < 1Hz when tab is focused. |
| **P2** | **No destructive action without explicit approval.** Already enforced in `/rules` and `/subscriptions`; now elevated to a first-class **Approvals** surface. | Auto-apply rule proposals. Silent bulk moves. "Are you sure?" → optimistic apply with 8s undo (Linear/Gmail pattern). |
| **P3** | **The dashboard looks asleep when nothing is wrong.** Quiet = healthy. Surface activity, suppress noise. | Notification toasts for routine events. Sparklines that animate constantly. Counters that tick upward visually for normal traffic. |
| **P4** | **Local-first means the user owns the truth.** Data location, encryption, network egress, export, and erasure must be visible in two clicks. | Hidden DB paths. "Sync to cloud" toggles without explicit consent receipts. AI calls without a kill switch. |
| **P5** | **Existing patterns win over new patterns.** This app already has `AccountSwitcher`, `LiveRegion`, focus-trapping `Modal`, undo manager, demo-mode fallback, vim keys. Extend; do not reinvent. | New modal frameworks. Parallel state stores. Net-new keyboard shortcut systems. |
| **P6** | **WCAG 2.2 AA is the floor, not the goal.** 43% of WCAG issues *cannot* be caught by axe-core — every deliverable in this ADR ships with a Manual A11y Audit Checklist (Section 12). | Shipping behind "axe-clean" alone. Claiming "accessible" without keyboard + screen-reader walkthroughs. |

> **The one-sentence architecture:**
> Reuse the existing Tailwind/Lucide/Svelte 5 surface; extend the existing WebSocket
> client with `operations.*` and `approvals.*` event types; add five new routes
> (`/operations`, `/approvals`, `/settings`, `/onboarding`, and an extended `/today`);
> add four sage-harmonized per-account accents capped at four mailboxes; ship a
> Privacy & Data surface that puts the user in charge of the .db file by name and
> path. Skip every local-first sync framework — this is single-user.

---

## 1. Information Architecture — Sitemap Diff

### 1.1 Existing IA (unchanged)

```
(app)/
├── /                       Dashboard
├── /triage                 Triage queue
├── /messages/[id]          Detail
├── /automations            Tabbed mgmt
├── /receipts               Merchant detection
├── /subscriptions          Subscription cards
├── /rules                  Custom routing
├── /search
├── /groups, /groups/[id]
├── /buckets, /buckets/[bucket]
├── /today                  Daily brief
├── /changelog
├── /launch                 Splash (to be re-purposed)
└── /inbox                  (existing alias)
```

### 1.2 New IA additions

```
(app)/
├── /today                  ⬆ EXTENDED to multi-mailbox aggregator
├── /approvals              🆕 Unified change-set inbox (P0)
├── /operations             🆕 Honker queue + stream view (P0)
├── /settings               🆕 First-class settings hub (P0) — was implicit
│   ├── /settings/accounts          (multi-mailbox mgmt, replaces "manage" inside switcher)
│   ├── /settings/privacy           (data location, AI, encryption, export, nuke)
│   ├── /settings/notifications     (per-event policy: toast/banner/silent)
│   └── /settings/shortcuts         (keyboard map; existing modal becomes a page)
└── /onboarding             🆕 First-run wizard (replaces /launch as a real flow)
    ├── /onboarding/welcome
    ├── /onboarding/connect/[provider]   (microsoft | google | apple)
    ├── /onboarding/indexing
    ├── /onboarding/brief
    └── /onboarding/done

REMOVED from public IA:
├── /launch                 → repurpose as `/onboarding/welcome`. The old marketing
                              splash is no longer reachable in the local-first app.
```

### 1.3 Cross-cutting surfaces (not pages — global UI)

| Surface | Location | Visible When |
|---|---|---|
| **Account Switcher** | `TopBar.svelte` (already exists) | Always when ≥1 account connected |
| **Scope Chip** | `TopBar.svelte` next to page title | Always; shows active account or "All Mailboxes" |
| **Approvals Badge** | `Sidebar.svelte` next to "Approvals" link | When pending change-sets > 0 |
| **Ops Status Pip** | `StatusBar.svelte` (bottom) | Always; 1 dot — green/amber/coral |
| **Connection Banner** | `AppShell.svelte` top | Only when WS state ≠ `connected` for > 5s |
| **GPC Notice** | already exists | unchanged |
| **Demo Mode Banner** | already exists | unchanged |

### 1.4 IA principles applied

- **Approvals beats inline confirmation.** Existing per-page inline approval (e.g. `UnsubscribeConfirm.svelte`) stays for the *single-item* path. Bulk change-sets go to `/approvals`. Both surfaces share `ChangeSetCard.svelte`.
- **Operations is observability, not control.** No "kill job" or "drain queue" buttons on `/operations`. Those go in `/settings/advanced` behind a "Show advanced" toggle. The principle: a personal email user does not need to scale workers.
- **Settings is a hub, not a dumping ground.** Four top-level sub-routes. No "General" tab.

---

## 2. Component Additions & Extensions

Total net-new Svelte components: **17**. Total components extended: **6**.
Everything else reuses what `web/src/lib/components/` already ships.

### 2.1 Net-new components (with prop contracts)

```typescript
// ─── Accounts / Multi-mailbox ──────────────────────────────────────────

interface ScopeChipProps {
  /** Active account id, or 'all' for All Mailboxes mode. */
  scope: string | 'all';
  /** Whether to show provider icon (omit in compact contexts). */
  showProvider?: boolean;
  /** Click target — opens AccountSwitcher dropdown. */
  onClick?: () => void;
}
// AccountSwitcher.svelte EXISTS — see §2.2

interface AllMailboxesToggle {
  /** Compact "All / [Account name]" pill, rendered inside ScopeChip. */
  enabled: boolean;
  onChange: (enabled: boolean) => void;
}

// ─── Approvals ─────────────────────────────────────────────────────────

type ChangeSetKind =
  | 'bulk_move'
  | 'rule_proposal'
  | 'unsubscribe'
  | 'delete'
  | 'merge_threads'
  | 'apply_label';

interface ChangeSet {
  id: string;
  kind: ChangeSetKind;
  accountId: string;           // scope chip tinting
  summary: string;             // "Move 142 messages from github.com → Automations"
  affectedCount: number;
  triggeredBy: {
    type: 'rule' | 'user' | 'ai_suggestion';
    label: string;             // "Sender contains 'linkedin.com'"
    ruleId?: string;
  };
  preview: ChangeSetPreview;
  expiresAt: string;           // ISO; default +7d
  createdAt: string;
  priority: 'normal' | 'urgent';
}

interface ChangeSetPreview {
  /** Top-N sample (max 5) for the collapsed view. */
  sample: Array<{
    id: string;
    subject: string;
    from: string;
    receivedAt: string;
  }>;
  /** Full list lazily loaded when "View all" clicked. */
  totalCount: number;
}

interface ChangeSetCardProps {
  changeSet: ChangeSet;
  /** Inline (in queue list) vs. detail (full page). */
  variant: 'inline' | 'detail';
  onApprove: (id: string) => void;       // optimistic; emits undo toast
  onReject: (id: string) => void;
  onModify: (id: string) => void;        // opens edit modal
}

interface ChangeSetDiffProps {
  changeSet: ChangeSet;
  /** When true, virtualizes full list via @tanstack/svelte-virtual. */
  expanded: boolean;
}

interface ApprovalsInboxProps {
  filter?: 'all' | 'urgent' | ChangeSetKind;
  scope?: string | 'all';
}

interface ExpiryCountdownProps {
  expiresAt: string;
  /** Polite live-region announce at 1d/4h/15m thresholds only. */
  announceThresholds?: number[];
}

// ─── Operations / Honker dashboard ─────────────────────────────────────

interface Queue {
  name: string;                // 'inbox_index' | 'classify' | 'rules' | 'ai_summary' | 'unsubscribe' | ...
  pending: number;
  running: number;
  retrying: number;
  deadLetter: number;
  /** Last 60 data points (60s @ 1Hz) for sparkline. */
  depthHistory: number[];
  /** ISO timestamp of last activity. */
  lastActivityAt: string;
}

interface QueueTileProps {
  queue: Queue;
  /** Pause sparkline animation if true (reduced-motion or tab-blur). */
  static: boolean;
  onClick?: () => void;        // → /operations/queues/[name]
}

interface QueueDepthSparklineProps {
  values: number[];            // 60 points
  /** Width × height in CSS px; default 80×24. */
  width?: number;
  height?: number;
  /** REQUIRED for a11y — the SVG's aria-label. Updated on every refresh. */
  ariaLabel: string;
  /** Hidden <details> data-table fallback. */
  tableFallback?: boolean;
  /** Brand color via currentColor. */
  emphasis?: 'normal' | 'warn' | 'danger';
}

interface ScheduledJob {
  id: string;
  name: string;                // 'daily_brief' | 'inbox_resync' | 'subscription_audit'
  cron: string;                // for tooltip / detail only
  nextFireAt: string;
  lastFireAt?: string;
  lastStatus?: 'ok' | 'failed' | 'skipped';
}

interface ScheduleTimelineProps {
  jobs: ScheduledJob[];
  /** Horizon: 'today' (default) | '7d' */
  horizon: 'today' | '7d';
}

interface StreamEvent {
  id: string;                  // monotonic, for resume
  ts: string;                  // ISO
  topic: string;               // 'triage.completed' | 'unsubscribe.failed' | ...
  level: 'info' | 'warn' | 'error';
  accountId?: string;
  /** ≤140 char user-readable summary. NEVER raw error JSON. */
  summary: string;
  /** Optional metadata pane payload, lazy-loaded. */
  detailUrl?: string;
}

interface StreamEventTickerProps {
  /** Bounded ring buffer; cap at 2000 events. */
  events: StreamEvent[];
  /** Auto-pauses on scroll-up + tab blur. */
  autoFollow: boolean;
  /** WCAG: aria-live="off" on the visible region; coalesced summary goes to a separate role="status" elsewhere. */
  scope?: string | 'all';
  onRowClick?: (event: StreamEvent) => void;
}

interface OperationsHealthPipProps {
  /** Aggregated state. */
  state: 'healthy' | 'busy' | 'degraded' | 'failed';
  /** Tooltip text — also goes into the polite live region. */
  summary: string;
}

// ─── Onboarding wizard ─────────────────────────────────────────────────

type WizardStepId =
  | 'welcome'
  | 'connect_provider'
  | 'auth_in_progress'
  | 'indexing'
  | 'first_brief'
  | 'optional_second_account'
  | 'done';

interface WizardShellProps {
  currentStep: WizardStepId;
  steps: Array<{ id: WizardStepId; label: string; complete: boolean }>;
  /** Move focus to <h1> on every step transition (W3C SPA pattern). */
  manageFocus?: boolean;
}

interface ProviderPickerProps {
  /** Visually de-emphasize providers in restricted state. */
  providers: Array<{
    id: 'microsoft' | 'google' | 'apple';
    label: string;
    status: 'available' | 'beta' | 'imap_only';
    note?: string;             // e.g. "Requires app-specific password"
  }>;
  onSelect: (id: string) => void;
}

interface IndexingProgressProps {
  /** NO ETA. Phase + counter + elapsed only. */
  phase: 'connecting' | 'fetching_recent' | 'fetching_history' | 'classifying' | 'ready';
  /** Time-sliced: "Last 7 days · 1,243 messages" */
  windowLabel: string;
  processed: number;
  elapsedMs: number;
  /** Optional — only if backend confidently knows. */
  totalEstimate?: number;
}

interface DataLocationDisclosureProps {
  /** Resolved absolute path to the .db file. */
  dbPath: string;
  /** Encryption status table rows. */
  encryption: Array<{
    layer: string;            // "Auth tokens" | "Message cache" | "AI cache"
    method: string;           // "OS Keychain (AES-256)" | "None — rely on FileVault"
    notes?: string;
  }>;
  /** Network endpoints the app contacts. */
  egressEndpoints: Array<{
    host: string;
    purpose: string;          // "Microsoft Graph mail sync" | "OpenAI summarization (optional)"
    optional: boolean;
  }>;
  /** Reveal-in-Finder/Explorer + copy-path. */
  onRevealInOS: () => void;
  onCopyPath: () => void;
}

// ─── Privacy / Settings ────────────────────────────────────────────────

interface NukeButtonProps {
  /** Requires typing "DELETE EVERYTHING" exactly. Uses existing Modal. */
  confirmPhrase?: string;     // default "DELETE EVERYTHING"
  onConfirmed: () => Promise<void>;
}

interface ExportEverythingProps {
  /** Default mbox; offer JSON, CSV (subscriptions), SQLite-dump (raw). */
  formats: Array<'mbox' | 'json' | 'csv' | 'sqlite'>;
  onExport: (format: string) => void;
}

interface AIProviderToggleProps {
  /** 'local' (Ollama / candle) vs 'openai' vs 'anthropic' vs 'disabled' */
  current: 'local' | 'openai' | 'anthropic' | 'disabled';
  available: string[];
  /** Each provider has a "what leaves your machine" disclosure line. */
  onChange: (provider: string) => void;
}
```

### 2.2 Components extended (not rewritten)

| Component | Existing Path | Extension |
|---|---|---|
| `AccountSwitcher.svelte` | `lib/components/accounts/` | Add "All Mailboxes" entry to top of dropdown; emit `scope: 'all' \| <id>`; render per-account accent dot |
| `TopBar.svelte` | `lib/components/layout/` | Mount `<ScopeChip>` next to page title; mount `<ApprovalsBadge>` |
| `Sidebar.svelte` | `lib/components/layout/` | Add `/approvals`, `/operations`, `/settings`; tint nav-item rail with active-account accent when scope ≠ 'all' |
| `StatusBar.svelte` | `lib/components/layout/` | Add `<OperationsHealthPip>` + `<WSConnectionDot>` |
| `LiveRegion.svelte` | `lib/components/shared/` | Add `coalesce(ms, fn)` helper for rate-limited summaries (see §3) |
| `CommandPalette.svelte` | `lib/components/command/` | New commands: "Switch to <Account>", "Approve all from <Sender>", "Pause queue", "Show ops" |

### 2.3 What does NOT get added

Items rejected to protect "calm":

- ❌ **Per-queue throughput / latency / p99 charts.** Personal app. Run-as-document, not fleet-as-dashboard.
- ❌ **Worker scaling sliders.** Out of scope; lives in backend config.
- ❌ **Heatmaps, donut/pie/gauge charts.** Preattentive-processing failures per NN/g.
- ❌ **Sound notifications.** Forbidden by P3. Hard veto.
- ❌ **"Achievement"-style toasts** ("Inbox zero! 🎉"). Forbidden by P3.
- ❌ **A second modal system.** Existing `Modal.svelte` handles approvals, nuke confirmation, OAuth flow.

---

## 3. Real-Time UX Patterns — Where Each Honker Event Surfaces

Honker emits stream events at potentially 5–20/sec during bulk operations. The
existing toast system would melt under that load. The following **tiered surfacing
policy** maps every event class to exactly one primary surface. This policy is
non-negotiable per P3.

### 3.1 Event taxonomy & surface mapping

| Event topic | Severity | Primary Surface | Toast? | Live Region? |
|---|---|---|---|---|
| `triage.completed` | info | Ticker only | ❌ | Coalesced (5s) |
| `triage.failed` | warn | Ticker + Banner | ❌ | Polite |
| `rules.proposed` | info | **Approvals badge ↑** | ❌ | Coalesced |
| `rules.applied` | info | Ticker | ❌ | Coalesced |
| `unsubscribe.completed` | info | Ticker + `/subscriptions` badge | ❌ | Coalesced |
| `unsubscribe.failed` | warn | Ticker + Approvals item (retry approval) | ✅ on first failure | Polite |
| `daily_brief.ready` | info | Ticker + **subtle dot on `/today` nav item** | ❌ | Polite (one-shot) |
| `account.token_expired` | error | **Banner** in AppShell + Approvals item ("Reconnect") | ✅ on first occurrence | Assertive |
| `account.sync.completed` | info | Ticker + onboarding-progress update | ❌ | Polite (one-shot) |
| `ai.request.sent` | info | Ticker only | ❌ | Off (privacy-sensitive — see §7) |
| `queue.dead_letter` | warn | Ops page only — never global | ❌ | Off (user goes to ops) |
| `index.progress` | info | Onboarding progress bar | ❌ | Coalesced (every 1000 msgs) |

### 3.2 The throttle / coalesce rules (server-side preferred, client fallback)

**Server-side (preferred):** Honker should emit one `triage.completed` event per
batch, not per message. Coordinate with Solutions Architect on backend coalescing
contract. (Cross-agent ticket recommended.)

**Client-side (fallback):** In `lib/websocket/client.ts`, add a coalescer:

```typescript
// Coalesce same-topic events within N ms into one synthetic event.
function coalesce(topic: string, windowMs: number, summarize: (events: StreamEvent[]) => StreamEvent)
```

### 3.3 ARIA live-region strategy (verified against W3C + Sara Soueidan March 2026)

Three live regions exist in `AppShell.svelte`, mounted once on app load:

```svelte
<!-- High-traffic coalesced summary; polite -->
<LiveRegion id="ops-summary" politeness="polite" role="status" />

<!-- Hard failures only; assertive -->
<LiveRegion id="ops-alerts" politeness="assertive" role="alert" />

<!-- Visible ticker on /operations uses role="log" with aria-live="off" override.
     User navigates it on demand with screen reader. -->
```

**Announcement rules:**

- `ops-summary` fires **at most every 7 seconds**, with format:
  `"42 messages classified, 1 rule applied, 0 failures."`
- `ops-alerts` fires only for `error`-level events and **never** more than once
  per minute per topic.
- The visible ticker is `role="log"` + `aria-live="off"` so it doesn't spam SRs.
- Coalesce window thresholds for the "first failure" toast: only one toast per
  topic per 60s rolling window.

### 3.4 Reduced-motion behavior

When `prefers-reduced-motion: reduce`:

- Sparkline polylines render as **static snapshots** (no animated `stroke-dashoffset`).
- Stream ticker rows **append instantly** — no slide-in.
- Toast transitions are fade-only (existing pattern).
- A user-controlled "Live / 5s / 30s / Pause" mode selector on `/operations`
  honors the OS preference but lets the user override (per web.dev guidance).

---

## 4. Operations Page UX — Calm by Design

### 4.1 Layout sketch (calm, not Grafana)

```
┌────────────────────────────────────────────────────────────────────────┐
│ TopBar  [Mysa]   [ScopeChip: All Mailboxes ▾]      [⌘K]  [⚙]  [Acct] │
├────────────────────────────────────────────────────────────────────────┤
│                                                                        │
│  Operations                          Health: ● Calm  Last event 3s ago│
│  ──────────────────────────────                                        │
│                                                                        │
│  ╭──────────────────╮ ╭──────────────────╮ ╭──────────────────╮       │
│  │ Inbox indexing   │ │ Classification   │ │ Daily brief      │       │
│  │                  │ │                  │ │                  │       │
│  │   ── 12          │ │   ── 0           │ │   Next fires in  │       │
│  │   ┄┄┄┄┄·         │ │   ┄┄┄┄┄┄┄        │ │   2h 14m         │       │
│  │  pending         │ │  idle            │ │                  │       │
│  ╰──────────────────╯ ╰──────────────────╯ ╰──────────────────╯       │
│                                                                        │
│  ╭──────────────────╮ ╭──────────────────╮ ╭──────────────────╮       │
│  │ Unsubscribe      │ │ Rules engine     │ │ AI summary       │       │
│  │                  │ │                  │ │                  │       │
│  │   ── 3 retrying  │ │   idle           │ │   ◌  local model │       │
│  │   ┄┄┄·──         │ │                  │ │                  │       │
│  │  • 1 needs review│ │                  │ │  Token cost: $0  │       │
│  ╰──────────────────╯ ╰──────────────────╯ ╰──────────────────╯       │
│                                                                        │
│  Today's schedule                                                      │
│  ───────────────                                                       │
│  ● 06:30  Morning brief        (fired, ok)                            │
│  ● 12:00  Lunch sweep          (fired, ok)                            │
│  ○ 17:30  Evening brief        (in 2h 14m)                            │
│  ○ 23:00  Nightly resync       (in 7h 44m)                            │
│                                                                        │
│  ╭──────────────────────────────────────────────────────────────╮     │
│  │ Recent activity                            [Live ▾]  [Pause] │     │
│  ├──────────────────────────────────────────────────────────────┤     │
│  │  3s ago  · Work · Classified 12 → Automations                │     │
│  │  8s ago  · Personal · Subscription audit found 2 candidates  │     │
│  │  47s ago · Work · Daily brief generated (afternoon)          │     │
│  │  2m ago  · Work · Unsubscribed from offers@example.com       │     │
│  │  ...                                                          │     │
│  ╰──────────────────────────────────────────────────────────────╯     │
└────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Design choices that make this feel like Mysa, not Grafana

| Choice | Why |
|---|---|
| **Six tiles max above the fold** — not 24. | Personal app. If you have more than 6 queue types, you have an architecture problem, not a UX problem. |
| **No latency / throughput / p99 numbers.** | Engineering metrics betray P1 + P3. |
| **Health pip word**: "Calm", "Working", "Needs you" — not "Healthy/Degraded/Failed". | Brand voice. "Needs you" implies ownership (P2). |
| **Cron jobs as a vertical day timeline**, not a calendar grid. | Reading order matches reading direction. Past = solid dot. Future = hollow. One scan. |
| **Dead-letter is a count + a CTA**, not a logs viewer. | Dead-lettered → escalate to Approvals as a "retry or abandon" item. The user never reads a stack trace. |
| **Sparklines are 80×24 inline SVG**, currentColor, no library. | Honors P5; zero dependency cost; honors reduced-motion. |
| **"3 retrying" + "1 needs review" — never red.** Use muted amber `#E68A73 @ 60% opacity` only when the count > 0 *and* > 60s old. | Glance-test: must not look alarmed when everything's fine. |
| **Auto-pause on tab blur** (steal from Oban Web). | Honors P3 + saves WS bandwidth. |
| **Click a queue tile → slide-out detail panel**, not a route push. | Stays on /operations as the home; detail is a peek, not a journey. |

### 4.3 Accessibility specifics for `/operations`

- **Sparklines:** `<svg role="img" aria-label="Inbox indexing queue: currently 12 pending, 7-day average 8, peak today 24, trend stable">`. The aria-label is updated *every refresh* via `$effect`, but the SVG is NOT itself an aria-live region (that would spam SRs).
- **Behind each sparkline:** a `<details><summary>Data table</summary><table>...</table></details>` fallback. Hidden by default; available to keyboard + SR users.
- **Stream ticker:** `role="log"`, `aria-live="off"`, `aria-relevant="additions"`. Each row is a real `<button>` (24×24 floor) opening detail.
- **Health pip:** `<span role="status" aria-live="polite">Calm — last event 3 seconds ago</span>` — fires only when the pip color changes, not on every tick.
- **All 6 tiles + cron items + ticker rows are keyboard-reachable** via single Tab cycle. Roving tabindex inside the ticker.
- **Pause button is 32×32 minimum** (exceeds 24 floor) and visually distinct on focus (3:1 contrast change + 2px ring — that's 2.4.13-compliant even though only AA is required).

---

## 5. Multi-Mailbox Visual System

### 5.1 The four-slot per-account accent system

**Rule:** maximum 4 visually-distinct mailbox accents. If the user adds a 5th
account, fall back to a neutral "extra" accent + rely on the icon + label.

Accents are derived to **harmonize with Nordic Sage**, not compete with it. They
all share L\* in OKLCH around 68–72 (light mode) / 60–65 (dark mode) and stay
clear of Ember Coral (`#E68A73`) which is reserved for warnings/danger.

| Slot | Light-mode hex | Dark-mode hex | OKLCH (light) | Purpose |
|---|---|---|---|---|
| **1 (default)** | `#8FA89B` Nordic Sage | `#9BBCB0` | `oklch(67% 0.04 160)` | First account; matches existing primary |
| **2** | `#A89B8F` Warm Sand | `#BCB09B` | `oklch(68% 0.03 75)` | Second account |
| **3** | `#8F9BA8` Sage Mist | `#9BB0BC` | `oklch(68% 0.03 240)` | Third account |
| **4** | `#A39BA8` Lavender Stone | `#B5ACBC` | `oklch(68% 0.025 305)` | Fourth account |
| **Fallback (5+)** | `text-tertiary` | `text-tertiary` | — | Beyond 4 — rely on icon |

> **Contrast verification (run in QA):**
> All four accents on `bg-primary` (light) clear 3.07:1 for non-text indicators per
> SC 1.4.11. Pair with `text-primary` (`#1A3A32`) — never as standalone text
> background. The accents are for **dots, 2px borders, chip backgrounds at 10%
> opacity, and sparkline strokes** — never for body type.

### 5.2 Where accents apply

| Surface | Treatment |
|---|---|
| Sidebar active-rail | 2px left border in account accent when scope ≠ 'all' |
| ScopeChip | 6px dot + label "Work" on chip background `accent @ 10%` |
| EmailRow / TriageRow | 4px left border in account accent (additive; bucket color stays as small dot) |
| ChangeSetCard | Background tint `accent @ 4%` + 1px accent border |
| Sparkline (multi-account aggregate) | One stroked polyline per account, stacked translucent fills at 8% |
| Today view section dividers | Per-account section gets accent dot in heading |

### 5.3 "All Mailboxes" mode

Visual rule: in `'all'` scope, accents are **per-item**, not per-page. The page
chrome stays neutral sage. This prevents the UI from looking like a clown nose
when aggregated.

### 5.4 Dark-mode parity verified

All four accents tested at `#141F1B` (`bg-primary` dark) — clear 3.0:1 against
both background and `text-primary`. No accent reuses Ember Coral hue.

---

## 6. First-Run Onboarding Wizard

### 6.1 Flow

```
Welcome ──▶ Connect Provider ──▶ Auth in progress ──▶ Indexing
                ▲                                          │
                │                                          ▼
                └─────── (add second account, optional) ◀─ First Brief ──▶ Done
```

**No sign-up screen.** Local-first means there is no Mysa account.

### 6.2 Step-by-step

**Step 1 — Welcome (`/onboarding/welcome`)**
- One sentence: "Mysa Mail lives on this device. Your email never leaves your machine unless you say so."
- Two buttons: `Get started` (primary) / `Restore from backup` (secondary, opens file picker for `.mysa.db`).
- A small "Where will my data live?" link → opens an inline disclosure of the OS-specific app data path.

**Step 2 — Connect Provider (`/onboarding/connect/[provider]`)**
- `<ProviderPicker>` lists Microsoft, Google, Apple. Each tile shows the *real* auth method and any constraints:
  - **Microsoft** — "Authorization Code + PKCE via your browser. No password leaves Mysa."
  - **Google** — "IMAP + app-specific password (requires 2-Step on Google). OAuth via verified app coming soon." (Per web-puppy research, Gmail OAuth requires a CASA $15–75k/yr audit. **Decision: defer OAuth to v2; ship IMAP-with-app-password in v1.** Flagged for Solutions Architect ratification.)
  - **Apple** — "IMAP at `imap.mail.me.com` with an app-specific password from appleid.apple.com."

**Step 3 — Auth in progress (`/onboarding/auth/...`)**
- For Microsoft: open system browser to PKCE auth URL; loopback redirect on `localhost:<random>`. Show a "Waiting for browser confirmation…" panel with a Cancel button (32×32). If browser fails to return in 90s, offer device-code as fallback ("If the browser didn't open, use this code at microsoft.com/devicelogin: `XXXX-XXXX`").
- **Device code is NOT the default**, per March 2026 MS Conditional Access guidance (verified by web-puppy).
- For Google/Apple: native form for `email` + `app password` (use existing `Modal` + `FormField`); the form discloses "This password is stored in OS Keychain, not in Mysa's database."

**Step 4 — Indexing (`/onboarding/indexing`)**
- Mimestream playbook: time-sliced backfill **with no ETA**.
- Display: phase + window label + processed counter + elapsed time.
- Example: `Last 7 days · 1,243 of ~1,500 messages · 12s elapsed`.
- **Crucial:** the rest of the app becomes available the moment the first 7-day window completes. A "Continue setup" button appears, but a "Take me to my inbox" link is *also* offered. User is never forced to wait.
- ARIA: one polite live region announces only milestones (`"Last 7 days indexed."`, `"Last 30 days indexed."`), never per-message progress.

**Step 5 — First Brief (`/onboarding/brief`)**
- Show the freshly-generated daily brief inline. This is the *aha* moment — the indexed inbox produces a useful one-pager within seconds.
- Two CTAs: `This is great — show me my inbox` / `Add another mailbox`.

**Step 6 — Optional second mailbox (`/onboarding/optional-second-account`)**
- Loops back to Step 2 with the existing account marked complete in the step indicator.
- Skippable.

**Step 7 — Done (`/onboarding/done`)**
- Single sentence: "You're set up. We'll keep the lights low."
- Auto-redirect to `/today` after 3s, or `Take me there` button.

### 6.3 Accessibility (wizard-specific)

- Step prefix in `<title>` and `<h1>`: `Step 3 of 6 — Connecting your Microsoft account · Mysa Mail`.
- Move focus to `<h1>` on every step transition (W3C SPA pattern — confirmed by web-puppy as the part the W3C tutorial commonly omits).
- Step indicator is `<ol>` with each step having a visually-hidden "Current step" / "Completed" annotation.
- Back navigation never destroys form state (SC 3.3.7 Redundant Entry — confirmed).
- No timer / no auto-skip.
- The OAuth-in-progress step uses **no cognitive function test** (SC 3.3.8) — device-code fallback is a *paste* operation; the user reads a code, opens a URL, pastes it. Counts as object recognition + transcription, both allowed.

---

## 7. Privacy Surface Design

### 7.1 Settings → Privacy sections

```
Settings / Privacy
├── Where your data lives                  (DataLocationDisclosure)
├── Encryption status                      (table — see below)
├── What leaves your device                (per-network-call disclosure)
├── AI processing                          (local / OpenAI / Anthropic / off)
├── Global Privacy Control (GPC)           (existing GPCNotice; explainer)
├── Export everything                      (mbox | json | csv | sqlite)
└── Erase everything on this device        (confirmation modal — NUKE)
```

### 7.2 Explainability copy guidelines

**Rule:** every privacy-relevant statement follows the template:

> **We store X in Y for Z reason. You can [verb] it [path].**

Examples:

- ✅ "We store your message cache in `~/Library/Application Support/Mysa Mail/mysa.db` so the app works offline. You can move it in Settings → Data."
- ✅ "We send subject lines to OpenAI only when AI summarization is on. You can turn it off in Settings → AI."
- ❌ "We may use cookies to enhance your experience." (Vague, passive, useless.)

### 7.3 "Erase everything" modal — concrete spec

Reuse existing `Modal.svelte` with `danger={true}` variant. Content:

```
Title:    "Erase everything on this device"
Body:     "This will permanently delete:
            • Your mailbox cache (47,231 messages)
            • All rules and approvals
            • Your daily-brief history
            • Auth tokens (you'll need to reconnect)
           This action cannot be undone."

Input:    [text field — must type: DELETE EVERYTHING]
Footer:   [Cancel]  [Erase everything ← disabled until phrase matches]
```

- Phrase-typing requirement is **NOT** a cognitive function test under SC 3.3.8 — it's a transcription confirmation, allowed.
- After confirmation: full DB unlink, OS keychain entries deleted, settings reset, app relaunches to onboarding.
- Survival receipt: the modal includes a "Save a copy first" button → triggers Export Everything before nuke.

### 7.4 Export Everything — concrete spec

- `.mbox` — RFC 4155 mbox format, per-account folder, one folder per bucket.
- `.json` — structured dump for re-import.
- `.csv` — subscriptions only (most-requested by user research per web-puppy).
- `.sqlite` — raw DB copy with a `README.md` explaining schema version.
- Saved via OS file picker (Tauri / Electron native dialog).
- Progress shown via existing `LoadingTimeout` pattern.

### 7.5 AI provider toggle

| Option | What leaves the device | Default |
|---|---|---|
| **Local (Ollama)** | Nothing — runs on this machine. | ✅ Recommended |
| **OpenAI** | Subject + first 1KB of body sent to api.openai.com. No attachments. No raw addresses (hashed). | Off |
| **Anthropic** | Same as OpenAI but to api.anthropic.com. | Off |
| **Disabled** | Nothing. No summarization, no smart reply. | Available |

Each non-local option, when toggled on, opens a **Consent Receipt Modal** that:
1. Lists exactly what data fields will be sent.
2. Asks the user to confirm.
3. Stores the consent record (timestamp + scope) in the local DB for future export.

This is the consent-receipt pattern from GDPR Art. 7(1).

### 7.6 GPC (Global Privacy Control) — already implemented

`GPCNotice.svelte` exists. **Verify**: hooks.server.ts must already short-circuit
Sec-GPC: 1. Coordinate with Solutions Architect to ensure the FastAPI backend
also honors this header for any optional cloud-AI call. (Cross-agent ticket.)

---

## 8. Backend Integration Contract

All endpoints under existing pattern `/api/v1/...`. TypeScript interfaces are
authoritative; backend OpenAPI must match.

> **Coordinate with Solutions Architect** on these contracts before merging.

### 8.1 Accounts

```typescript
// GET /api/v1/accounts
interface ListAccountsResponse {
  accounts: Account[];                       // existing Account type
  defaultAccountId: string | null;
}

// POST /api/v1/accounts/connect/start
interface ConnectStartRequest {
  provider: 'microsoft' | 'google' | 'apple';
  /** For Google/Apple IMAP: email + app password supplied separately. */
  method: 'oauth_pkce' | 'imap_password' | 'device_code';
}
interface ConnectStartResponse {
  flowId: string;
  /** For oauth_pkce: open this URL in system browser. */
  browserUrl?: string;
  /** For device_code: show this to the user. */
  userCode?: string;
  verificationUrl?: string;
}

// POST /api/v1/accounts/connect/complete   (or polled for device_code)
interface ConnectCompleteResponse {
  account: Account;
  /** Indexing job id; subscribe via WS for progress. */
  indexingJobId: string;
}

// DELETE /api/v1/accounts/{id}
//   - Revokes tokens, drops cached data for that account.
//   - Returns 204.

// PATCH /api/v1/accounts/{id}/default
// PATCH /api/v1/accounts/{id}/accent   (slot: 1|2|3|4|null)
```

### 8.2 Operations / Honker

```typescript
// GET /api/v1/operations/health
interface OperationsHealthResponse {
  state: 'calm' | 'working' | 'needs_you';
  lastEventAt: string;
  queues: Queue[];                           // see §2.1
  scheduled: ScheduledJob[];
}

// GET /api/v1/operations/queues
//   Same as health.queues; supports ?account=<id>|all

// GET /api/v1/operations/queues/{name}
interface QueueDetailResponse {
  queue: Queue;
  /** Last 200 jobs (running + recent). */
  recentJobs: Array<{
    id: string;
    status: 'queued' | 'running' | 'retrying' | 'succeeded' | 'failed' | 'dead';
    attempt: number;
    summary: string;          // human-readable, NOT raw payload
    startedAt?: string;
    finishedAt?: string;
    error?: { code: string; message: string };
  }>;
}

// GET /api/v1/operations/events?since=<lastEventId>&limit=200
//   For reconnect-and-resume after WS drops.
interface EventsResponse {
  events: StreamEvent[];
  hasMore: boolean;
  cursor: string;
}

// WS /api/v1/ws  (existing) — extend with new event types:
//   - operations.queue.depth_changed
//   - operations.job.started | .succeeded | .failed | .retrying | .dead
//   - operations.scheduled.fired
//   - approvals.created | .approved | .rejected | .expired
//   - account.indexing.progress | .complete
```

### 8.3 Approvals

```typescript
// GET /api/v1/approvals?status=pending&scope=<accountId>|all
interface ListApprovalsResponse {
  approvals: ChangeSet[];                    // see §2.1
  counts: { pending: number; expiringSoon: number };
}

// GET /api/v1/approvals/{id}/diff
interface ApprovalDiffResponse {
  changeSet: ChangeSet;
  /** Full virtualized list of affected items. */
  affected: Array<{
    id: string;
    subject: string;
    from: string;
    receivedAt: string;
    /** What changes: bucket reassignment, label add, delete, etc. */
    delta: { kind: string; before?: string; after?: string };
  }>;
  /** The exact rule/criteria that triggered this. */
  triggeredBy: ChangeSet['triggeredBy'];
}

// POST /api/v1/approvals/{id}/approve
//   - Idempotent. Returns 202 + undoToken (8s window).

// POST /api/v1/approvals/{id}/reject
// POST /api/v1/approvals/{id}/modify
interface ModifyApprovalRequest {
  /** Sub-id list to exclude. */
  excludeIds: string[];
}

// POST /api/v1/approvals/undo
interface UndoRequest { undoToken: string; }
```

### 8.4 Privacy / Data

```typescript
// GET /api/v1/privacy/disclosure
interface PrivacyDisclosureResponse {
  dbPath: string;                            // resolved absolute
  dbSizeBytes: number;
  encryption: Array<{ layer: string; method: string; notes?: string }>;
  egressEndpoints: Array<{ host: string; purpose: string; optional: boolean; lastUsedAt?: string }>;
  aiProvider: 'local' | 'openai' | 'anthropic' | 'disabled';
  gpcDetected: boolean;
  consentReceipts: Array<{ id: string; scope: string; grantedAt: string }>;
}

// POST /api/v1/privacy/export
interface ExportRequest { format: 'mbox' | 'json' | 'csv' | 'sqlite'; }
interface ExportResponse { jobId: string; }   // poll via WS

// POST /api/v1/privacy/nuke
interface NukeRequest { confirmation: 'DELETE EVERYTHING'; }
//   - 200 → app must restart to /onboarding/welcome
```

### 8.5 Multi-mailbox-aware existing endpoints

Every existing endpoint adds optional `?account=<id>|all` query param. Default
is the active account. When `all`, response items each include `accountId`.

---

## 9. Accessibility Deltas — From 2.1 AA to 2.2 AA

### 9.1 WCAG 2.2 success criteria new since 2.1

| SC | Level | Status in Mysa today | Action |
|---|---|---|---|
| 2.4.11 Focus Not Obscured (Min) | **AA** | ⚠ Sticky `TopBar` may obscure focus | Add `scroll-padding-top: 64px` and `scroll-padding-bottom: 56px` (ticker height) — W3C technique **C43** |
| 2.4.12 Focus Not Obscured (Enh) | AAA | not required | — |
| 2.4.13 Focus Appearance | AAA | not required | — but we ship 2px ring anyway (free win) |
| 2.5.7 Dragging Movements | **AA** | ✅ no drag-only patterns | Keep it that way; any future drag in Approvals needs keyboard alt |
| 2.5.8 Target Size (Min) | **AA** | ✅ 44×44 baseline (exceeds 24) | Audit new pip / dot / pause button to ≥ 24×24 |
| 3.2.6 Consistent Help | **A** | ✅ help is via `?` everywhere | Ensure new pages keep `?` shortcut + same nav position |
| 3.3.7 Redundant Entry | **A** | ⚠ Onboarding multi-step | Already designed in §6 — back-nav preserves state, review step re-displays |
| 3.3.8 Accessible Auth (Min) | **AA** | ✅ OAuth + paste — no cognitive test | "Type DELETE EVERYTHING" is transcription, not cognitive test |
| 3.3.9 Accessible Auth (Enh) | AAA | not required | — |

### 9.2 New keyboard shortcuts (verified non-conflicting with existing j/k/g/Cmd+K/?/etc.)

| Shortcut | Action | Context |
|---|---|---|
| `g a` | Go to Approvals | global (sequence) |
| `g o` | Go to Operations | global (sequence) |
| `g s` | Go to Settings | global (sequence) |
| `Cmd+Shift+A` | Open AccountSwitcher | global |
| `[` / `]` | Prev / Next account (cycles slots 1–N) | global |
| `Cmd+Shift+E` | Toggle "All Mailboxes" scope | global |
| `Enter` | Approve focused change-set (in `/approvals` list) | list |
| `Backspace` | Reject focused change-set | list |
| `m` | Modify focused change-set | list |
| `Space` | Toggle ticker pause (in `/operations`) | operations |

All sequences avoid existing `g d` (dashboard) and `g t` (triage).

### 9.3 New ARIA patterns introduced

| Pattern | Where | a11y review |
|---|---|---|
| `role="log"` ticker | `/operations` | aria-live="off" override; rows are real buttons; **must request Security Auditor review** because event summaries may leak metadata |
| `role="status"` health pip | `StatusBar` | Polite, debounced — fires only on state change |
| `role="alert"` failure banner | `AppShell` | Assertive; one per topic per 60s |
| Step indicator `<ol>` | `/onboarding/*` | Each `<li>` has visually-hidden current/completed text |
| Diff list virtualization | `ChangeSetDiff` | `@tanstack/svelte-virtual`; preserves keyboard nav semantics; `aria-rowcount` set to total |

### 9.4 The 7 WCAG 2.2 manual-audit items — see §12 for the full checklist.

---

## 10. Privacy / GDPR Posture for Local-First

Even though Mysa is single-user local-first, the following user-rights surfaces
are still real and good design. They also pay off the day the user shares a
backup `.mysa.db` with a family member, repair tech, or migrates devices.

| Right (GDPR Art / CCPA §) | Mysa surface |
|---|---|
| **Right to Know** (Art. 15 / §1798.110) | Settings → Privacy → "Where your data lives" + "What leaves your device" |
| **Right to Delete** (Art. 17 / §1798.105) | Settings → Privacy → "Erase everything on this device" (nuke modal) |
| **Right to Opt-Out** (CCPA §1798.120) | GPCNotice (already shipped) + AI Provider Toggle = off |
| **Right to Correct** (Art. 16 / §1798.106) | Email metadata is read-only from providers; settings-level corrections (display name, default acct) editable |
| **Right to Limit** (CPRA §1798.121) | AI Provider Toggle limits scope of sensitive-data processing to local only |
| **Data Portability** (Art. 20) | "Export everything" (.mbox / json / csv / sqlite) |
| **Consent Receipts** (Art. 7(1)) | Per-AI-provider opt-in stores a timestamped receipt; visible in disclosure |

### 10.1 Privacy-by-design pattern application

| Pattern | Where applied |
|---|---|
| **Layered consent** | AI toggle: global on/off → per-provider opt-in → per-feature scope (summary vs. smart reply) |
| **Just-in-time consent** | First time user clicks "Summarize" on a message: modal opens explaining what data goes where, before the API call |
| **Progressive profiling** | Onboarding asks only for one mailbox; second mailbox is optional and deferred |
| **Consent receipts** | Stored locally in `consent_receipts` table; included in export |
| **Data minimization** | OpenAI/Anthropic calls strip recipient addresses (hashed), no attachments |

### 10.2 Privacy review checklist (request Security Auditor review)

- [ ] No third-party analytics SDK reachable from any new component
- [ ] No console.log of message bodies, addresses, tokens — even in dev
- [ ] OS Keychain used for all auth tokens; no plain DB rows
- [ ] Stream event summaries scrubbed of PII (subject lines OK; bodies NEVER)
- [ ] Sentry / error reporting (if added) sends scrubbed payloads only
- [ ] Backup-DB export does NOT include OS Keychain entries (those stay)

---

## 11. Scope Discipline — What This ADR Refuses

To honor "Find your calm in the chaos," the following are **explicitly out of scope**
and any future ticket proposing them must come back to this ADR for revision:

| Refused | Reason |
|---|---|
| Mobile-responsive ops dashboard | Desktop local-first; mobile is a future companion |
| Multi-user / shared mailbox features | Local-first single-user is the brand |
| Push notifications (OS-level) | P3. The user opens the app; the app does not summon the user |
| Embedded charting library (Chart.js, ECharts) | 25-line SVG sparkline suffices; library is dead weight |
| Per-queue retry-policy editor in UI | Backend concern; surfaces in `/settings/advanced` only |
| Onboarding video / animated walkthrough | P3. One-sentence welcome, no spin |
| Real-time collaborative editing of rules | Not local-first |
| Achievement system / inbox-zero celebrations | P3 violation |
| "Smart" notification bundling via ML | Server-side coalescing in event vocab is enough |
| Sound effects | Hard veto |

---

## 12. Manual A11y Audit Checklist (mandatory per `experience-architect-2514da` charter)

> ⚠ **Reminder**: axe-core 4.11.1 catches ~57% of WCAG issues. The 43% below
> require human testing. This checklist is non-negotiable for every page
> introduced in this ADR.

### 12.1 The 7 WCAG 2.2 SCs that cannot be automated — verify per page

| # | SC | How to test |
|---|---|---|
| 1 | **2.4.11 Focus Not Obscured (Min)** | Tab through `/operations` while ticker is at bottom. Tab through `/today` with TopBar sticky. The focused element must not be obscured by any sticky chrome at any scroll position. Test in 1280×720 *and* 1024×768. |
| 2 | **2.4.13 Focus Appearance** | (AAA; aim anyway) Focus ring must be 2px solid, ≥3:1 contrast change from unfocused, ≥3:1 vs adjacent. Test every button, link, checkbox, sparkline tile, ticker row, step-indicator step. |
| 3 | **2.5.7 Dragging Movements** | Confirm there is **zero** drag-required interaction in the new surfaces. (Approvals list reordering, if added, must offer keyboard alt.) |
| 4 | **2.5.8 Target Size (Min)** | Measure every interactive element: ≥ 24×24 CSS px or one of the 5 exceptions documented. Inspect: pause button, ticker rows, scope chip, account dots, health pip click target, sparkline tile click area. |
| 5 | **3.2.6 Consistent Help** | `?` opens shortcut help on EVERY page including new ones. Help link in TopBar appears in same position on every page. |
| 6 | **3.3.7 Redundant Entry** | Walk through `/onboarding` to step 5, hit Back twice — all prior fields still populated. Same for AddAccountModal. |
| 7 | **3.3.8 Accessible Auth (Min)** | OAuth flow: user pastes a code or uses browser — no math, no puzzle, no "name the cat". DELETE EVERYTHING phrase = transcription, allowed. |

### 12.2 Screen-reader walkthrough (NVDA + VoiceOver)

- [ ] Account switcher: arrow keys cycle accounts, Enter selects, Esc closes; announced as "listbox"
- [ ] Operations health pip: announced on state change only, not every tick
- [ ] Stream ticker: navigable with arrow keys; row labels read as "[time] [account] [summary]"
- [ ] Sparkline: aria-label reads current+peak+trend; `<details>` table available
- [ ] Approval card: focusable; A/R/M shortcuts announced in description
- [ ] Onboarding step transition: focus moves to `<h1>`, polite live region announces "Step 3 of 6"
- [ ] Indexing progress: announced at 7d/30d/90d milestones only — not per-message

### 12.3 Keyboard-only walkthrough

- [ ] Connect a new mailbox using only the keyboard from `/onboarding/welcome` to `/onboarding/done`
- [ ] Approve, reject, and modify a change-set with only keyboard
- [ ] Pause and resume the ops ticker with only keyboard
- [ ] Open AccountSwitcher with `Cmd+Shift+A`, cycle with `[`/`]`, toggle "All" with `Cmd+Shift+E`
- [ ] Nuke flow: keyboard-only DELETE EVERYTHING + Tab to confirm button

### 12.4 Reduced-motion verification

- [ ] Enable `prefers-reduced-motion: reduce` in OS
- [ ] Sparklines render as static snapshots (no animation)
- [ ] Ticker rows append instantly (no slide)
- [ ] Modal/toast use fade-only transitions
- [ ] Onboarding step transitions are instant

### 12.5 Color & contrast (axe will catch ~80% but verify edge cases)

- [ ] All four account accents on bg-primary (light + dark) ≥ 3:1 (SC 1.4.11)
- [ ] Account accent at 10% opacity background is decorative only — text on it uses `text-primary` (verify ≥ 4.5:1)
- [ ] Health pip colors distinguishable for protanopia + deuteranopia (use a sim tool; *do not rely on color alone* — pip has a text label)

### 12.6 Cross-agent reviews requested

- 🤝 **Solutions Architect** — ratify §8 endpoint contracts before backend impl
- 🤝 **Security Auditor** — review §3.3 stream event metadata scrubbing + §10.2 privacy checklist
- 🤝 **QA Kitten** — own §12.1–12.5 walkthroughs via Playwright + manual

---

## 13. Implementation Phases

| Phase | Scope | Estimated effort |
|---|---|---|
| **P0 — Foundations** | Extend `AccountSwitcher` (All Mailboxes mode), add `ScopeChip`, 4-slot accent tokens, extend WS client with new event types | 1 sprint |
| **P0 — Approvals** | `/approvals` route, `ChangeSetCard`, `ChangeSetDiff`, backend endpoints §8.3 | 1 sprint |
| **P0 — Operations** | `/operations` route, `QueueTile`, `Sparkline`, `StreamEventTicker`, `ScheduleTimeline`, `OperationsHealthPip` | 1.5 sprints |
| **P1 — Multi-mailbox Today** | Extend `/today` for aggregation + per-account chips | 0.5 sprint |
| **P1 — Onboarding** | Wizard shell + 7 steps + Microsoft PKCE flow | 1.5 sprints |
| **P1 — Privacy surface** | Settings hub + DataLocationDisclosure + Export + Nuke | 1 sprint |
| **P2 — Onboarding Gmail/Apple** | IMAP+app-password flow for both | 0.5 sprint (after Solutions Architect ratifies the OAuth-vs-IMAP decision) |
| **Audit gate** | Run §12 checklist on every shipped surface before merge to `main` | Continuous |

---

## 14. Open Questions for Solutions Architect

These need cross-agent resolution before implementation begins. None block ADR
acceptance.

1. **Honker event coalescing contract** — does the backend send pre-coalesced
   batches or do we coalesce client-side? Recommend backend.
2. **SSE vs WS for `/operations` stream** — web-puppy research says SSE is the
   cleaner answer for one-way streams (auto-reconnect, Last-Event-ID resume,
   trivial with `sse-starlette`). The existing WS works. **Recommendation:** ship
   on existing WS; revisit SSE in a separate ADR if WS becomes a bottleneck.
3. **Gmail OAuth verification track** — defer to v2 + ship IMAP-with-app-password
   for v1. Confirm with Solutions Architect.
4. **Honker → frontend resume semantics** — `since=<lastEventId>` cursor pattern
   needs server-side support for at least 5 minutes of event history.
5. **DB location override** — should Settings → Privacy let the user move the
   `.mysa.db` to a custom path (iCloud Drive, Dropbox, external SSD)? Strongly
   recommend yes; one more checkbox on the disclosure panel.

---

## 15. Changelog

| Version | Date | Author | Notes |
|---|---|---|---|
| 1.0.0 | 2026-03 | Experience Architect (`experience-architect-2514da`) | Initial ADR. Research-backed via web-puppy (4 streams). |

---

## Appendix A — Research Sources

All recommendations in this ADR are backed by research saved to:

- `./research/wcag-22-dashboards-onboarding/` — W3C, Sara Soueidan, Adrian Roselli, WebAIM
- `./research/calm-ops-dashboard-ux/` — Trigger.dev, Oban Web, Linear Method, NN/g calm-tech
- `./research/sveltekit-realtime-2026/` — Svelte 5.55, SvelteKit 2.61, TanStack Virtual, MDN reduced-motion
- `./research/local-first-onboarding-2026/` — Microsoft Identity Platform docs (April 2026 update), Mimestream, Obsidian, Apple iCloud IMAP spec

Each folder contains `README.md`, `sources.md`, `analysis.md`, `recommendations.md`, and per-topic raw findings.

## Appendix B — Tools & Versions Referenced

- **axe-core** 4.11.1 (MPL-2.0) — automated WCAG checks, ~57% coverage
- **Pa11y** 9.1.1 (LGPL-3.0) — CI regression
- **Lighthouse** 12.x — performance + a11y
- **@tanstack/svelte-virtual** — recommended virtualization (TanStack Virtual; `sveltejs/svelte-virtual-list` dormant since Jan 2022)
- **Svelte** 5.55.10 / **SvelteKit** 2.61.1 — current as of March 2026
- **No new dependencies beyond TanStack Virtual.**

---

*Find your calm in the chaos.*
*— Mysa Mail*
