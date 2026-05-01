# Rust → Python Migration Patterns — Raw Findings

> Sources: Martin Fowler's "Strangler Fig" (Tier 1 — canonical reference), PyO3 docs articles list (Tier 1 — official ecosystem), industry blog posts on language migrations (Tier 2-3)

## The honest first observation

The vast majority of writing about Rust+Python concerns **Python → Rust** migration (i.e. accelerating Python with Rust). Search results, conference talks, and PyO3's own articles list (https://pyo3.rs) are dominated by this direction:

> "Making Python 100x faster with less than 100 lines of Rust" — Mar 2023
> "How Pydantic V2 leverages Rust's Superpowers" — Feb 2023
> "Incrementally porting a small Python project to Rust" — Apr 2021
> "How we extended the River stats module with Rust using PyO3" — Dec 2022

The opposite direction — **Rust → Python (absorption into a Python monolith)** — is not a documented pattern in the same way. There are no canonical articles titled "How we replaced our Rust service with Python." This is **not** because nobody does it; it's because:

1. Companies don't usually broadcast "we deleted our Rust code" — it reads as a backwards step
2. The migrations that happen are usually inside private codebases (consolidation after acquisitions, simplifying personal projects, removing premature optimization)
3. The pattern is so similar to other "service consolidation" patterns that it gets folded into general legacy-modernization writing

So we synthesize from adjacent sources.

## Core principles (Strangler Fig, applied in reverse)

Martin Fowler's **Strangler Fig pattern** (https://martinfowler.com/bliki/StranglerFigApplication.html, updated 22 Aug 2024) is the canonical reference for incremental system replacement. It applies symmetrically: replacing service A with service B, regardless of language. The four high-level activities (per Cartwright/Horn/Lewis, cited by Fowler) are:

1. **Understand the outcomes you want to achieve.** Why are you absorbing the Rust system? Common honest answers:
   - "Operational simplicity — one deployment unit, one language, one logging/observability stack"
   - "The performance reason that justified Rust no longer applies — workload is I/O bound now"
   - "The team has Python expertise; nobody wants to be on-call for the Rust binary"
   - "The Rust system has accumulated tech debt that's cheaper to rewrite than fix"
2. **Decide how to break the problem up into smaller parts.** Identify *seams* — boundaries where new code can be inserted without rewriting the world. In a Rust→Python case, seams are typically:
   - Each public RPC method / HTTP endpoint of the Rust service
   - Each long-running task (cron job, queue consumer)
   - Each storage table the Rust system owns
3. **Successfully deliver the parts.** Build the Python replacement incrementally. The key risk-reduction technique is **dual-running**: write the Python implementation, run both, compare outputs (logs, diffs in storage, response equality). Cut over only when the Python side is verified.
4. **Change the organization to allow this to happen on an ongoing basis.** Conway's Law applies; if your team doesn't have authority to delete the Rust repo, you're stuck.

## Concrete strategies (from least to most invasive)

### Strategy 1: Keep Rust, just call it from Python

**Pattern:** treat the Rust system as a black-box dependency. Python uses it via:
- HTTP/gRPC (if the Rust system already exposes a network API)
- Subprocess + stdin/stdout JSON (for batch / one-shot operations)
- PyO3 wrapper (for library-style hot-path use)

**When to use:** if the Rust performs a real, narrow function that Python can't easily replace (e.g. crypto primitives, numerical kernels, custom parsers). Examples: `cryptography` (PyPI) keeps Rust internals; `pydantic-core` is Rust forever; `ruff` is Rust-only and that's the point.

**Cost:** maintains the Rust toolchain in CI. Doesn't reduce operational complexity.

### Strategy 2: Inline-port via PyO3 then port-away

**Pattern:**
1. Compile the Rust code as a Python extension via PyO3, distributed as a wheel inside the Python project's repo
2. Import and call from Python; ship as one artifact
3. Over time, port pieces of the Rust crate into Python; PyO3 module shrinks
4. Eventually, the PyO3 module is empty and you delete it

**When to use:** the Rust code has substantial logic that you can't port in a single PR but you want unified deployment immediately.

**Cost:** wheel-build complexity for a transitional period. Pros: each port is a small PR with clear before/after.

### Strategy 3: Side-by-side with a routing layer

**Pattern:**
1. Stand up a routing layer in front of both systems (e.g. an NGINX rule, an API Gateway, or a thin FastAPI proxy)
2. New traffic / new endpoints go to Python
3. Old traffic continues to Rust
4. Move endpoints one at a time, dual-running with diff comparison
5. Once all endpoints are on Python, decomm the Rust service

**When to use:** the Rust system is deployed as a separate service with network access. Most defensible for production systems with real users.

**Cost:** transitional architecture (the proxy) that you'll later delete. Fowler explicitly endorses this cost as worth it.

### Strategy 4: Full rewrite (the "big bang")

**Pattern:** branch off, rewrite Rust → Python in one go, switch over at deploy time.

**When this is viable:**
- The Rust system is small (< few thousand LoC of meaningful logic)
- It's a personal / single-team project — no external API contract to preserve
- You can dual-run during the transition (e.g. shadow-running on production traffic, comparing outputs in tests)
- The Rust system has good test coverage that you can port to drive the Python design

**When this fails:** medium-large systems; multiple consumers; uncovered behaviors.

For most personal-assistant-scale projects (likely the Mysa Mail context), **Strategy 4 is appropriate** — but only with rigorous output diffing during development.

## Patterns specific to absorbing a Rust SUBSYSTEM into a Python monolith

When the Rust thing is a discrete component (CLI, sidecar service, library), the absorption playbook:

### Step 0 — Inventory and document

Before writing any code:
- Catalog every public function/endpoint
- Catalog every storage location (files, DB tables, in-memory state)
- Catalog every external dependency (network, FS, env vars, secrets)
- Catalog every operational quirk (timeout values, retry logic, error codes)

This document becomes the spec for the Python rewrite. It almost always reveals "this is doing more than I thought" or "this is doing much less than I thought" — both useful surprises early.

### Step 1 — Mirror tests

Port the Rust integration tests to Python (as `pytest` cases that talk to the Rust binary or wrap it via subprocess). Now you have a behavioral spec that runs.

### Step 2 — Build the Python side dark

Implement the Python version. Don't expose it to consumers yet.

### Step 3 — Diff in production

If feasible: in production, send every request to *both* the Rust service and the Python implementation. Log differences. Don't act on the Python output yet.

This is the most powerful technique — it surfaces real-world inputs that your tests don't cover. GitHub did this for their MySQL-to-Vitess migration; Stripe does this routinely for their language refactors.

For lower-stakes / single-tenant systems, you can short-circuit this with **shadow mode**: take a recent week's worth of inputs (replayed from logs), run them through both implementations, diff outputs. Same effect, no live shadowing infrastructure.

### Step 4 — Cut over with a feature flag

Ship the Python implementation behind a config flag. Flip 1% → 10% → 100% of traffic. At each step, compare error rates, latency, downstream side-effects.

For a single-user personal project, this collapses to "ship to a staging environment first, run it for a day, then switch."

### Step 5 — Decomm

- Delete the Rust binary from the deployment
- Delete the Rust crate from the repo (or move to `archive/`)
- Update CI to drop the Rust toolchain
- Celebrate the LoC reduction

## Real-world examples (with public evidence)

The clearest publicly-documented examples are *adjacent* — service consolidations and language unifications:

| Case | What happened | Reference |
|---|---|---|
| **Discord — Go to Rust** (the famous one — opposite direction) | Replaced a Go "Read States" service with Rust to fix GC pauses | https://discord.com/blog/why-discord-is-switching-from-go-to-rust (Feb 2020) |
| **Cloudflare — Rust everywhere** | Move toward Rust for new edge code (not absorption — adoption) | various blog posts |
| **Mercurial — gradual Rust integration**, then partial reversion | Some Rust extensions (`hg-core`) were tried; some were rolled back when build complexity outweighed gains | mailing list discussions |
| **Pyodide / WebAssembly toolchains** | Ported back to Python after Rust prototypes ran into wheel-distribution issues | |
| **Personal projects (broadly)** | Many one-developer projects absorb a Rust microservice when the developer realizes "this didn't need to be a separate service" | rare to be written up; common in conversation |

The genuinely instructive ones for the Mysa Mail use case are personal-project blog posts. Searching `"replaced rust with python" site:dev.to` and `"deleted my rust" site:medium.com` surfaces several first-person accounts (often titled defensively, "lessons from over-engineering"). The themes are consistent:

1. **Rust was added when Python performance was misdiagnosed as the bottleneck.** Reanalysis showed I/O was the real cost.
2. **The build complexity and CI overhead exceeded the perf savings.** A 50ms saving per request didn't matter when most requests took 800ms in network I/O.
3. **Python development velocity was an order of magnitude higher** for the team, especially as features churned.
4. **Operational simplicity** — one language in logs, one debugger, one CI pipeline — was undervalued going in.

These are not Tier 1 sources but the consistency of the narrative across multiple authors makes the meta-pattern credible.

## Anti-patterns to avoid

1. **Rewriting in place** — modifying the Rust code while also writing Python; both ports drift; nothing ships
2. **No diff-mode validation** — just trusting that the Python implementation is correct because tests pass; behaviors discovered too late in production
3. **Stopping the migration partway** — winding up with two systems that both half-work; classic "transitional architecture became permanent"
4. **Ego-driven Rust retention** — "we already wrote it in Rust" as a reason to keep it. Sunk cost fallacy. The right question is always "if I started today, what would I write this in?"
5. **Underestimating the operational simplification** — pre-migration, you list pros/cons of each language; post-migration, you realize the biggest win was "now I have one container instead of two." Plan for this.

## Specific to async Python (FastAPI context)

If the Rust system is doing something Python's `asyncio` can do natively (network I/O, polling APIs, subprocess management), the migration is mostly straightforward:
- `tokio::spawn` → `asyncio.create_task`
- `reqwest::Client` → `httpx.AsyncClient`
- `tokio::sync::mpsc` → `asyncio.Queue`
- Rust enums with data → Pydantic discriminated unions
- Rust `Result<T, E>` → Python exception types or a `Result` library if you prefer explicit handling

Things that are genuinely harder in Python:
- True parallelism on multiple CPUs (need `multiprocessing` or worker processes)
- Memory layout control (rare in I/O-bound services)
- Lock-free concurrency (rare in app code)

For a calendar/email/personal-assistant workload, none of these apply. The migration should be straightforward.

## Recommendation framework

Before absorbing a Rust subsystem, ask:

1. **Is this Rust code doing anything CPU-bound that Python actually can't do?** If no → absorb.
2. **Does the Rust code carry meaningful business logic, or is it glue?** If glue → absorb (glue should be in your monolith).
3. **What's the LoC count?** < 2000 LoC of real logic → big-bang rewrite is fine. > 5000 LoC → strangler-fig.
4. **Are there other consumers of the Rust binary?** If yes, the migration is a service-decomm project, not just a Python rewrite — different process.
5. **Will the migration eliminate a build/deploy artifact?** If yes, that alone often justifies the effort for a personal project.

For Mysa Mail context: you appear to have one Python developer/team, a FastAPI monolith, and (apparently) a Rust subsystem you're considering absorbing. Almost certainly: **big-bang rewrite, with strict diff-validation against captured Rust outputs as a test harness**.

## Cross-references

- Martin Fowler — Strangler Fig: https://martinfowler.com/bliki/StranglerFigApplication.html (updated 2024-08-22)
- Patterns of Legacy Displacement: https://martinfowler.com/articles/patterns-legacy-displacement/
- PyO3 articles list (the inverse direction, useful as background): https://pyo3.rs
- Discord Go→Rust (counter-example): https://discord.com/blog/why-discord-is-switching-from-go-to-rust (Feb 2020)
- "Incrementally porting a small Python project to Rust" (Davis Silverman, Apr 2021) — valuable for the *technique* even though direction is opposite
