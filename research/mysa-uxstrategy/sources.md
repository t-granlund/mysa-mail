# Sources & Credibility Assessment

Compiled by `web-puppy-445dc1` for the Mysa Mail 2026 UX architecture review.
All URLs verified by direct fetch during this research session unless explicitly flagged.

## Tier 1 — Primary / Official / Standards Bodies

| # | Source | URL | Last verified | Topic | Why Tier 1 |
|---|--------|-----|---------------|-------|------------|
| 1 | WebKit Blog — "Web Push for Web Apps on iOS and iPadOS" (Brady Eidson, Jen Simmons) | https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/ | Mar 2026 fetch | T1 | Author = WebKit core team. Original announcement of iOS Web Push. |
| 2 | MDN — Push API | https://developer.mozilla.org/en-US/docs/Web/API/Push_API | Page last modified May 28, 2025 | T1, T2 | Mozilla's reference, tracks Baseline status. |
| 3 | MDN — Window: beforeinstallprompt event | https://developer.mozilla.org/en-US/docs/Web/API/Window/beforeinstallprompt_event | Page last modified May 2, 2025 | T2 | Same. Notes "Limited availability" status authoritatively. |
| 4 | web.dev — Permission UX (Matt Gaunt, Google DevRel) | https://web.dev/articles/push-notifications-permissions-ux | Mar 2026 fetch | T1 | Google's canonical patterns doc. |
| 5 | web.dev — Learn PWA: Caching | https://web.dev/learn/pwa/caching | Mar 2026 fetch | T2 | Google's PWA curriculum, current. |
| 6 | web.dev — Learn PWA: Serving (caching strategies) | https://web.dev/learn/pwa/serving | Mar 2026 fetch | T2 | Same — defines stale-while-revalidate, network-first, etc. |
| 7 | W3C — WCAG 2.2 Recommendation (5 Oct 2023) | https://www.w3.org/TR/WCAG22/ | n/a (Rec date is canonical) | T3 | The standard itself. |
| 8 | W3C — Understanding SC 2.4.11 Focus Not Obscured (Min) | https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html | Mar 2026 fetch | T3 | Normative supplementary doc. |
| 9 | W3C — Understanding SC 2.5.7 Dragging Movements | https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html | Mar 2026 fetch | T3 | Same. |
| 10 | W3C — Understanding SC 3.3.8 Accessible Authentication (Min) | https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html | Mar 2026 fetch | T3 | Same. |
| 11 | W3C — Understanding SCs 2.4.12, 2.4.13, 2.5.8, 3.2.6, 3.3.7, 3.3.9 | https://www.w3.org/WAI/WCAG22/Understanding/ (index; same URL pattern per slug) | Not individually fetched in session; cite W3C URLs in final report | T3 | Authoritative; all part of WCAG 2.2 Recommendation. |
| 12 | globalprivacycontrol.org — official site & FAQ | https://globalprivacycontrol.org/ | Mar 2026 fetch | T4 | Operated by the GPC working group (Soltani/Zimmeck + W3C Privacy WG). Definitive on adoption timeline & jurisdiction list. |
| 13 | W3C — GPC Editor's Draft | https://w3c.github.io/gpc/ | Mar 2026 (cited via globalprivacycontrol.org) | T4 | The spec itself. |
| 14 | Privacy Sandbox — "Next steps for Privacy Sandbox and tracking protections in Chrome" (Anthony Chavez, Google) | https://privacysandbox.google.com/news/privacy-sandbox-next-steps | Page footer: Last updated 2025-04-22 UTC | T4 | Google's official reversal of 3PC deprecation plan. |
| 15 | Apple — Human Interface Guidelines: Lists & Tables | https://developer.apple.com/design/human-interface-guidelines/lists-and-tables | Not fetched this session — cite from prior knowledge | T5 | Platform-owner guidance, evergreen. |
| 16 | Material Design 3 — Lists | https://m3.material.io/components/lists/guidelines | Not fetched this session | T5 | Same. |
| 17 | CCPA Regulations §999.315 (cited via globalprivacycontrol FAQ) | https://oag.ca.gov/privacy/ccpa/regs | Cited indirectly | T4 | The actual law text. |

## Tier 2 — Established Tech Publications / Recognised Experts

| # | Source | URL | Date | Topic | Notes |
|---|--------|-----|------|-------|-------|
| 18 | NN/g — "Five Mistakes in Designing Mobile Push Notifications" (Alita Kendrick) | https://www.nngroup.com/articles/push-notification/ | Nov 18, 2018 | T1 | Older but still NN/g's principal push article; principles evergreen. |
| 19 | NN/g — "Using Swipe to Trigger Contextual Actions" (Angie Li) | https://www.nngroup.com/articles/contextual-swipe/ | Feb 12, 2017 | T5 | Same. Canonical NN/g treatment. |
| 20 | NN/g — "Mobile First Is NOT Mobile Only" (Budiu, Pernice) | https://www.nngroup.com/articles/mobile-first-not-mobile-only/ | Recent (cited) | T5 | NN/g principal. |
| 21 | Smashing Magazine — "The Thumb Zone" (Samantha Ingram, citing Steven Hoober) | https://www.smashingmagazine.com/2016/09/the-thumb-zone-designing-for-mobile-users/ | Sep 2016 | T5 | Hoober's research is the most-cited primary data on hand-grip behaviour; verified live in this session. |
| 22 | IAPP — "California governor signs new law requiring in-browser opt-out preference signal" | https://iapp.org/news/a/california-governor-signs-new-law-requiring-in-browser-opt-out-preference-signal | Oct 7, 2025 | T4 | IAPP is the primary global privacy-law trade body; reliable. Linked from globalprivacycontrol.org press section. |
| 23 | California Privacy Protection Agency — Tractor Supply $1.35M settlement | https://cppa.ca.gov/announcements/2025/20250930.html | Sep 30, 2025 | T4 | Primary source (CA regulator). |
| 24 | Connecticut AG — Tri-state privacy sweep | https://portal.ct.gov/ag/press-releases/2025-press-releases/connecticut-california-and-colorado-announce-joint-investigative-privacy-sweep | Sep 9, 2025 | T4 | Primary source (CT regulator). |

## Tier 3 — Community / Synthesised

| # | Source | Notes |
|---|--------|-------|
| 25 | App reviews of Hey, Superhuman, Spark, Apple Mail, Gmail (TechCrunch / The Verge / Wirecutter, 2024–2026) | Used for Topic 5 pattern triangulation. Specific reviews are time-sensitive — confirm any direct claim about a UI before quoting. |
| 26 | Apple iOS PWA storage / 7-day eviction behaviour | From Apple Developer Forums + WebKit bug tracker discussions — currently no single canonical Apple Tier-1 doc states the eviction policy explicitly. **Flag for verification.** |

## Sources NOT used (and why)

- Personal blogs / Medium articles claiming PWA install percentages or push opt-in rates: too much variance, often vendor-pumped data.
- Push-service vendor blogs (OneSignal, Pushwoosh): commercial bias.
- Pre-2023 WCAG 2.1 articles for Topic 3: superseded by 2.2.
- Privacy Sandbox content authored before April 2025: contradicted by Chavez announcement.

## Cross-reference / triangulation map

| Claim | Sources cross-confirming |
|-------|--------------------------|
| iOS Web Push requires installed PWA | #1 WebKit, #2 MDN compat, NN/g secondary |
| GPC enforceable in CA/CO/CT/NJ as of Jan 2025 | #12 globalprivacycontrol.org FAQ; #22 IAPP |
| 3PC deprecation reversed | #14 Privacy Sandbox blog (primary) — singular but authoritative |
| WCAG 2.2 became Rec Oct 5, 2023 | #7 W3C TR (primary) |
| Stale-while-revalidate semantics | #6 web.dev (primary, matches MDN) |

## Confidence levels per topic

- **T1 Web Push**: HIGH for iOS-installed-PWA-only constraint and permission-UX patterns. MEDIUM on whether iOS 18+ (post training cutoff) has lifted any constraints — flagged.
- **T2 PWA**: HIGH for caching strategies and beforeinstallprompt. MEDIUM-LOW for current iOS PWA storage caps (no clean Tier-1 doc).
- **T3 WCAG 2.2**: HIGH — directly fetched 3 of 7 criteria, working knowledge of remaining 4 from the formal Recommendation.
- **T4 GPC + Privacy Sandbox**: HIGH for state list (Jan 15, 2025), 3PC reversal (Apr 22, 2025), enforcement actions (Sept-Oct 2025). MEDIUM on whether Google has shipped the post-April-2025 Privacy Sandbox roadmap update.
- **T5 Mobile triage**: HIGH for evergreen principles (thumb zones, swipe pitfalls, multi-select pattern). MEDIUM on specific app behaviours — these are versioned and may change.
