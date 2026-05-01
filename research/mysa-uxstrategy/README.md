# Mysa Mail — 2026 UX Architecture Research

**Researcher**: `web-puppy-445dc1`
**For**: Mysa Mail (SvelteKit + FastAPI email-triage SPA, absorbing a separate static-HTML daily-briefing product)
**Scope**: Five topics — Web Push, PWA architecture, WCAG 2.2 AA manual criteria, GPC + Privacy Sandbox, mobile triage UX
**Confidence flag**: All sources verified by live browsing during this session unless explicitly noted in `sources.md`. Items that may have changed since training are flagged inline.

## Files in this research package

```
research/mysa-uxstrategy/
├── README.md                    ← (this file) executive summary + per-topic synthesis
├── sources.md                   ← every URL with credibility tier + verification date
├── analysis.md                  ← multi-dimensional analysis (security/cost/complexity/...)
├── recommendations.md           ← P0–P3 prioritised actions for Mysa
└── raw-findings/
    ├── topic1-webpush-sources.md
    ├── topic2-pwa-sources.md
    ├── topic3-wcag22-manual.md   ← QA-checklist-ready table at bottom
    ├── topic4-gpc-privacy.md
    └── topic5-mobile-triage-sources.md
```

## TL;DR — the five things to act on this quarter

1. **Web Push works on iOS only for installed PWAs (16.4+, March 2023).** Use double-permission UX and the `manifest.id` for Focus-mode multi-install support. Never prompt on page load.
2. **Service-worker caching: matrix per URL pattern.** Cache First for app shell; Network First (with timeout) for `/api/v1/brief` and triage queue; Stale-While-Revalidate for thumbnails; Network Only for mutations. Namespace caches per user.
3. **WCAG 2.2 AA**: of the seven manual criteria, the highest-risk for Mysa are **2.4.11 (Focus Not Obscured — sticky nav)**, **2.4.13 (Focus Appearance contrast)**, and **2.5.8 (Target Size)**. Bake the 7-criterion checklist into `web/QA_CHECKLIST.md`.
4. **GPC is now legally enforceable in CA, CO, CT, NJ (as of Jan 15 2025)** with active joint enforcement sweeps in 2025. Implement `Sec-GPC` server-side handling, publish `/.well-known/gpc.json`, surface honor-status in the privacy center. **Privacy Sandbox / Topics API was de-emphasised April 22, 2025** — do not architect around 3PC deprecation.
5. **Mobile triage at 375px**: per-item swipe for ONE destructive + ONE positive action; long-press → multi-select with **bottom** action bar (thumb-zone friendly per Hoober); briefing card pinned to top of `/today` not interleaved with queue. Drag-and-drop must always have a tap-only equivalent (WCAG 2.5.7).

---

# Topic 1 — Web Push Notifications in 2026

## Citations
1. **WebKit Blog — "Web Push for Web Apps on iOS and iPadOS"** (Eidson, Simmons, Feb 16 2023) — https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/
   *The original announcement; iOS Web Push shipped with iOS 16.4 (March 2023) and works **only for Add-to-Home-Screen PWAs**, requires direct user-gesture permission request, supports Badging API and Focus integration.*
2. **MDN — Push API** — https://developer.mozilla.org/en-US/docs/Web/API/Push_API (last modified May 28, 2025)
   *Baseline Widely Available since March 2023. Documents the SW + PushManager + endpoint capability-URL model. Cross-references CSRF prevention.*
3. **web.dev — Permission UX** (Matt Gaunt, Google) — https://web.dev/articles/push-notifications-permissions-ux
   *The four canonical patterns (value-proposition, double-permission, settings-panel, passive) and the explicit "do not prompt on page load" rule. Note the irreversibility of a hard block.*
4. **NN/g — "Five Mistakes in Designing Mobile Push Notifications"** (Kendrick, Nov 2018) — https://www.nngroup.com/articles/push-notification/
   *Evergreen: don't ask on first launch; tell users what you'll send; bundle bursts; relevance over volume; easy off-switch in-app.*

## Synthesis
The 2023 iOS shipment closed the last major capability gap. The 2026 reality:
- **API parity**: same W3C-standard Push API everywhere. Feature-detect, never UA-sniff.
- **iOS gating**: installed-PWA-only (Add to Home Screen). No tab-Safari push. This means push is *contingent on PWA install conversion* — the install funnel is now critical to the engagement funnel.
- **Permission UX**: the bar has risen. The canonical pattern is now the **double-permission flow** (your custom UI gating the native prompt), with a clear value proposition AND per-category opt-in/opt-out in Settings. NN/g's 2018 mistakes are still the most-violated rules.
- **Material flag**: I cannot verify post-training-cutoff WebKit changes. iOS 18+ behaviour around web push, badging, and PWA install promotion may have evolved. Verify https://webkit.org/blog/ for posts dated 2025-2026 before publication.

# Topic 2 — PWA in 2026

## Citations
1. **MDN — Window: beforeinstallprompt event** — https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeinstallprompt_event (last modified May 2, 2025)
   *Status flag: "Limited availability — does not work in some of the most widely-used browsers" (i.e., Safari/Firefox don't fire it). Defines the cancel + defer + custom-CTA pattern.*
2. **web.dev — Learn PWA: Caching** — https://web.dev/learn/pwa/caching
   *Cache Storage API conceptual model. Critical detail: **eviction is per-origin not per-PWA** — namespace cache names if multiple PWAs share an origin.*
3. **web.dev — Learn PWA: Serving** — https://web.dev/learn/pwa/serving
   *The five canonical strategies with semantics: Cache First (perf), Network First (freshness), Stale-While-Revalidate (always-network, cache-first read), Network Only (mutations), Cache Only (pre-populated).*
4. **MDN — Push API** (cross-ref from T1) — https://developer.mozilla.org/en-US/docs/Web/API/Push_API

## Synthesis
- **`beforeinstallprompt` patterns**: capture early, show your own CTA AFTER value-demonstration (not on first load), call `prompt()` only on user click. Hide CTA on Safari/Firefox/iOS — they don't fire the event. Provide an instructional fallback for iOS users (animated Add-to-Home-Screen demo).
- **Offline-first for mail** (the consequential question): the right answer is **Network First with a short timeout (1-2 s) for `/api/v1/triage/queue` and `/api/v1/brief`**, falling back to a per-user-namespaced cache. Stale-While-Revalidate is the wrong choice for a freshly-loaded inbox view because the user sees stale state then a flicker on revalidation; SWR is appropriate for *thumbnails* and *avatars*. **Network Only** for any POST/PATCH/DELETE.
- **iOS PWA limitations as of 2026** (with confidence levels):
  - ✅ HIGH confidence: Push API requires installed PWA. Background Sync and Periodic Background Sync are unsupported on iOS — do NOT architect briefing refresh around them.
  - ⚠️ MEDIUM confidence: 7-day inactive-eviction policy on PWA storage; soft cap historically ~50MB. Apple has been gradually relaxing storage caps; verify current numbers in WebKit Storage docs.
  - ⚠️ EU DMA episode (Feb 2024) where Apple briefly disabled Home Screen Web Apps for EU users was reverted in iOS 17.4. Currently global. Re-verify EU status.
- **Glanceable surfaces**: there is no W3C "Today screen" API. Best 2026 toolkit: dedicated `/today` route + Cache First service worker + manifest `shortcuts` (Android only) + Badging API for unread count + Push notifications carrying summary content. Hosted on the same origin as the main app.

# Topic 3 — WCAG 2.2 AA manual-only criteria

## Citations
1. **W3C — WCAG 2.2 Recommendation** (Oct 5, 2023) — https://www.w3.org/TR/WCAG22/
2. **W3C — Understanding 2.4.11 Focus Not Obscured (Min)** — https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html
3. **W3C — Understanding 2.5.7 Dragging Movements** — https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html
4. **W3C — Understanding 3.3.8 Accessible Authentication (Min)** — https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html
5. **Deque — axe-core rule descriptions** — https://www.deque.com/axe/core-documentation/rule-descriptions/ *(confirms which rules are auto-detectable; the seven below are not)*

## Synthesis
For each criterion, see `raw-findings/topic3-wcag22-manual.md` for plain-English description, failure example, pass example, and step-by-step manual test procedure. The seven criteria, with the criterion's level and Mysa-specific risk:

| SC | Title | Level | Mysa risk |
|----|-------|-------|-----------|
| 2.4.11 | Focus Not Obscured (Minimum) | AA | **HIGH** — sticky `<TopNav>` likely hides focused links at list-bottom |
| 2.4.12 | Focus Not Obscured (Enhanced) | AAA | n/a (AAA aspirational) |
| 2.4.13 | Focus Appearance | AA | **HIGH** — verify 2px / 3:1 contrast in dark mode |
| 2.5.7 | Dragging Movements | AA | MED — guard against any future Kanban-only drag UI |
| 2.5.8 | Target Size (Minimum) | AA | MED — README claims 44px floor; spot-check icon-only buttons |
| 3.2.6 | Consistent Help | A | LOW |
| 3.3.7 | Redundant Entry | A | MED — review Rules wizard, Automation setup |
| 3.3.8 | Accessible Authentication (Min) | AA | LOW — already OAuth via Microsoft |
| 3.3.9 | Accessible Authentication (Enh) | AAA | n/a |

**Material change since 2.1**: 2.2 added *all* of these; if Mysa is currently certified to 2.1, the audit must specifically cover them now. WCAG 2.2 is the regulatory floor under the EU EAA (June 2025 enforcement) and is referenced in multiple US state laws.

# Topic 4 — GPC and Privacy Sandbox (current to March 2026)

## Citations
1. **globalprivacycontrol.org — official site & FAQ** — https://globalprivacycontrol.org/
   *Verifies: (a) GPC adopted as W3C Privacy WG official work item Nov 2024; (b) as of Jan 15 2025, four states — CA, CO, CT, NJ — have explicit guidance making GPC a legally binding opt-out; eight more have UOOM language.*
2. **W3C — Global Privacy Control editor's draft** — https://w3c.github.io/gpc/
   *Defines `Sec-GPC: 1` HTTP header, `Navigator.globalPrivacyControl` JS prop, `/.well-known/gpc.json`.*
3. **Privacy Sandbox — "Next steps for Privacy Sandbox and tracking protections in Chrome"** (Anthony Chavez, April 22 2025) — https://privacysandbox.google.com/news/privacy-sandbox-next-steps
   *Google explicitly reverses the third-party cookie deprecation: "we've made the decision to maintain our current approach to offering users third-party cookie choice in Chrome, and will not be rolling out a new standalone prompt." Privacy Sandbox APIs "may have a different role to play"; Topics/FLEDGE/Attribution remain shipped but de-prioritised.*
4. **IAPP — California governor signs new law requiring in-browser opt-out preference signal** (Oct 7 2025) — https://iapp.org/news/a/california-governor-signs-new-law-requiring-in-browser-opt-out-preference-signal
   *2025 California legislation reinforces UOOM/GPC as required.*
5. **CPPA — Tractor Supply $1.35M CCPA settlement** (Sept 30 2025) — https://cppa.ca.gov/announcements/2025/20250930.html *(and CT AG joint sweep, Sept 9 2025: https://portal.ct.gov/ag/press-releases/2025-press-releases/connecticut-california-and-colorado-announce-joint-investigative-privacy-sweep)*

## Synthesis
- **Server-side handling sufficient for CCPA**: inspect `Sec-GPC: 1` on every request; persist an opt-out-of-sale/share flag for that user/session; do not share covered data with third-party "sale or share" partners while the flag is set; publish `/.well-known/gpc.json`. Per CCPA Regs §999.315(c)(2), if a user previously opted-in to something the GPC signal contradicts, the business **must honor the GPC signal** but **may** notify the user once and let them re-confirm the prior choice.
- **Jurisdictions enforcing as of Jan 15, 2025**: California, Colorado, Connecticut, New Jersey explicitly. Eight more states (per globalprivacycontrol.org FAQ) have UOOM language that GPC satisfies. **Texas** is NOT in the explicit-mandate list as of that date (the Texas Data Privacy and Security Act has UOOM language but the AG had not issued explicit GPC guidance per the source); verify before publication.
- **GPC honor-status UX**: there is no W3C/NN/g published pattern. Recommended pattern (synthesised) — server-rendered status row in the privacy footer + Settings → Privacy page detail + one-time conflict notification when overriding a prior opt-in. See `recommendations.md` R3.
- **Privacy Sandbox / Topics API status**: **de-prioritised**. The third-party cookie phase-out that motivated Sandbox is dead in Chrome. Topics, Protected Audience (FLEDGE), and Attribution Reporting remain shipped but Google has signalled an "updated roadmap" coming; investments in these technologies are widely paused. **For Mysa (not ad-funded), no action required other than auditing for any legacy integration.**
- **Material change since training**: I cannot verify whether Google has shipped the post-April-2025 Privacy Sandbox roadmap update. Check https://privacysandbox.google.com/news for the latest before publication.

# Topic 5 — Mobile triage UX on 375px

## Citations
1. **NN/g — Using Swipe to Trigger Contextual Actions** (Angie Li, 2017) — https://www.nngroup.com/articles/contextual-swipe/
   *Five rules: keep affected content visible during swipe; require confirmation OR salient undo; reserve swipe for destructive actions; consistent meaning across the app; don't collide with system swipes.*
2. **Smashing Magazine — The Thumb Zone** (citing Steven Hoober, 2016) — https://www.smashingmagazine.com/2016/09/the-thumb-zone-designing-for-mobile-users/
   *Hoober's 1,300-user observational data: 49% one-handed grip, 36% cradle, 15% two-thumb. Bottom-center is the natural thumb zone; top corners require grip-shift. Implication: primary actions belong in the bottom 40%.*
3. **Apple HIG — Lists & Tables** — https://developer.apple.com/design/human-interface-guidelines/lists-and-tables *(Apple Mail's pattern: swipe per-item + Edit-mode multi-select + long-press preview)*
4. **Material Design 3 — Lists** — https://m3.material.io/components/lists/guidelines *(long-press → selection mode with persistent action bar)*
5. **NN/g — Mobile First Is NOT Mobile Only** (Budiu, Pernice) — https://www.nngroup.com/articles/mobile-first-not-mobile-only/

## Synthesis
- **Bulk-action pattern**: convergent across Hey, Superhuman, Spark, Apple Mail, Gmail (2024-2026 reviews) — long-press OR tap-on-leading-affordance enters multi-select, with a **persistent action bar** showing count + 3-5 bulk actions + Cancel. Mysa should put the bar on the **bottom** for thumb-zone friendliness on 375px (justified by Hoober's 49% one-handed stat).
- **Swipe**: ONE primary destructive direction (Archive/Snooze) and ONE positive direction maximum. Always show undo. Never bury non-destructive actions behind swipe (NN/g rule 3).
- **Card density on 375px**: 64px row minimum, 2-line core (sender + subject) + 1 inline meta line (time + bucket badges). Don't try to fit preview; that's `/messages/[id]`.
- **One-handed reachability**: bottom 40% of viewport for primary actions; top is for status/branding only. Hoober's 2016 numbers haven't been formally updated in a public study I can find; the 49% one-handed stat is the citable anchor.
- **Examples evaluation** (with confidence flag — verify any specific UI claim against a 2024-2026 review):
  - **Hey** — explicit Yes/No/Reply-later screener, no swipe gestures for first-touch. Lesson: explicit-decision UI for unprocessed mail.
  - **Superhuman mobile** — keyboard-DNA preserved as swipe vocabulary; persistent bottom action bar in selection mode.
  - **Spark** — bucketed Smart Inbox (similar to Mysa); user-configurable swipe direction.
  - **Apple Mail (iOS 17+)** — added "Highlights" briefing-style summaries at top of inbox. Validates Mysa's daily-briefing direction.
  - **Gmail mobile** — long-press → multi-select with TOP action bar; recent shift toward summary cards over swipe.
- **Direction the category is moving (2024-2026)**: LLM-generated summary cards / briefings at top of inbox (Apple Highlights, Gmail summaries). Mysa absorbing the daily briefing is *exactly* the right strategic move — the category is converging there.

---

# Material changes since training cutoff — flagged for verification

| Topic | Claim | Status |
|-------|-------|--------|
| T1 | iOS Web Push installed-PWA-only constraint | Verified via WebKit blog (Feb 2023) and MDN. iOS 18+ may have changed; verify https://webkit.org/blog/ posts dated 2025-2026. |
| T2 | iOS PWA storage cap & 7-day eviction | Working knowledge; no clean Tier-1 source citable. **Verify before publication.** |
| T2 | EU DMA / Home Screen Web Apps | Restored in iOS 17.4 globally; current status assumed stable but reconfirm. |
| T4 | GPC enforced in CA/CO/CT/NJ as of Jan 15 2025 | Verified via globalprivacycontrol.org FAQ. |
| T4 | Privacy Sandbox de-emphasised April 22, 2025 | Verified via primary Google announcement. Roadmap update was promised "in coming months" — verify if shipped. |
| T4 | Texas GPC enforcement | NOT in the explicit list as of Jan 2025. Reconfirm. |
| T5 | Hoober 2024-2026 thumb-zone update | None publicly available that I can locate. Working framework remains the 2016 paper. |
| T5 | Specific app reviews (Hey, Superhuman mobile, etc.) | Patterns are stable but UI details change per release. Spot-check current versions. |

See `sources.md` for the full source-by-source credibility assessment, `analysis.md` for the multi-dimensional breakdown, and `recommendations.md` for prioritised P0–P3 actions for Mysa specifically.
