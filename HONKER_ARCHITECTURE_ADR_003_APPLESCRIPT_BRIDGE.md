# ADR-003 — AppleScript Bridge for Native macOS Mail Write-Path

> **Status:** 🚧 **Draft — Not Implemented (2026-05-28)**
> **Supersedes:** Nothing yet.
> **Companion documents:** `HONKER_ARCHITECTURE_ADR.md` (ADR-002), `HONKER_ARCHITECTURE_IMPL.md` §8 Phase 7b
> **Format:** MADR 4.0
> **Author drafted by:** Richard (`code-puppy-9f499d`) per `BUILD_GOALS.md` P7
> **Co-sign required before leaving Draft:** Security Auditor (TCC + permission model), Solutions Architect (cohesion with ADR-002), User (acceptance of fragility surface)

---

## 1. Context & Problem Statement

Mysa Mail's Apple integration today consists of **two read-path providers** and **zero write-path**:

- `mysa_mail/providers/apple_native.py` — read-only SQLite reader against `~/Library/Mail/V*/MailData/Envelope Index`. Fast, local, no permissions prompt beyond standard Full Disk Access. Lands in Phase 7a, already committed.
- `mysa_mail/providers/apple.py` — IMAP read/write client against iCloud (or any IMAP server). Requires an app-specific password and explicit user enrollment. Works for any IMAP-accessible account but does NOT cover the Apple-native richer surface (Smart Mailboxes, Mail.app rules, on-device classification, conversation threading).

The gap: **for users whose primary inbox lives in `Mail.app`**, we can READ their state two ways, but we cannot WRITE (move, archive, delete, flag, mark-read) through either path without falling back to IMAP — which loses Mail.app's local state and produces a visibly inconsistent UI inside `Mail.app` itself.

The natural-but-fragile fill for this gap is the macOS Automation API surface, accessed via **AppleScript** or **JavaScript for Automation (JXA)**. `Mail.app` exposes a scripting dictionary (`tell application "Mail"`) that supports the full read/write surface we need.

### Why this can't just be implemented quietly

1. **TCC (Transparency, Consent, Control) permission model.** Every parent process invoking AppleScript against `Mail.app` triggers a one-time user consent prompt the first time, and the grant is scoped to that parent's bundle identifier. Running `osascript` from a Python subprocess of `mysa-mail` produces a prompt the user must approve **at the right moment**, with no programmatic way to pre-prompt. Get the UX wrong and the user denies once, after which **the grant is sticky** and reversing it requires walking the user through System Settings → Privacy & Security → Automation.

2. **Schema fragility.** Apple's Mail scripting dictionary has changed across macOS releases (notably `13 Ventura` → `14 Sonoma`, and again in `15 Sequoia` where parts of the conversation API moved). We have no public release notes; we discover changes by breaking and fixing.

3. **Latency.** Each `osascript -e '...'` invocation pays a fork/exec + AppleScript-runtime warmup cost on the order of 200–500ms. Bulk operations (move 50 messages) need either batched scripts or a persistent JXA bridge to be tolerable.

4. **Composes with ADR-002 (honker).** Any write-path AppleScript call MUST go through the engine outbox so that:
   (a) it inherits idempotency keys + retry semantics,
   (b) it produces audit events (per P2 wiring landed 2026-05-28),
   (c) failures are surfaced through the same operator dashboard as Graph/IMAP failures,
   (d) destructive ops still pass through `alpha_risk` gating.

5. **Composes with multi-account architecture (Phase 5d).** Once a user attaches an Apple account through the `mysa_mail/auth/` module (P3 of `BUILD_GOALS.md`), the system needs to know **which transport to dispatch to**: IMAP (`providers/apple.py`) or AppleScript bridge (this ADR). Default choice + override semantics need to land in the auth registry, not in the dispatch site.

---

## 2. Decision (Proposed)

Introduce `mysa_mail/providers/apple_script.py`: a thin, **AppleScript-only** write-path provider that implements the same mutation contract as `providers/microsoft.py` and `providers/google.py` but dispatches each operation through a vendored `osascript` subprocess.

### Architecture

```
                 ┌──────────────────────────────────────────────────────┐
                 │  Phase 5d account registry                            │
                 │  account.provider == 'apple' AND                     │
                 │  account.transport in {'imap','applescript','auto'}  │
                 └────────────────────────┬─────────────────────────────┘
                                          │
                                          ▼
                 ┌──────────────────────────────────────────────────────┐
                 │  engine.outbox → engine.jobs.apple_ops                │
                 │  (gated by alpha_risk, idempotency keys, retries)    │
                 └────────────────────────┬─────────────────────────────┘
                                          │
                          ┌───────────────┴───────────────┐
                          ▼                               ▼
              ┌──────────────────────┐         ┌──────────────────────┐
              │  providers/apple.py  │         │ providers/           │
              │  (IMAP write)        │         │ apple_script.py      │
              │                      │         │ (osascript bridge)   │
              └──────────────────────┘         └──────────────────────┘
                                                          │
                                                          ▼
                                              ┌──────────────────────┐
                                              │  scripts/applescript/│
                                              │  *.applescript       │
                                              │  (vendored, signed)  │
                                              └──────────────────────┘
                                                          │
                                                          ▼
                                              ┌──────────────────────┐
                                              │ /usr/bin/osascript   │
                                              │   ↓                   │
                                              │ Mail.app via TCC     │
                                              └──────────────────────┘
```

### Implementation notes (for when this ADR leaves Draft)

- **Scripts vendored as `.applescript` files** in `scripts/applescript/`, NOT inline strings in Python. Reasons:
  1. Auditable (git diff readable),
  2. Lintable by `osacompile`,
  3. Easy to re-test against a new macOS version by running the file directly.
- **Subprocess shell-out**, NOT `Foundation`/`NSAppleScript` Python bindings. Bindings add a PyObjC dependency that's heavy, slow to install on first-run, and ties us to a specific Python build's framework layout.
- **One script per operation** to start: `move_message.applescript`, `archive_message.applescript`, `delete_message.applescript`, `mark_read.applescript`, `mark_unread.applescript`. Bulk handlers later if needed.
- **JSON-shaped inputs/outputs** so the Python parser doesn't have to deal with AppleScript's quoting hell. Pass JSON in via stdin, expect JSON-or-error on stdout.
- **TCC prompt UX:** trigger the first prompt during `mysa-mail auth add apple --transport applescript` (Phase 5d), with explicit pre-prompt copy: "macOS will ask you to allow Mysa Mail to control Mail. Click OK in the dialog that appears." Capture failure with a specific exception type and surface remediation steps.
- **AppleScript errors → structured exception.** Wrap `osascript`'s stderr in `AppleScriptBridgeError(operation, exit_code, stderr_lines)`. Never swallow.
- **No persistent JXA bridge in v1.** Each operation = one subprocess. Revisit if benchmarks show >1s latency on a 10-item bulk move.

---

## 3. Consequences

### Positive

- **Closes the write-path gap** for users whose Apple account does NOT have an app-specific IMAP password set (or who prefer not to manage one). For some users, this is the only working write path.
- **Mail.app state stays consistent.** Moves through AppleScript update Mail.app's local store, so a user looking at Mail.app immediately after a Mysa Mail action sees the right state.
- **Native UX surface:** Smart Mailboxes, Mail.app rules, on-device classification — anything that observes Mail.app's local state — will reflect Mysa Mail's actions correctly.
- **Composes cleanly with honker.** No new orchestration primitives needed; reuses outbox + idempotency + audit + alpha_risk.

### Negative

- **Fragility surface.** macOS version churn breaks scripts. We adopt this risk consciously; the mitigation is the "What blocks this from leaving Draft" checklist (§5) which requires tested coverage on multiple macOS versions before merging the implementation.
- **Latency floor.** Subprocess fork/exec adds ~250ms per op. Acceptable for individual user actions; needs bulk-script batching if we ever auto-triage 1000+ messages at once. Out of scope for v1.
- **TCC failure modes are user-hostile.** A user who clicks "Don't Allow" produces a sticky denial that requires the System Settings dance to reverse. Mitigation: clear pre-prompt copy, post-denial recovery doc in CLI output.
- **Two write paths to maintain** for Apple accounts (IMAP + AppleScript). Routing logic must be settled in the auth registry (`account.transport`) and tested for both default and override.
- **Single-platform.** The AppleScript bridge is macOS-only. If Mysa Mail ever ships on Linux, Apple accounts there have IMAP only. Acceptable given the local-first, single-user, macOS-primary product posture.
- **Testing complexity.** AppleScript scripts can't be unit-tested without a running `Mail.app`. We'll need a mocking layer at the `apple_script.py` subprocess boundary for unit tests, plus a manual smoke-test checklist for the scripts themselves.

### Neutral

- Same write surface as IMAP, so feature parity is achievable.
- Audit + idempotency story is identical to other providers (via outbox).

---

## 4. Alternatives Considered

### 4a. JavaScript for Automation (JXA) instead of AppleScript

**Why considered:** JXA is a "modern" alternative — JavaScript syntax against the same Open Scripting Architecture surface. Easier to read for engineers who don't have an AppleScript brain.

**Why rejected (for now):**
- Apple has not invested in JXA since macOS 10.10; the tooling and community are dormant.
- JXA's runtime is the same as AppleScript's; latency and TCC behaviour are identical.
- Real-world AppleScript samples for Mail.app are far more abundant; JXA samples are scarce and often outdated.
- We can revisit if Apple revitalizes JXA. Until then, AppleScript is the lower-risk choice.

### 4b. PyObjC + `NSAppleScript` framework bindings

**Why considered:** No subprocess overhead. Single Python process can hold a long-lived script context.

**Why rejected:**
- PyObjC is a heavy install dependency (~50MB, slow `pip install`, version-coupled to the Python build's framework layout).
- Failure modes inside the binding are opaque (segfaults instead of stderr).
- The subprocess shell-out is the simpler design that Tyler can debug with `osascript` directly. Per the Zen of Python: simple is better than complex; complex is better than complicated.

### 4c. EventKit / Mail.app file format reverse-engineering

**Why considered:** Write directly to `~/Library/Mail/V*/MailData/Envelope Index` (the file we already read in Phase 7a) and trigger Mail.app to re-read.

**Why rejected:**
- Apple does not document the write contract for this file. Read-only inspection is fair game; writing risks data loss.
- Mail.app caches state in-memory; even a perfect file write may be overridden by the running Mail.app process.
- Catastrophic failure mode: corrupted mailstore. Out of bounds for a local-first personal tool that should never break the user's mail.

### 4d. Do nothing — IMAP-only for Apple accounts

**Why considered:** Lowest-cost option. P3's Apple flow already plans IMAP.

**Why rejected:**
- Users who don't have an app-specific password (or don't know how to make one) are excluded.
- IMAP write-state is not reflected in Mail.app in real time; the consistency gap is a real UX paper cut.
- However: this IS the right v0 posture. **We ship IMAP-first in Phase 5d, then add this bridge as Phase 7b after multi-account works.** That's why this ADR stays Draft until the surface it composes against (Phase 5d auth) is real.

---

## 5. What blocks this from leaving Draft

This ADR cannot be marked **Accepted** until all of the following hold:

- [ ] **Phase 5d (`mysa_mail/auth/` multi-account) is shipped.** This ADR routes off `account.transport`. Without that column, there's nothing to route from.
- [ ] **`engine/jobs/apple_ops.py` exists.** Currently doesn't (per `GATE_CRITERIA.md` finding #1). Adding it is part of Phase 5d scope.
- [ ] **A live smoke test on macOS 15 (Sequoia)** of move + archive + delete + mark-read against a real test Apple ID via AppleScript, with TCC prompt accepted, producing the expected mailstore state.
- [ ] **The same smoke test on macOS 14 (Sonoma)** to verify multi-version coverage.
- [ ] **Latency benchmark:** single-op p50 < 500ms, p99 < 1.5s on Tyler's primary machine. Documented in commit message.
- [ ] **TCC denial UX validated:** a user who clicks "Don't Allow" sees a clear CLI message naming the System Settings remediation path.
- [ ] **Mocking strategy unit-tested:** `tests/unit/test_apple_script_bridge.py` exists with at least 6 tests covering: command construction, JSON I/O round-trip, AppleScript-error wrapping, exit-code mapping, subprocess timeout, missing-osascript fallback.
- [ ] **Audit + idempotency end-to-end:** an integration test confirms an EMAIL_MOVE via AppleScript bridge produces the same audit shape as the Graph/IMAP path (account_id, target_folder, change_log_id).
- [ ] **`mysa_mail/providers/apple_script.py` source is ≤ 600 lines** per the project's file-length budget.
- [ ] **Security review:** `osascript` invocation construction is reviewed for shell-injection risk (we vendor scripts as files and pass arguments via stdin JSON, but the input-construction site needs a checked eye).

When all of the above hold, change the status banner to `✅ Accepted (YYYY-MM-DD)` and update `HONKER_ARCHITECTURE_IMPL.md` §8 Phase 7b row to ✅ Done.

---

## 6. Out of scope for this ADR

- AppleScript-driven **calendar** integration. Mysa Mail's calendar surface is Graph-only today; an Apple-Calendar bridge is a separate ADR if/when needed.
- AppleScript for **other macOS apps** (Reminders, Notes, Contacts). Not part of Mysa Mail's surface.
- A **Swift-based helper application** as a richer alternative to `osascript`. If we ever ship this, it gets its own ADR. The minimum viable bridge does not require Swift.

---

## 7. Open questions

- **Should the AppleScript bridge be opt-in per account, or per operation?** Lean toward per-account (`account.transport='applescript'`) for v1 — simpler mental model. Revisit if users want IMAP for some ops and AppleScript for others.
- **Bulk-op batching strategy?** Probably "one script per bulk request, looping inside AppleScript" once we have benchmarks. Out of scope for v1.
- **How do we detect a TCC denial vs. other AppleScript errors?** `osascript` returns a specific error code (e.g. `-1743` "not authorized to send Apple events"). Worth catching explicitly and remediating to the user.
- **Sandbox compatibility?** If we ever ship Mysa Mail through the Mac App Store, the App Sandbox blocks AppleScript control of Mail.app by default. We're not pursuing MAS distribution, so this is theoretical.

---

## 8. References

- `HONKER_ARCHITECTURE_ADR.md` (ADR-002) — the engine + outbox this ADR composes against.
- `HONKER_ARCHITECTURE_IMPL.md` §8 Phase 7b — the phase tracker entry, which this ADR moves from "⏳ Deferred" → "⏳ Deferred (draft ADR-003)".
- `BUILD_GOALS.md` P7 — the goal that produced this ADR.
- `GATE_CRITERIA.md` — the adversarial review that flagged the missing `apple_ops.py` and shaped the prerequisites in §5.
- `requirements.md` §1 — the safety invariants that all destructive ops (including AppleScript-mediated) must respect.
- Apple's Mail scripting dictionary — viewable in Script Editor.app via `File → Open Dictionary…` → `Mail.app`.

---

*Draft. Implementation blocked on §5 checklist.*
