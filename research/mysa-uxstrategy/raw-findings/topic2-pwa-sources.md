# Topic 2 — PWA in 2026: Raw source extracts

## S1. MDN — Window: beforeinstallprompt event
URL: https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeinstallprompt_event
Last modified: May 2, 2025.
Status flag: **Limited availability** — "not Baseline because it does not work in some of the most widely-used browsers" (i.e., Safari/Firefox don't fire it).
Spec: Manifest Incubations (proprietary Chromium API).

Pattern (verbatim from MDN example):
1. `addEventListener('beforeinstallprompt', e => { e.preventDefault(); installEvent = e; showInstallButton(); })`
2. On user click of YOUR button: `await installEvent.prompt(); installEvent = null; hideButton();`

**Key implication for Mysa**: You must hand-build a Safari/iOS install flow (instructional tooltip — "Tap Share → Add to Home Screen") because no event fires there. Chrome/Edge/Samsung Internet/Brave on Android use beforeinstallprompt.

## S2. web.dev — Learn PWA: Caching
URL: https://web.dev/learn/pwa/caching
Cache Storage API is exposed via `caches.open(name)` and accessible from window, service worker, and other workers. Must be on HTTPS.
**Cache-naming guidance**: prefix per-PWA when sharing an origin (cache storage and eviction is **per-origin, not per-PWA**). For Mysa absorbing the briefing product on the same origin, this matters — name caches like `mysa-mail-v3`, `mysa-brief-v1`.
Opaque (cross-origin) responses: cache.add()/addAll() fail if any single cross-origin asset returns non-2xx; opaque entries inflate quota arbitrarily (Chrome reports them as ~7MB regardless of real size).

## S3. web.dev — Learn PWA: Serving (caching strategies)
URL: https://web.dev/learn/pwa/serving
The five canonical strategies, with verbatim semantics:
- **Cache First** — fastest, prioritises performance over freshness. Good for: app shell, fonts, icons, immutable hashed assets.
- **Network First** — prioritises freshness, falls back to cache. Good for: index.html, API responses where the user must see the latest state.
- **Stale While Revalidate** — return cached immediately; fetch in background; replace cache for next request. Good for: avatars, attachment thumbnails, "recently used" lists. **Note caveat: user only sees the new version on the *next* request — not ideal for the actively-viewed message list.**
- **Network Only** — bypass cache entirely. Right answer for: mutating actions (POST/PATCH/DELETE), token exchange, OAuth callbacks.
- **Cache Only** — pre-populated, never goes to network. Good for: localised strings, embedded reference docs.

**Network-first with timeout fallback** is named as a "custom strategy" pattern — directly applicable to email triage where you want fresh data but must not block forever.

## S4. MDN — Push API (cross-reference for PWA)
URL: https://developer.mozilla.org/en-US/docs/Web/API/Push_API
Push API is **Baseline Widely Available** since March 2023.
On iOS this is contingent on PWA install (see Topic 1).

## S5. iOS PWA storage / install constraint context (synthesised; flagged)
**FLAG: Verify before publication.** Authoritative facts I am confident about up to my training cutoff:
- iOS PWAs use WKWebView storage which is subject to **7-day eviction** for unused PWAs (origin-level "ITP" eviction). Storage cap is dynamic — historically ~50 MB before the user is prompted, but Apple has steadily relaxed this.
- **Background Sync API** (`sync` event) and **Periodic Background Sync** are **NOT supported** in WebKit/Safari (Chrome/Edge only). Do not architect briefing refresh around them for iOS users.
- **Push API on iOS requires installed PWA** (Topic 1 above; iOS 16.4+).
- **EU DMA episode** (Feb–March 2024): Apple briefly disabled Home Screen Web Apps in EU Safari, then restored them in iOS 17.4 after public outcry. The capability is currently shipped globally including EU. (Re-verify the post-2025 status of Apple's third-party-browser-engine compliance under DMA before relying on Chromium-on-iOS PWA install behaviour.)
- iOS Safari does NOT fire `beforeinstallprompt`. There is no programmatic install on iOS — only the Share-sheet "Add to Home Screen" (manual). Provide an in-app instructional UI (animated illustration of the gesture).

## "Glanceable surfaces" pattern notes (synthesis)
There is no W3C "Today screen" API for the web. The realistic 2026 toolset for app-like glanceable briefings:
- **App Shortcuts** (manifest `shortcuts` member) — appears in install context menu / long-press on Android. Works in Chrome/Edge installed PWAs. NOT on iOS. (See https://developer.mozilla.org/en-US/docs/Web/Manifest/shortcuts.)
- **Badging API** (`navigator.setAppBadge()`) — works on installed PWAs across desktop AND iOS 16.4+. Use for unread/urgent count.
- **Notification Actions** (Push API `actions` field) — inline action buttons on Android/desktop notifications. iOS has limited support (typically no inline actions).
- **Dedicated `/today` route + Cache First service-worker strategy** — load instantly when offline. This is the closest web equivalent of an iOS Today widget.

## Synthesis flag
- The biggest 2024–2026 *material* changes vs. older PWA literature are: (a) iOS 16.4+ now fully participates in the PWA push/badging story IF installed; (b) Privacy Sandbox de-emphasis (see Topic 4) reduces some browser-engagement-score install-promotion behaviour in Chrome but `beforeinstallprompt` still fires on engaged sites. Verify Chrome's current install-criteria thresholds at https://web.dev/articles/install-criteria before publication.
