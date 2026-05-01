# Raw findings: iOS Web Push / PWA reliability

## Apple/WebKit official support

### Web Push for Web Apps on iOS and iPadOS

Source: https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/

- iOS/iPadOS 16.4 added support for Web Push and other Home Screen web app features.
- Web Push is for web apps added to the Home Screen.
- Web app must request permission in response to direct user interaction, such as tapping a subscribe button.
- Notifications show on Lock Screen, Notification Center, and paired Apple Watch.
- Standards-based Web Push uses Push API, Notifications API, and Service Workers.
- Uses the same APNs service as native push.
- No Apple Developer Program membership required.
- Servers should allow URLs from `*.push.apple.com`.

### WebKit Features in Safari 18.4

Source: https://webkit.org/blog/16574/webkit-features-in-safari-18-4/

- Safari 18.4 includes Declarative Web Push.
- Declarative Web Push is available on iOS/iPadOS 18.4 for web apps added to the Home Screen.
- Motivation: Service Worker-based Web Push adds complexity and consumes resources; declarative notifications can display without requiring a Service Worker.

## Developer reports / real-world concerns

Source: Apple Developer Forums search results for “Web Push PWA iOS notifications” fetched 2026-04-30.

Notable results:

- **“PWA PUSH NOTIFICATION ISSUES IOS 16.4+”** — Developer reports notifications “work great for a little bit and then suddenly stop working”; Android works; iOS users do not receive pushes. 19 replies / 12k views, Apr 2023.
- **“PWA push notifications on iOS”** — Developer reports customers not receiving iPhone notifications; tested iOS 16.5.1 and believed Web Push was disabled in experimental features. 3 replies / 12k views, Jun 2023.
- **“PWA Web Push not arriving on iOS 18.0 - solved”** — Developer reports push endpoint returned 201, service worker subscription succeeded, permission granted, but no visible notification; solved as Do Not Disturb being enabled. Demonstrates server success != user-visible alert.
- **“Can I enable push notifications in an iOS app built from a web app URL using PWA Builder?”** — Apple reply snippet says push for PWAs is supported as long as user gave permission and app was added to Home Screen; native shell/WebView is not the same as Home Screen PWA.
- **“PWA Push Notification Rate Limit?”** — Developer asks whether there is a limit for roughly 10,000 pushes/day; no authoritative limit shown in search result.

## Evidence gaps

- No public Apple Web Push delivery SLA found.
- No authoritative 2025–2026 measured delivery failure percentage found.
- No authoritative public subscription-expiration/churn rate found.

## Project relevance

For a single-user briefing, install-funnel conversion is much less important than lifecycle reliability and visibility. Push can alert Tyler that a new briefing exists; it should not be the only way to access the briefing.