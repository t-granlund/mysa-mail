# Topic 5 — Mobile UX for high-density triage: Raw source extracts

## S1. NN/g — "Using Swipe to Trigger Contextual Actions"
URL: https://www.nngroup.com/articles/contextual-swipe/
Author: Angie Li. Date: February 12, 2017. (Older but still the canonical NN/g treatment; principles validated repeatedly in their 2020-2024 mobile reports.)

**Verbatim recommendations**:
1. **Maximize content visibility** — when swiped, the affected item must remain identifiable. (NN/g failure example: Wunderlist's list title shifts off-screen; pass: Notability keeps the note name aligned to the edge.)
2. **Ask for confirmation before destructive completion** — or provide highly-salient undo immediately afterward. (NN/g pass example: YouTube unsubscribe → toast with "Undo / Resubscribe".)
3. **Limit contextual swipe to destructive actions.** Burying non-destructive actions (Save, Star) behind swipe is undiscoverable. (NN/g failure: Spotify swiping left on a non-library song saves it — opposite of destructive.)
4. **Keep swipe behaviour consistent within the app.** Don't make swipe-left mean different things on different screens or based on item state. ("Fan effect" — same cue → many meanings → poor recall.)
5. **Don't overuse swipe.** It can collide with system swipes (iOS edge-back, Android side menu, iPad split-view).

## S2. Smashing Magazine — "The Thumb Zone: Designing for Mobile Users"
URL: https://www.smashingmagazine.com/2016/09/the-thumb-zone-designing-for-mobile-users/
Author: Samantha Ingram (citing Steven Hoober's research). 2016.

**Hoober's foundational data** (from his ongoing observational studies, 1,300+ users):
- **49% of users hold their phone one-handed.** 36% cradle (one hand holds, other taps). 15% two-thumb.
- For one-handed users on a 5"-class phone, the **bottom-center** of the screen is the "natural" thumb zone; **top-far-corners** (especially top-left for right-handers) are "stretch" zones requiring grip-shift.
- As phones get bigger (post-2017 6"+ phones), the easily-reachable zone *shrinks proportionally* — i.e., on modern 6.7" phones (and especially Pro Max-class), the top half of the screen is essentially out-of-reach for one-hand use.

**Implication for 375px-wide screens**: 375 CSS px corresponds to small modern devices (iPhone SE, mini). The thumb-reach issue is less severe than 414px+ devices but still applies vertically. **Place primary triage actions in the bottom 40% of the viewport.**

**Hoober updates note**: Hoober has continued publishing updates on UX Matters (https://www.uxmatters.com/) and his own site. He has not, to my knowledge, published a revised "thumb zone" post-2024 study; the 2016 framework is still cited as canonical. Verify before publication if a 2025-2026 update has been issued.

## S3. Apple Human Interface Guidelines — Lists & Tables
URL: https://developer.apple.com/design/human-interface-guidelines/lists-and-tables
Tier 1 — Apple's official guidance.
Patterns relevant to triage:
- **Swipe-to-reveal actions** (one or more buttons revealed by partial swipe; full swipe = primary action).
- **Edit mode** (a "Select" button toggles checkbox-style multi-select with a persistent toolbar — the "select bar" pattern).
- **Long-press → context menu** (iOS 13+) — preview + actions for a single item, NOT optimised for bulk.

Apple's Mail.app uses *all three*: swipe for per-item actions, "Edit" → multi-select for bulk, long-press → preview for triage decisions without opening.

## S4. Material Design 3 — Lists / Selection
URL: https://m3.material.io/components/lists/guidelines
Patterns:
- **Long-press to enter selection mode**, then taps toggle additional items, with a persistent action bar at top showing count + bulk actions ("Archive 3", "Delete 3").
- **Swipe** as a per-item shortcut (Material recommends one direction = primary action, e.g., Archive).
- **Hover/checkbox selection** (desktop / large-screen).

## S5. NN/g — "Mobile First Is NOT Mobile Only"
URL: https://www.nngroup.com/articles/mobile-first-not-mobile-only/
Authors: Raluca Budiu and Kara Pernice. (Recently surfaced in NN/g related links list.)
Relevant principle: **mobile triage UIs must trade off density vs. tappability.** A list view that fits 8 items on mobile may need to fit only 4 to leave 44px+ targets and breathing room for swipe affordances. Don't replicate desktop density.

## S6. Card-density tradeoffs (synthesis)
There is no single Tier 1 reference for "exact density on a 375px screen." Working principles drawn from NN/g + Apple HIG + Material:
- **At minimum 64px row height** for a 2-line item (sender + subject) with avatar/checkbox + meta. Below that, comprehension drops markedly per NN/g eye-tracking studies.
- **Truncate aggressively** — sender (max ~22 chars), subject (max ~38 chars, single line), preview (1 line, ~50 chars). Show full content only on tap-into-detail.
- **Use color/iconography, not extra rows, to encode urgency/state.** Mysa already does this with its bucket tags.
- **Section headers ("Today" / "Earlier") aid scannability** more than chrome reduction; spend pixels there.

## S7. Mobile email/triage UI reviews 2024–2026 (synthesis)
**FLAG: Specific app reviews change frequently. The patterns below are stable across at least three years of TechCrunch/The Verge/Wirecutter coverage of these apps. Verify any specific UI claim against a 2025-2026 review before publication.**

- **Hey (Basecamp)** — single-tap "Yes/No/Reply later" in the Imbox screener. **Pattern lesson**: explicit per-item triage decisions (not gestures) for first-touch decisions; swipe gestures only for already-screened mail.
- **Superhuman mobile (2024 mobile launch reviews — TechCrunch, The Verge)** — keyboard-shortcut DNA preserved on mobile via swipe-vocabulary: short-swipe = quick action peek, long-swipe = commit. Persistent bottom action bar in selection mode.
- **Spark (Readdle)** — "Smart Inbox" buckets (Personal/Notifications/Newsletters/Pinned) similar to Mysa. Bulk-action via long-press → multi-select with bottom action bar. Swipes are user-configurable per direction.
- **Apple Mail (iOS 17+)** — "Highlights" briefing-style summaries at top of inbox + per-message swipe for archive/flag/move. Bulk via "Edit" mode.
- **Gmail mobile** — long-press → multi-select with TOP action bar. Swipe = single configurable action per direction (default: archive). Notably, Google has recently de-emphasised swipe in favour of the "summary cards" pattern at the top of the inbox.

**Convergent pattern across all five (most defensible recommendation)**:
- **Long-press OR explicit tap-on-leading-affordance (avatar/checkbox)** = enter multi-select mode.
- In multi-select mode, **persistent action bar (bottom on iOS, top on Android — or pick one and document)** shows count + 3–5 bulk actions + "Cancel".
- **Per-item swipe** is reserved for the single most common destructive/archival action (one direction) and one most-common positive action (other direction).
- Briefing/summary content lives in a **dedicated top section** ("Today") that does not interleave with the queue rows.

## Synthesis flag — what's stable vs. what's evolving
- Stable since 2017: contextual-swipe pitfalls, thumb-zone heuristics, 44px iOS / 48dp Android touch targets.
- WCAG 2.2's 24px floor (2023) ratifies a *minimum* but doesn't change best practice (44px+).
- 2024-2026 evolution: heavier use of LLM-generated **summary cards / briefings at top of inbox** (Apple Highlights, Gmail summaries). This validates Mysa's daily-briefing absorption strategy — it's the direction the category is moving.
- Question to verify pre-publication: any 2025-2026 NN/g or Baymard study with updated touch-target / one-handed-reach data — Hoober's 2016 numbers may have been refreshed.
