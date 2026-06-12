# Web Push API on iOS/iPadOS for PWA Briefings (April 2026)

> **Researcher:** web-puppy-2289fe
> **Use case:** A PWA installed on iPhone delivering scheduled briefing notifications **3× daily** (e.g. morning / midday / evening).

---

## TL;DR

✅ **Yes, this is feasible** as of iOS/iPadOS 16.4 (March 2023) and improved through iOS 18.4 (2025). It's standards-based W3C Web Push (Push API + Notifications API + Service Worker) using Apple's APNs underneath.

⚠️ **Hard constraint: the PWA MUST be added to the Home Screen** before any push subscription can be requested. There is no Web Push for plain Safari browser tabs on iOS. If your user keeps the briefing app as a regular bookmark, push will not work — `Notification.requestPermission()` will be unavailable / always denied.

⚠️ **Server-driven delivery only.** "3× daily" cannot be scheduled client-side. Your backend (DBOS, in this project's case) must wake up at the right times and POST to the Apple/Google/Mozilla push endpoint stored in the user's `PushSubscription`. Schedulers like `@DBOS.scheduled('0 7,12,18 * * *')` are the correct integration point.

---

## 1. Support timeline (canonical)

| Version | Date | What changed |
|---|---|---|
| **iOS 16.4 / iPadOS 16.4** | Mar 27, 2023 | First Web Push support on iPhone/iPad. Home-Screen-installed PWAs only. Same W3C standards as Safari 16.1 on macOS Ventura. Uses APNs server-side. |
| iOS 16.4 | Same | Badging API also enabled (setAppBadge / clearAppBadge) — works in foreground and via push handler. |
| iOS 16.4 | Same | Manifest `id` member used to disambiguate multi-installs (e.g. "Shiny (work)" vs "Shiny (personal)"). |
| iOS 17.x | 2023–24 | Refinements; Focus mode integration. |
| **iOS/iPadOS 18.4** | Mar 31, 2025 | **Declarative Web Push** added — PWAs added to Home Screen can deliver notifications **without a Service Worker**, by sending a JSON payload Safari renders directly. Reduces battery/CPU; original Service-Worker-based Web Push remains supported. |

Sources:
- WebKit blog, "Web Push for Web Apps on iOS and iPadOS" — https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/ (Feb 16, 2023)
- WebKit blog, "WebKit Features in Safari 18.4" — https://webkit.org/blog/16574/webkit-features-in-safari-18-4/ (announces Declarative Web Push, March 2025)

---

## 2. Hard requirements for it to work on iPhone

1. **Manifest with `display: "standalone"` or `"fullscreen"`.** Required for the site to behave as a Home Screen web app rather than a bookmark.
2. **HTTPS.** Service workers + Push API are secure-context only.
3. **User-initiated install.** The user must tap the Share sheet → "Add to Home Screen". There is no programmatic install on iOS (no `beforeinstallprompt` event).
4. **Push permission requested from a user gesture INSIDE the installed PWA.** Calling `Notification.requestPermission()` without a tap, or while the page is open in regular Safari, will not produce the prompt.
5. **Service Worker registered** *(unless using iOS 18.4+ Declarative Web Push — in which case still useful for offline)*.
6. **VAPID keys** on your server (`web-push` Node lib, or `pywebpush` for Python). The push endpoint your server gets from `subscription.endpoint` will be a `*.push.apple.com` URL — make sure egress firewall rules allow these.

If any one of these is missing, the user gets no notification and there is **no error** — the subscription will silently never deliver.

---

## 3. Limitations specific to iOS

| Limitation | Impact for 3×/day briefings |
|---|---|
| **Must be home-screen-installed.** Not a regular bookmark. | Onboarding must guide users through Share → Add to Home Screen. ~30–50% drop-off risk industry-wide. |
| **Per-install permission.** Permissions don't sync across the user's Apple devices. | If a user installs the same PWA on iPhone + iPad, they grant push permission twice and get two `PushSubscription` endpoints — both must be stored and pushed to. |
| **APNs delivery, not Apple-Developer-Program-gated.** | No certificate management; works without an Apple dev account. Just whitelist `*.push.apple.com` egress. |
| **Quiet Hours / Focus modes** silence notifications. | Briefings may not "ring" if user is in Sleep / DND. Notifications are still delivered — they appear in Notification Center later. |
| **Subscription churn.** iOS may invalidate a `PushSubscription` if the user uninstalls the PWA, signs out of iCloud, or doesn't open the PWA for a long period. | Server must handle 410 Gone / 404 from the push endpoint by marking that subscription dead and prompting re-subscribe on next visit. |
| **No silent / data-only push** on iOS. The W3C `userVisibleOnly: true` constraint is enforced — every push **must** show a notification to the user. | You can't use Web Push to silently sync briefing JSON in the background. The notification is the delivery. |
| **Payload size cap ~4 KB.** Standard Web Push limit. | Briefing summaries fit easily; full briefing body should be fetched by the SW on tap or pre-cached. |
| **No background fetch / Periodic Background Sync** on iOS Safari. | You truly cannot do client-side "every 8 hours, fetch the briefing." Server must drive every wake. |
| **First push after long inactivity may be delayed.** APNs throttles low-priority traffic; briefings should use `Urgency: high` header to minimize delay. | Set `urgency: 'high'` in `pywebpush.send` for time-sensitive briefings. |

---

## 4. Reliability for "3× daily briefings"

Per-delivery success rate is high (single-digit % loss is the realistic baseline) **once the user is correctly subscribed**, with these caveats:

- **Reliability is gated by user behavior, not the API.** The two failure modes that dominate in production are (a) user never completes Add-to-Home-Screen, (b) user uninstalls the PWA and the server doesn't notice the 410 until the next push attempt.
- **Time-of-day accuracy:** APNs typically delivers within seconds when `Urgency: high`. With normal urgency, delivery may be batched and arrive minutes later.
- **Offline devices:** APNs holds the most-recent push per app per device for ~28 days when the device is offline; only the latest is delivered when back online. So if a user is offline for 2 days, they get 1 briefing on reconnect, not 6.
- **No guaranteed exactly-once.** APNs is best-effort. For a briefing system, occasional missed pushes are acceptable; design accordingly (briefing should also be reachable in-app).

---

## 5. Server-side delivery for this project

Mysa Mail's stack is FastAPI + DBOS. The natural pattern:

```python
# pywebpush is the canonical Python lib (PyPI: pywebpush, MIT, maintained)
from pywebpush import webpush, WebPushException

@DBOS.workflow()
def deliver_briefing(user_id: str, slot: str):
    sub = load_subscription(user_id)         # @DBOS.transaction
    body = build_briefing(user_id, slot)     # @DBOS.step
    try:
        webpush(
            subscription_info=sub.endpoint_dict,
            data=json.dumps({"title": "Mysa morning brief", "body": body}),
            vapid_private_key=VAPID_PRIVATE,
            vapid_claims={"sub": "mailto:ops@mysa.example"},
            headers={"Urgency": "high", "TTL": "3600"},
        )
    except WebPushException as e:
        if e.response.status_code in (404, 410):
            mark_subscription_dead(user_id)  # @DBOS.transaction
        else:
            raise

@DBOS.scheduled('0 7 * * *')   # 07:00 in app timezone
@DBOS.workflow()
def morning_briefing(scheduled, actual):
    for u in active_users():
        DBOS.start_workflow(deliver_briefing, u.id, "morning")
```

DBOS gives durable retry of `deliver_briefing` per user. Failed pushes can be inspected in Conductor.

---

## 6. Sources & credibility

| Source | Tier | Date | Notes |
|---|---|---|---|
| WebKit Blog — Web Push for Web Apps on iOS/iPadOS | 1 (vendor primary) | Feb 16, 2023 | Official Apple announcement of iOS 16.4 Web Push support; states home-screen requirement explicitly |
| WebKit Blog — WebKit Features in Safari 18.4 | 1 (vendor primary) | Mar 2025 | Declarative Web Push announcement |
| MDN — Push API | 1 (standards reference) | Live | W3C spec mirror; compatibility table confirms Safari iOS 16.4+ |
| pywebpush (PyPI) | 2 (community lib, maintained) | Live | The Python library to use server-side; supports VAPID, payload encryption, urgency headers |

**No conflicts with prior project research.** This file complements `08-` is independent of `01-06`.
