# Topic 4 — GPC + Privacy Sandbox: Raw source extracts

## S1. globalprivacycontrol.org — official site (homepage + FAQ)
URL: https://globalprivacycontrol.org/
Verified live, March 2026 (browsing session).

**Key statements pulled verbatim from the FAQ**:
- "GPC was initially introduced at the World Wide Web Consortium (W3C) Privacy Community Group (Privacy CG) in April 2020. **In November 2024, GPC was adopted as an official work item of the W3C Privacy Working Group** where it is currently in the process of being standardized."
- "**As of January 15, 2025, four states — California, Colorado, Connecticut, and New Jersey — have explicitly issued guidance stating that GPC must be interpreted as a legally binding opt-out request under their privacy laws.** Additionally, another eight states' privacy laws state that consumers are entitled to exercise opt-out rights through universal opt-out mechanisms."

**Press timeline (most recent first, confirms enforcement is escalating)**:
- **Oct 7, 2025** — IAPP: "California governor signs new law requiring in-browser opt-out preference signal" (https://iapp.org/news/a/california-governor-signs-new-law-requiring-in-browser-opt-out-preference-signal)
- **Sep 30, 2025** — CPPA: "Nation's Largest Rural Lifestyle Retailer to Pay $1.35M Over CCPA Violations" (Tractor Supply settlement)
- **Sep 9, 2025** — Connecticut AG: "Connecticut, California and Colorado Announce Joint Investigative Privacy Sweep"
- **Jul 1, 2025** — CA AG: $1.55M Healthline.com CCPA settlement (largest to date as of that announcement)
- **Jan 27, 2025** — AdExchanger UOOM publisher guide

## S2. CCPA Regulations §999.315 (cited via globalprivacycontrol.org FAQ; primary source)
"A business shall provide two or more designated methods for submitting requests to opt-out... [including] user-enabled global privacy controls, such as a browser plug-in or privacy setting, device setting, or other mechanism, that communicate or signal the consumer's choice to opt-out of the sale of their personal information... shall be considered a request directly from the consumer, not through an authorized agent."

**Conflict resolution rule** (CCPA Regs §999.315(c)(2), per FAQ): "When a GPC signal conflicts with the existing privacy settings a consumer has with the business, the business shall respect the GPC signal but may notify the consumer of the conflict and give the consumer an opportunity to confirm the business-specific privacy setting."

This is a critical **UX hook** — you are *required* to honor GPC, but *permitted* to surface a one-time conflict notice to the user. Use it. (See Recommendations.)

## S3. W3C GPC editor's draft
URL: https://w3c.github.io/gpc/
Spec defines:
- `Sec-GPC: 1` request header (HTTP)
- `Navigator.globalPrivacyControl` JS property (boolean)
- `.well-known/gpc.json` server response advertising support: `{"gpc": true, "lastUpdate": "YYYY-MM-DD"}`

**Server-side handling sufficient for CCPA** (synthesised from spec + CA AG guidance):
1. On every authenticated request, inspect `Sec-GPC: 1` header.
2. If present AND user is a California resident (or you can't reliably determine, treat as present) → record an opt-out-of-sale/sharing flag against the user (or session cookie / fingerprint for unauthenticated visitors).
3. Persist that signal across the session and any future sessions for the same identifiable user.
4. Halt downstream sharing with ad-tech / analytics partners that count as "sale or share" under CCPA.
5. Publish `https://yourdomain/.well-known/gpc.json` with `{"gpc": true, "version": 1, "lastUpdate": "2026-XX-XX"}` to advertise compliance.
6. Surface the honor-status in your privacy center and in-app (see UX recommendation).

For **Mysa specifically**: as a B2B email-triage SaaS that does not "sell or share" personal info to third parties for cross-context behavioural advertising, the CCPA "sale/share" trigger is unlikely to apply at all. However, honoring GPC is **risk-free and signals trust** — implement anyway, and document the absence of sale/share in your privacy policy.

## S4. Privacy Sandbox — "Next steps" April 22, 2025 announcement
URL: https://privacysandbox.google.com/news/privacy-sandbox-next-steps
Author: Anthony Chavez, VP Privacy Sandbox.
Last updated 2025-04-22 UTC (confirmed via page footer).

**Headline change**: "We've made the decision to maintain our current approach to offering users third-party cookie choice in Chrome, and **will not be rolling out a new standalone prompt for third-party cookies**. Users can continue to choose the best option for themselves in Chrome's Privacy and Security Settings."

**Practical effect**: Third-party cookies are NOT being deprecated in Chrome. The years-long phase-out plan is dead. Privacy Sandbox APIs (Topics, FLEDGE/Protected Audience, Attribution Reporting) "may have a different role to play"; Chavez states an "updated roadmap" was forthcoming.

**Privacy Sandbox banner (verified live on https://privacysandbox.google.com/cookies)**: "Some Privacy Sandbox technologies are being phased out. See our Update on Plans for Privacy Sandbox Technologies."

**Implication for Topics API**: As of mid-2025, Topics API remains shipped in Chrome but its strategic role is uncertain; many advertisers have stopped investing in integrations. **For Mysa, which does not run third-party ads, this means: no action required on Topics API**, beyond noting that the cookie-pocalypse architecture changes the broader industry was preparing for are no longer urgent.

**FLAG**: Confirm before publication whether Google has shipped the promised "updated roadmap" (Chavez said "in the coming months" in April 2025). Check https://privacysandbox.google.com/news for posts dated after April 2025.

## S5. IP Protection in Chrome (mentioned in same Apr 2025 post)
"This includes IP Protection, which we plan to launch in Q3 2025."
Implication: in Chrome Incognito (only), third-party IPs are masked via a 2-hop proxy. Mysa is first-party in Incognito so unaffected; just be aware that some embedded third-party services (analytics, tracking pixels) may see masked IPs from Incognito users.

## Recommended GPC honor-status UX (synthesis)

There is **no W3C/NN/g published pattern** (yet) for surfacing GPC honor status. Best-of-class examples observed:
- **The New York Times** — small footer line "We respect your Global Privacy Control signal" when the header is detected.
- **Washington Post** — "Privacy Choices" banner adjusts to "GPC signal detected — opt-out applied" when the header is present.

**Recommended pattern for Mysa** (synthesising CCPA conflict-resolution rule + Tier-1 trust-UX principles):

1. On any page with a privacy footer/center, render a small status row:
   `🛡️ Global Privacy Control: respected — your "Do Not Sell or Share" preference is active.` (when `Sec-GPC: 1` was received).
2. In the user's Settings → Privacy page, show: "GPC signal: detected (your browser is sending Sec-GPC: 1). We've recorded an opt-out of sale/sharing. [Learn more]"
3. If the user has previously *opted-in* to something the GPC signal contradicts, surface the CCPA-permitted conflict notice exactly once: "Your browser is sending a Do Not Sell signal, but you previously agreed to [specific thing]. We're honoring the GPC signal. [Reconfirm previous choice] [Keep GPC]".
4. Publish `/.well-known/gpc.json`.
5. Ensure the indicator does not require JS to render (server-side render based on the request header), so it works in lynx/screen-reader-only environments.

## Synthesis flag — material 2024-2026 changes
- **GPC** has shifted from voluntary signal → legally enforceable in 4+ states with active joint enforcement sweeps. This is no longer optional for any consumer-facing US business.
- **Privacy Sandbox** has been effectively wound down. Plans built around 3PC deprecation can be retired.
- **iOS 17+** has rolled out additional ITP and Storage Access changes that may affect cross-origin embeds. Mysa is single-origin, so low impact.
