# Mysa Mail — Architectural Recommendations

Compiled by `web-puppy-445dc1` for the 2026 UX architecture review.
Project context: SvelteKit + FastAPI email-triage SPA absorbing a static-HTML daily-briefing product. WCAG 2.1 AA today; targeting WCAG 2.2 AA. 320–1024px responsive. Microsoft 365 OAuth via MSAL. 12+ pages, command palette, undo system already in place.

Recommendations are prioritised P0 (do now) → P3 (nice-to-have).

---

## P0 — Do these before merging the briefing product

### R1. Make the briefing surface a route, not an absorbed static blob (Topic 2)
Build `/today` as a SvelteKit `+page.svelte` that hydrates from the existing `/api/v1/brief` endpoint. Pre-cache the JSON response with **Cache First + background refresh** (web.dev pattern). This gives you:
- Instant first-paint on cold launch (the static HTML's main virtue).
- Offline access (the static HTML's main weakness if hosted separately).
- Single design-system styling (Nordic Sage palette consistent with the rest).
- Native badging + push notification hooks (impossible from static HTML).

### R2. Service-worker caching strategy matrix (Topic 2)
Adopt this strategy table in `web/src/service-worker.ts` (or via Workbox):
| URL pattern | Strategy | Cache name |
|------------|----------|------------|
| `/`, `/manifest.webmanifest`, app-shell HTML | Network First with 2s timeout, fallback to Cache | `mysa-shell-v{N}` |
| `/_app/immutable/**` (hashed bundles) | Cache First, indefinite | `mysa-static-v{N}` |
| `/api/v1/brief`, `/api/v1/triage/queue` | Network First with 1s timeout | `mysa-data-v{N}` |
| `/api/v1/messages/*` (read) | Stale While Revalidate | `mysa-data-v{N}` |
| `/api/v1/**` (POST/PATCH/DELETE) | Network Only | (none) |
| OAuth callbacks (`/auth/**`) | Network Only | (none) |
| Avatar + attachment thumbnails | Stale While Revalidate, max-age 1 day | `mysa-images-v{N}` |
**Critical**: namespace caches with a user-id hash (e.g., `mysa-data-${userIdHash}-v3`) and purge on logout to prevent cross-account leakage. The app shell can stay user-agnostic.

### R3. Honor GPC server-side and surface it (Topic 4)
At the FastAPI middleware layer, inspect `Sec-GPC: 1`:
```python
@app.middleware("http")
async def gpc_middleware(request, call_next):
    request.state.gpc = request.headers.get("sec-gpc") == "1"
    response = await call_next(request)
    return response
```
Persist the flag against authenticated users. Publish `https://mysa.app/.well-known/gpc.json` returning `{"gpc": true, "version": 1, "lastUpdate": "2026-XX-XX"}`. In the Settings → Privacy page, surface a status row using a server-rendered Svelte component:
> 🛡️ **Global Privacy Control: respected** — your browser sent a "Do Not Sell or Share" signal and we've honored it. (Mysa Mail does not sell or share your data with third parties regardless.)
This costs ~6 dev-hours and provides material trust uplift, *especially* for any future B2C expansion. It is also legally required for any user resident in CA, CO, CT, or NJ as of January 15, 2025 (per globalprivacycontrol.org).

### R4. WCAG 2.2 AA gap audit (Topic 3)
The README claims WCAG 2.1 AA. Run a focused audit against the seven 2.2 manual criteria using `raw-findings/topic3-wcag22-manual.md` as the checklist. Highest-risk items for Mysa:
- **2.4.11 Focus Not Obscured** — the sticky `<TopNav>` likely hides focused links at the bottom of long lists. Apply `scroll-padding-top: <navHeight>px` to the scroll container (CSS technique C43).
- **2.4.13 Focus Appearance** — verify `:focus-visible` styles meet 2px thickness + 3:1 contrast in BOTH light AND dark mode. The Spruce Deep `#1A3A32` outline works on Paper Cream `#F7F5EF`, but verify against zinc-toned dark surfaces.
- **2.5.8 Target Size** — README states 44×44 minimum. Spot-check icon-only buttons in dense list rows (receipts, automations) — easy to accidentally render <24×24 with tight CSS.
Other criteria are likely already passing.

---

## P1 — Do these in the same sprint as the briefing absorption

### R5. Web Push: ship installed-PWA-only, double-permission UX (Topic 1)
Architecture:
- Backend: VAPID keypair stored in Vault/AWS Secrets Manager. New endpoints: `POST /api/v1/push/subscribe` and `DELETE /api/v1/push/unsubscribe`. Backend stores `{user_id, endpoint, p256dh, auth, ua, created_at, last_seen, last_404_at}` and prunes endpoints that returned 410 Gone.
- Frontend SW handles `push` event → `showNotification()` with one of three categories: **URGENT** (interrupting), **DAILY_BRIEF** (one per day, ~7am local), **AUTOMATION_NEEDS_REVIEW** (digested, max one per 6h).
- **Permission request UX (mandatory)**: never prompt on page load. Use the **double-permission pattern** (web.dev Permission UX, Matt Gaunt). First, in our own UI, show a Svelte modal with: title "Get a calm daily nudge?", body explaining exactly what we'll send (3 categories above), and two buttons: "Yes, enable" / "Not now". Only on "Yes" do we call `Notification.requestPermission()`. The native browser prompt is permanent-block-on-deny, so we MUST filter out users who would say no.
- **iOS-only step**: detect `navigator.standalone === false` AND iOS UA → render an instructional sheet ("To enable notifications: tap Share → Add to Home Screen, then open from there") instead of the permission prompt.
- Surface unsubscribe in Settings → Notifications. Per-category toggles (URGENT / DAILY_BRIEF / AUTOMATION_REVIEW) — addresses NN/g mistake #4 (irrelevant content) and #5 (hidden off-switch).

### R6. Mobile triage redesign for 375px (Topic 5)
Adopt the convergent pattern observed across Hey/Superhuman/Spark/Apple Mail/Gmail:
- **Per-item swipe** is reserved for ONE primary action per direction. Recommendation given Mysa's bucket model: swipe-right = "Archive to bucket"; swipe-left = "Snooze / Read Later". Both must show an immediate undo toast (NN/g mandate).
- **Bulk action mode**: long-press on a row OR tap the leading avatar/checkbox enters multi-select. While in mode, show a **persistent bottom action bar** (thumb-zone-friendly per Hoober) with: count, [Archive], [Bucket...], [Delete], [More], [Cancel]. The bottom-bar choice (vs. Gmail's top-bar) is justified by Hoober's 49% one-handed usage stat — the bottom-half of a 375px-wide screen is the natural thumb zone.
- **Card density on 375px**: 2-line rows minimum (sender + subject), 64px row height, with a third inline meta line (time + bucket badges) using lighter weight/color. Keep it scannable; do not try to also fit preview text on this width.
- **Briefing card** lives in a non-scrolling, dismissable card at the very top of `/today`, NOT interleaved with the queue. Don't cross the streams.
- **Drag-and-drop bucket reassignment must NEVER be the only path** (WCAG 2.5.7). If you add a Kanban view (current README hints at "Buckets" page), include a "Move to..." menu on each card.

### R7. Notification design rules from NN/g (Topic 1)
Apply per category:
- **URGENT**: title = sender, body = subject (truncated 60ch). Action button: "Open". No sound override — respect Focus mode.
- **DAILY_BRIEF**: title = "Your morning brief — {N} important items". Body = top-3 sender names. Tap → `/today`. Sent ONCE per local 7am, never burst (NN/g mistake #3). Use the `tag` option so multiple briefs collapse to one notification.
- **AUTOMATION_NEEDS_REVIEW**: digest format. Don't send per-item; aggregate into a 6-hour window. Title: "{N} automations need review".
- Provide deep-link routing in the SW `notificationclick` handler.

---

## P2 — Within the next quarter

### R8. Install-prompt UX (Topic 2)
- Capture the Chromium `beforeinstallprompt` event; defer it. Show YOUR install CTA after the user has completed at least one triage decision (value-proposition pattern). Don't prompt on first load.
- For iOS users, render a tasteful "Install Mysa" banner (auto-dismissed for 30 days after dismissal) that opens an instructional modal with an animated GIF/Lottie of the Add-to-Home-Screen flow.
- Add `manifest.shortcuts` for "Triage", "Today", "Receipts" — works on Android installed PWAs, gracefully degrades elsewhere.

### R9. Manual A11y procedure baked into CI/QA (Topic 3)
Append the WCAG 2.2 7-criterion test matrix from `raw-findings/topic3-wcag22-manual.md` to `web/QA_CHECKLIST.md`. Make it part of the pre-release sign-off. Schedule a once-per-quarter manual audit by an external auditor (or internal rotation). Automated axe-core remains in CI but is explicitly insufficient for these seven.

### R10. Remove any Topics API / Privacy Sandbox bets (Topic 4)
Audit `mysa_mail/` and `web/src/` for any usage of:
- `document.featurePolicy` mentions of `browsing-topics`
- Any HTTP `Permissions-Policy: browsing-topics=*`
- Any FLEDGE / Protected Audience integration
Likely none (Mysa is not ad-funded), but verify and remove. Per the April 22, 2025 Google announcement, these technologies are de-emphasised; the third-party-cookie phase-out they were meant to bridge is no longer happening in Chrome.

---

## P3 — Future / monitor

- **Watch for**: post-April-2025 Privacy Sandbox roadmap update from Google (URL: https://privacysandbox.google.com/news). Currently the strategic intent is unclear.
- **Watch for**: any 2025-2026 NN/g or Baymard mobile-thumb-reach update. Hoober's 2016 numbers are likely conservative for modern 6.7"+ devices.
- **Watch for**: WCAG 3.0 — currently in working-draft. AA conformance under 2.2 remains the regulatory floor for the foreseeable future (EU EAA enforcement began June 2025).
- **Consider** Periodic Background Sync for the daily brief refresh on Android installed PWAs only (it's a positive enhancement; iOS users will fall back to push-driven refresh).
- **Consider** WebAuthn / passkey login as an additional path for 3.3.8 robustness and reduced phishing risk.

---

## What we explicitly recommend AGAINST

- ❌ **Implementing Notifications Triggers / declarative scheduled local notifications** — never shipped in any browser; Chromium origin trial expired without standardisation. Use server-driven push.
- ❌ **Relying on Background Sync for briefing refresh** — Safari/iOS unsupported; will silently fail for ~half your audience.
- ❌ **Caching authenticated API responses without per-user namespacing** — leaks data across accounts on shared devices.
- ❌ **Asking for notification permission on the first page load** — guaranteed permanent-block from many users; named as the canonical bad pattern by web.dev.
- ❌ **Building bucket-reassignment as drag-only** — WCAG 2.5.7 violation.
- ❌ **Architecting around third-party cookie deprecation** — Google reversed this April 22, 2025.
- ❌ **Hosting `/today` (the absorbed briefing) on a separate origin** — splits cookies, splits push subscriptions, splits cache, splits service-worker scope. Subdomain or path-prefix on the same origin only.

---

## Effort summary

| Recommendation | Effort | Priority | Dimension impacted |
|----------------|--------|----------|-------------------|
| R1 Today route | 8-16h | P0 | Compat, Maintenance |
| R2 SW strategy matrix | 16-24h | P0 | Optimization, Security |
| R3 GPC handling | 6-8h | P0 | Compliance, Trust |
| R4 WCAG 2.2 audit | 16-32h QA | P0 | Compliance |
| R5 Web Push system | 40-60h | P1 | Engagement, Security |
| R6 Mobile triage redesign | 80-160h | P1 | Core UX |
| R7 Notification rules | included in R5 | P1 | Trust |
| R8 Install prompt UX | 16-24h | P2 | Engagement |
| R9 A11y in QA process | 8h once + recurring | P2 | Compliance |
| R10 Sandbox audit | 4h | P2 | Hygiene |

Total P0+P1: ~150-280 dev-hours. P2: ~30-40h. Frame as a one-quarter focused effort with a separate accessibility audit cycle.
