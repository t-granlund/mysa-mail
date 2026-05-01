# Topic 3 — WCAG 2.2 AA Manual-Only Criteria (the 7 axe-core can't auto-detect)

WCAG 2.2 became a W3C Recommendation on **5 October 2023**. All seven criteria below are part of WCAG 2.2 Level AA except 2.4.12 (AAA) and 3.3.9 (AAA). Per Deque/axe-core documentation (https://www.deque.com/axe/core-documentation/rule-descriptions/) these criteria require manual evaluation because they depend on visual layout, semantic equivalence of alternatives, or behavioural consistency that automated rules cannot inspect.

Sources confirmed by direct fetch:
- https://www.w3.org/WAI/WCAG22/Understanding/focus-not-obscured-minimum.html
- https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html
- https://www.w3.org/WAI/WCAG22/Understanding/accessible-authentication-minimum.html
Other criteria: same `Understanding/<slug>.html` URL pattern under www.w3.org/WAI/WCAG22.

---

## 2.4.11 Focus Not Obscured (Minimum) — Level AA

**Plain English**: When something gets keyboard focus, sticky/fixed UI cannot *entirely* hide it. At least part of the focused control must be visible.

**Failure example**: A 64px sticky bottom toolbar with `position: fixed`. When the user tabs to the last visible link in a long article, the link is fully behind the toolbar; the user sees no focus indicator anywhere.

**Pass example**: Same toolbar, but the page uses `scroll-padding-bottom: 64px` on the scroll container so when focus moves, the browser scrolls the focused element up far enough that it's not behind the toolbar (W3C technique C43).

**Manual test procedure**:
1. With viewport at 375×667 (iPhone SE) and again at 1280×800.
2. Press Tab from the start of the page; cycle through every focusable element.
3. After each Tab, visually confirm at least part of the focused control is in the viewport and not behind any sticky/fixed/floating element (header, footer, cookie banner, FAB, chat widget, toast, modal-but-not-trapped).
4. Repeat after opening any non-modal disclosure (chat, tooltip, side panel) — focus must still be reachable, even if the obscuring content has to be dismissable with Esc.

---

## 2.4.12 Focus Not Obscured (Enhanced) — Level **AAA**

**Plain English**: Stricter version — *no part* of the focused component may be obscured by author content. Useful as an internal aspiration; **not required for AA**.

**Failure example**: Sticky header partially overlaps the top edge of an in-focus button.

**Pass example**: Sticky header, but `scroll-padding-top` is set greater than the header height; focus rings always sit fully below the header.

**Manual test procedure**: Same as 2.4.11 but require *full* visibility of the focused element including its focus ring.

---

## 2.4.13 Focus Appearance — Level AA

**Plain English**: The focus indicator must be (a) at least as large as a 2px-thick perimeter of the focused control, AND (b) have at least 3:1 contrast between focused and unfocused states. Outline cannot be obscured.

**Failure example**: `:focus { outline: 1px dotted #cccccc; }` against a `#ffffff` background — both too thin and too low-contrast.

**Pass example**: `:focus-visible { outline: 2px solid #1A3A32; outline-offset: 2px; }` against any of Mysa's surface colors. The 2px solid line meets minimum thickness; Spruce Deep (#1A3A32) on Paper Cream (#F7F5EF) has ~13:1 contrast — passes the 3:1 contrast-of-states requirement easily.

**Manual test procedure**:
1. With keyboard, tab to every interactive element.
2. For each, visually verify the focus indicator is at least 2px thick and outlines the entire control (not just a corner or text).
3. Use a contrast checker (e.g., Chrome DevTools color picker) against the adjacent unfocused state of the same element. Must be ≥ 3:1.
4. Confirm `outline: none` is not used without a replacement that meets the above.
5. Test in both light and dark modes — Mysa has both.

---

## 2.5.7 Dragging Movements — Level AA

**Plain English**: Anything you can do by drag-and-drop must also be doable with a single tap/click (no continuous press-hold-move). Exception: dragging is essential (e.g., drawing) or implemented entirely by the browser/OS (e.g., page scroll).

**Failure example**: A Kanban-style triage board where the only way to move a message from "URGENT" to "READ_LATER" is to long-press and drag the card.

**Pass example**: Same board, but tapping a card opens a sheet with "Move to..." → list of buckets. Or tapping a card reveals up/down/left/right move buttons. Or a "..." overflow menu offers "Move to bucket".

**Manual test procedure**:
1. Identify every place the UI uses pointer-down → move → pointer-up to do something.
2. For each, attempt to perform the same action using **only single taps** (no drag). Do this on iOS (touch) AND with a switch device or voice control if available.
3. If you cannot, it fails.

**Mysa-specific risk**: If the briefing-product absorption introduces a "drag to reorder agenda items" widget, it MUST also offer move buttons or a position picker.

---

## 2.5.8 Target Size (Minimum) — Level AA

**Plain English**: Pointer targets must be at least **24×24 CSS pixels**, OR meet one of four exceptions: equivalent control elsewhere on page, inline within a sentence, controlled by user agent (native HTML `<select>`), or essential to the content.

**Failure example**: A 20×20px close (×) button on a toast notification with no other way to dismiss the toast.

**Pass example**: Same × icon, but its hit area is padded to 24×24 minimum (CSS: `padding: 8px;` around a 16px icon, giving 32×32). Equivalent passes: a 16px × icon if the toast also has a "Dismiss" text button >= 24×24 elsewhere, or auto-dismisses.

**Manual test procedure**:
1. In DevTools, inspect each interactive element. Read its computed `width` and `height` in CSS pixels (not device pixels). Both must be ≥ 24, OR there must be ≥ 24px of clear space between it and any neighbouring target (the spacing exception).
2. Look for the exception conditions before failing: inline link in prose? OK. `<select>` rendered by the browser? OK. Equivalent target elsewhere? OK.
3. **Note**: Mysa's existing 44×44 design-system minimum (per README) is well above the WCAG 24px floor and aligns with iOS HIG. Maintain it; the WCAG 2.2 floor is a regression check.

---

## 3.2.6 Consistent Help — Level A (technically Level A, often included with AA work)

**Plain English**: If a "help" mechanism (contact link, chat, FAQ link, self-service tool) appears on multiple pages, it must appear in the same relative order on each page where it appears.

**Failure example**: On `/dashboard` the support chat icon is in the bottom-right; on `/triage` it moves to the header next to the avatar; on `/settings` it's a footer link.

**Pass example**: Support chat icon is consistently in the bottom-right corner of every authenticated page. (Removing it on some pages is allowed; *moving* it is not.)

**Manual test procedure**:
1. Catalogue every page-level help mechanism: live chat, "Contact us" link, help docs link, FAQ, phone number, self-service "Find an order" tool.
2. For each, list every page it appears on.
3. Verify each mechanism's *relative position in the page's DOM/visual order* is consistent across all pages where it appears. Order matters; absence is fine.

---

## 3.3.7 Redundant Entry — Level A (often paired with AA conformance)

**Plain English**: Within a single user session/process, do not require the user to re-enter information they already provided. Exceptions: it's essential to re-confirm (e.g., re-typing password to confirm a deletion), the prior info is invalid, or security demands it.

**Failure example**: A 3-step "create rule" wizard that asks for sender domain on step 1 and requires the user to re-type it on step 3 to confirm.

**Pass example**: Wizard auto-fills step 3 with the value from step 1 (still editable). Or wizard summarises the value on step 3 ("Sender domain: example.com  [Edit]") without retyping.

**Manual test procedure**:
1. Walk through every multi-step flow (rule creation, automation setup, account onboarding).
2. Note every input prompt.
3. Verify no value the user has already supplied in this session is asked for again, unless an exception applies. Auto-population (with allow-edit) counts as a pass.

---

## 3.3.8 Accessible Authentication (Minimum) — Level AA

**Plain English**: Login must not require a "cognitive function test" (memorising passwords, transcribing one-time codes, solving puzzles) UNLESS one of: an alternative method exists; a mechanism (e.g., password manager autofill, paste) assists; the test is object recognition; or the test uses user-supplied content.

**Failure example**: Login form has `autocomplete="off"` plus `onpaste="return false"` on the password field, blocking password managers and paste. User must transcribe a 24-character generated password by hand.

**Pass example (any one of these)**:
- Form uses proper `autocomplete="username"` and `autocomplete="current-password"` so 1Password / iCloud Keychain / browser password managers can fill.
- Allow paste in all auth fields (no JS that strips pasted content or breaks SMS-code paste).
- Offer WebAuthn / passkey / biometric (Face ID, Touch ID, Windows Hello) as the primary or alternative auth path.
- Offer "Sign in with Microsoft" / OAuth (Mysa already does this — Azure AD/Microsoft 365).

**Manual test procedure**:
1. Try to log in with a third-party password manager (1Password, Bitwarden) — does autofill work end-to-end?
2. Right-click → Paste into username, password, and any 2FA / OTP field. All three must accept paste.
3. If MFA is required, confirm there is at least one path that doesn't require manual transcription (paste-OK code, push to device that's the same device, biometric prompt, hardware key, OS-level passkey).
4. Verify there is no "type the 3rd, 5th, and 7th character of your password" pattern (an explicit failure per W3C technique F109).

**Mysa-specific note**: Backend uses MSAL device-code flow / OAuth — already passes via the OAuth exception. Focus testing on any *future* settings page that might collect a secondary credential.

---

## 3.3.9 Accessible Authentication (Enhanced) — Level **AAA**

**Plain English**: Same as 3.3.8 but the "object recognition" and "personal content" exceptions are removed. Effectively: no cognitive function test allowed, period.

**Failure example**: A "select all images with a bus" CAPTCHA at login (passes 3.3.8 via object-recognition exception; fails 3.3.9).

**Pass example**: Login uses passkey or autofillable username+password with paste allowed; CAPTCHA only triggers via invisible/risk-based mechanisms (rate limiting, geo, private client auth — see W3C resources list under 3.3.8).

**Manual test procedure**: Same as 3.3.8, plus: confirm no image/audio CAPTCHA, no "remember this picture" challenge, no challenge that asks the user to recognise *anything* the site provided.

---

## Cross-criterion Mysa testing matrix (paste into QA_CHECKLIST.md)

| SC | Where in Mysa | Risk level |
|----|---------------|------------|
| 2.4.11 | Sticky `<TopNav>`, command-palette overlay, toast container, modal close buttons | HIGH (sticky nav present) |
| 2.4.13 | All keyboard-focusable items; dark-mode contrast | HIGH (custom focus styles likely) |
| 2.5.7 | Triage queue card sort, future briefing widget reordering | MED (no current drag, but planned) |
| 2.5.8 | Icon-only buttons in lists; receipt row chips; tag badges | MED (44px claimed; verify <24 nowhere) |
| 3.2.6 | "Help" / docs link placement across 12+ pages | LOW–MED |
| 3.3.7 | Rule creation wizard, automation setup | MED |
| 3.3.8 | Microsoft sign-in flow (already OAuth — likely pass) | LOW |
