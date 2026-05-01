# Multi-Dimensional Analysis

Analyst: `web-puppy-445dc1`. Project context: Mysa Mail — SvelteKit + FastAPI email-triage SPA absorbing a static-HTML daily-briefing product, 2026 UX architecture review.

## Dimension 1 — Security

| Topic | Concern | Severity |
|-------|---------|----------|
| Web Push | Endpoint URLs are capability URLs — leakage = 3rd-party can spam your users. Store them server-side only; CSRF-protect any subscription mutation route. (MDN Push API explicitly warns.) | HIGH |
| Web Push | VAPID keypair management — rotate procedures? Apple Push routing requires `*.push.apple.com` egress allowlist. | MED |
| PWA service worker | Service workers run with full origin privileges. Buggy fetch handlers can serve corrupted HTML. Use Workbox or thoroughly test. | HIGH |
| PWA caching | Caching authenticated API responses risks cross-account leakage if a user logs out / switches account. **Always key on user/session and purge cache on logout.** | HIGH (Mysa-specific) |
| WCAG 3.3.8 | If you ever block paste in MFA fields you both fail WCAG and increase password reuse. Don't. | MED |
| GPC | Honoring GPC requires server-side handling — easy to mis-implement (e.g., honor on browser-A but not browser-B if signal is inspected client-side only). Inspect at edge / API gateway. | MED |
| Privacy Sandbox / Topics | Less relevant now (deprecated). If you previously enabled Topics observation in your origin, opt out. | LOW |

## Dimension 2 — Cost

| Topic | Cost factor | Estimate |
|-------|-------------|----------|
| Web Push | Mozilla Push Service & FCM are free at any sane scale. Apple APNs is free (no Apple Developer Program fee for web). VAPID key generation: one-time. **Ongoing cost: storage of subscription records + retry/cleanup of stale endpoints.** | LOW |
| PWA service worker hosting | Static SW file from your CDN/edge — negligible. | LOW |
| PWA caching | Bandwidth savings (cached assets not re-fetched) — net positive. | NEGATIVE (saves money) |
| WCAG 2.2 manual audit | Estimated 16-32 hours of manual QA per major release (the seven criteria here). Add screen-reader testing for full AA. | MED |
| GPC implementation | Server header inspection: trivial. Honor logic depends on whether Mysa actually sells/shares data — likely NO, so trivial. UX surface: ~4-8 dev hours. | LOW |
| Mobile UX redesign | This is the largest cost vector. Redesigning triage for 375px with proper bulk-action patterns is a 2-4 week design + 4-8 week implementation effort, depending on Mysa's current state. | HIGH |

## Dimension 3 — Implementation Complexity (per topic, 1-5)

| Topic | Complexity | Notes |
|-------|-----------|-------|
| Web Push (Android/desktop installed-PWA) | 3 | Standard SW + PushManager + VAPID + backend endpoint registry. Workbox helps. |
| Web Push (iOS) | 3 | Same APIs, but you must educate users to "Add to Home Screen" first. UX flow is the hard part, not the code. |
| PWA install prompt | 3 | Cross-browser: handle Chromium beforeinstallprompt + iOS instructional fallback + manifest declarations + icon set. |
| Offline-first caching for mail | 4 | Email is per-user, mutates frequently, has read/unread state — careful invalidation logic and per-user cache namespacing required. |
| WCAG 2.2 manual criteria | 2 | Mostly QA process work, not engineering. Some CSS work for 2.4.13 focus styles and 2.4.11 scroll-padding. |
| GPC server handling | 1 | Header inspection + boolean flag + privacy-page UI. Trivial. |
| Mobile triage redesign (bulk actions, thumb-zone) | 4 | Cross-cutting refactor of the Triage page; needs interaction-design spec and svelte component rewrites. |

## Dimension 4 — Stability / Maturity

| Tech | Maturity | Risk |
|------|----------|------|
| Push API | Baseline Widely Available since March 2023. Mature spec. | LOW |
| beforeinstallprompt | Chromium-only proprietary; "Limited availability" per MDN. Won't get worse but won't reach Safari. | LOW (architectural) |
| Service Workers + Cache Storage | Fully Baseline; mature. | LOW |
| WCAG 2.2 | W3C Recommendation since Oct 2023. WCAG 3.0 still in working-draft status; AA is the regulatory floor in EU (EAA, June 2025) and in many state-level US laws. | LOW |
| GPC | W3C work item Nov 2024; spec stable; legal momentum strong (4-state legal mandate, joint enforcement sweeps). | LOW (architectural risk that 4 jurisdictions becomes 14+ within review horizon) |
| Privacy Sandbox / Topics | Effectively de-prioritised by Google as of Apr 22, 2025. **Don't build on it.** | HIGH (deprecation risk for any existing integration) |

## Dimension 5 — Optimization / Performance

- **Cache First** for app shell, fonts, hashed JS/CSS bundles → near-instant TTI on repeat visits and offline.
- **Network First (with timeout)** for `/api/v1/triage/queue` and `/api/v1/brief` → freshness with offline fallback.
- **Stale While Revalidate** for avatars and rendered briefing snippets — these can be slightly stale without harm.
- **Network Only** for POST/PATCH/DELETE (triage decisions, rule mutations) and OAuth callbacks.
- **Cache Only** for offline-error pages, localised microcopy.
- **Pre-cache the daily-briefing JSON on app start** so the "Today" surface renders instantly even on cold boot offline.

## Dimension 6 — Compatibility (Mysa specifics)

| Feature | Chrome/Edge desktop | Chrome Android | Safari macOS | Safari iOS | Firefox | Notes |
|---------|--------------------|--------------------|--------------|------------|---------|-------|
| Push API | ✅ | ✅ | ✅ (16.1+) | ✅ (16.4+, **PWA only**) | ✅ | |
| beforeinstallprompt | ✅ | ✅ | ❌ | ❌ | ❌ | Build manual fallback for Safari/iOS. |
| Background Sync | ✅ | ✅ | ❌ | ❌ | ❌ | Don't depend on it. |
| Periodic Background Sync | ✅ (with permission) | ✅ | ❌ | ❌ | ❌ | Don't depend on it for briefing refresh. |
| Badging API | ✅ | ✅ (PWA) | ✅ | ✅ (16.4+, PWA) | ❌ | Use for unread count. |
| Manifest `shortcuts` | ✅ | ✅ | ❌ | ❌ | ❌ | Nice-to-have. |
| GPC reading (`Sec-GPC` header) | ✅ (Chrome flag/extension) | ✅ | ✅ (Safari sends in some configs) | ✅ | ✅ (default in some configs) | Server-side inspection works regardless. |

## Dimension 7 — Maintenance / Long-term

- **Service worker versioning is the biggest maintenance footgun.** Bake a `SW_VERSION` constant into the file and use `caches.delete()` for old versions on activate.
- **Push subscription records go stale.** Implement a server-side cleanup that removes endpoints which return 410 Gone or 404. Apple's APNs is particularly aggressive about expiring inactive subscriptions.
- **WCAG 2.2 manual audit** must be re-run on every major UI change. Bake the 7-criterion checklist (raw-findings/topic3-wcag22-manual.md table at the bottom) into `web/QA_CHECKLIST.md`.
- **GPC** — once implemented, low maintenance. Just keep `.well-known/gpc.json` `lastUpdate` current.
- **Privacy Sandbox** — actively *remove* any integrations you may have had; Google's roadmap is unclear and the cookie-deprecation premise is gone.
