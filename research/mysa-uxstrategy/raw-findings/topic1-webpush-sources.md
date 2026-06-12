# Topic 1 — Web Push 2026: Raw source extracts

## S1. WebKit Blog — "Web Push for Web Apps on iOS and iPadOS" (Feb 16, 2023)
URL: https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/
Authors: Brady Eidson, Jen Simmons (WebKit team — Tier 1 primary source)

Key extracts (verbatim where notable):
- Web Push on iOS/iPadOS shipped with **iOS 16.4 (Mar 2023)**.
- "A web app that has been added to the Home Screen can request permission to receive push notifications **as long as that request is in response to direct user interaction** — such as tapping on a 'subscribe' button."
- iOS Web Push uses **Apple Push Notification service** under the hood; allow `*.push.apple.com` egress.
- **Same W3C standards-based Web Push** as Safari 16.1 macOS — feature-detect, don't UA-sniff.
- Includes **Badging API**, **Manifest ID** (lets users install multiple copies, syncs Focus settings), Focus integration.
- **Critical constraint: iOS Web Push works ONLY for installed (Add to Home Screen) PWAs — not in regular Safari tabs.**

## S2. MDN — Push API
URL: https://developer.mozilla.org/en-US/docs/Web/API/Push_API
Last modified: May 28, 2025 (recent).
Status: **Baseline Widely Available** since March 2023 (i.e., on Chrome, Edge, Firefox, Safari).
Key points:
- Active service worker required.
- `PushManager.subscribe()` returns a `PushSubscription` containing endpoint + encryption keys; endpoint is a capability URL — must be kept secret.
- Service worker receives `push` events; respond with `ServiceWorkerRegistration.showNotification()`.
- Firefox throttles via quota (notifications-displaying messages exempt). Chrome has no quota.
- CSRF/XSRF guidance referenced (OWASP cheat sheet) for endpoint protection.

## S3. web.dev — "Permission UX" (push notifications)
URL: https://web.dev/articles/push-notifications-permissions-ux
Author: Matt Gaunt (Google DevRel)
Patterns documented (Tier 1, but evergreen — no explicit 2024+ stamp visible on page):
1. **Value proposition**: ask only when user has invested (e.g., after checkout — "notify me when delivery ships").
2. **Double permission**: show your own custom prompt FIRST (explaining the value); only call the native `Notification.requestPermission()` if the user opts in. Critical because **a hard block is permanent until the user manually changes it in browser settings.**
3. **Settings panel**: surface push as a toggle in app settings (Google I/O example).
4. **Passive approach**: persistent toggle in footer/header — good for blogs/low-pressure cases.
5. **Bad UX**: prompting on page load — "the worst thing you can do."
6. **Always offer an unsubscribe path** in your own UI.

## S4. NN/g — "Five Mistakes in Designing Mobile Push Notifications"
URL: https://www.nngroup.com/articles/push-notification/
Author: Alita Kendrick. Published: Nov 18, 2018 (older but still cited as canonical).
The 5 mistakes:
1. Asking immediately on first launch.
2. Not telling users what notifications will contain.
3. Burst notifications (bundle them — Instagram-style "X and 9 others liked your photo").
4. Irrelevant content.
5. Hiding the off switch (must be inside-app, in Settings, easy to find).
NN/g cites Pielot et al. 2018 — average user receives **56 notifications/day** (almost certainly higher in 2026; flag this stat as conservative).

## Synthesis flag
- **Material change since training**: As of 2024-2025 there have been incremental WebKit updates (e.g., installable web app behavior outside Add-to-Home-Screen via Safari prompts on macOS Sonoma+). For iOS specifically, the **installed-PWA-only** constraint for Web Push has remained in force as of all public WebKit communications I can verify; if a 2026 iOS release lifted this, it would be in WebKit blog posts dated 2025-2026 — verify before publication.
- Permission API additions (Permissions.query for "notifications") are stable.
- **Notifications Triggers / declarative scheduled notifications** never shipped in any browser — do NOT rely on these.
