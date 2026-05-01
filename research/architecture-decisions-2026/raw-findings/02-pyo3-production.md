# PyO3 Production Readiness — Raw Findings (April 2026)

> Sources: pyo3.rs (Tier 1 — official docs), github.com/PyO3/pyo3 (Tier 1 — primary repo), production user public repos (Tier 1)

## Project health

GitHub: https://github.com/PyO3/pyo3
- **15.6k stars, 960 forks**
- 259 open issues, 81 open PRs (active, but managed)
- Maintainer: davidhewitt (BDFL-style, hyper-active)
- Apache-2.0 / MIT dual license
- License-cleaned for commercial use without obligation

## Recent release timeline (verified at github.com/PyO3/pyo3/releases)

| Version | Date | Highlights |
|---|---|---|
| **0.28.3** | 2026-04-02 | Stability fixes (`Python::attach` startup race; `PyBytesWriter` soundness on 3.15-pre; deadlock fix on enum into_pyobject) |
| 0.28.2 | 2026-02-18 | **0.28.0/0.28.1 yanked** — soundness fix for subclassing native types with abi3 + 3.12+ |
| 0.28.0 | 2026-02-01 | `__init__` for `#[pyclass]`, `#[deleter]`, abi3 native subclassing for 3.12+, **MSRV → Rust 1.83**, switch `#[pymodule]` to PEP 489 multi-phase init (preps for subinterpreters) |
| 0.27.0 | 2025-10-19 | First release tested against Python **3.14 final**; dropped PyPy 3.9/3.10; reworked `FromPyObject` trait |
| 0.26.0 | 2025-08-29 | Renames: `Python::with_gil` → **`Python::attach`**, `Python::allow_threads` → **`Python::detach`** (reflects free-threaded Python). Free-threaded **3.14t** support. MSRV → 1.74 |
| 0.25.0 | 2025-05-14 | Python 3.14 beta support, `experimental-inspect` autogen type stubs |

**Compatibility:** Python 3.7+ (CPython), PyPy 7.3+ (3.9+), GraalPy 24.0+ (3.10+). Free-threaded 3.13t/3.14t supported.

**Velocity:** ~5 minor releases/year, monthly patch releases. **Frequent breaking changes** (renames, trait reworks) but each comes with a migration guide. Patch releases are clean — 0.28.0 and 0.28.1 being yanked for soundness is notable but the response time was 17 days, signaling responsive maintainership.

## Production users (high-profile, public, all Tier 1 verifiable)

From the official "Examples" list at https://pyo3.rs and observed production usage:

| Project | Domain | What PyO3 enables |
|---|---|---|
| **pydantic-core** | Validation engine for Pydantic v2 | Entire validation hot path. Article: "How Pydantic V2 leverages Rust's Superpowers" (2023-02-04, by Samuel Colvin) |
| **polars** | DataFrame library | Python frontend over a Rust columnar engine; competes with pandas |
| **cryptography** | Python crypto stdlib alternative | Migrated select hot paths to Rust; security-critical |
| **tokenizers** (HuggingFace) | NLP tokenization | The default tokenizer for transformers ecosystem |
| **orjson** | Fast JSON | Drop-in `json` replacement; one of the fastest in Python |
| **ormsgpack** | MessagePack | Same author, msgpack |
| **tiktoken** (OpenAI) | BPE tokenizer | Used in production by ChatGPT/GPT-4 |
| **deltalake-python** | Delta Lake bindings | Python interface over delta-rs |
| **datafusion-python** (Apache) | SQL query engine | Apache project's Python bindings |
| **granian** | Python HTTP server | Rust-based ASGI/WSGI server |
| **jsonschema** (Python-jsonschema-rs) | JSON Schema validator | High-performance |
| **css-inline** | CSS inlining | Email-tooling adjacent |
| **rust-numpy** | NumPy bindings | Reference integration |

**Headline:** if you `pip install pydantic`, you are running PyO3 in production. This is true of essentially every modern Python service. The library is more battle-tested than 99% of pure-Python projects.

## Build & deployment complexity (the operational cost)

### Build toolchain

You need both Rust *and* Python toolchains at build time:
- **`maturin`** (https://github.com/PyO3/maturin) — recommended; one-command `maturin develop` for dev, `maturin build` for wheels. Replaces setup.py / setuptools-rust for most use cases.
- **`setuptools-rust`** — older, more flexible, integrates with existing `setup.py`.

For consumers (`pip install`), no Rust toolchain needed *if* the maintainer publishes wheels for the target platform. Wheels are built per (Python version × OS × architecture × glibc), so a typical project ships:
- manylinux2014 x86_64, manylinux2014 aarch64
- musllinux_1_2 x86_64 (Alpine)
- macOS x86_64, macOS arm64
- Windows x86_64
- × Python 3.9, 3.10, 3.11, 3.12, 3.13, 3.13t, 3.14, 3.14t

That's ~30-50 wheels per release. **`cibuildwheel`** in CI handles this cleanly (used by pydantic-core, cryptography, and most of the projects above). GitHub Actions matrix → 15-30 minute build times.

### `abi3` to reduce wheel matrix

PyO3 supports the **stable ABI** via `abi3-py39` (or higher) cargo features. With abi3, you ship one wheel per OS/arch that works for *all* Python ≥ 3.9, cutting the matrix by ~6x. Trade-off: some PyO3 features (notably some optimization patterns and some type subclassing tricks) are restricted under abi3. Most projects can adopt abi3 without code changes; some (polars, pydantic-core) ship per-version wheels for max performance.

### Debugging

Debugging Rust↔Python is genuinely harder than pure Python:
- Rust panics surface as `pyo3_runtime.PanicException` in Python — recoverable but verbose.
- `RUST_BACKTRACE=1` gives Rust stack at point of panic; Python stack is separately available.
- IDE tooling: VS Code with `rust-analyzer` + Python debugpy works but step-through across the FFI boundary is awkward — debugging stops at the Rust binding boundary.
- Memory issues are mostly handled by PyO3 (RAII, reference counting), but can manifest as deadlocks if you misuse the GIL — `Python::attach`/`detach` (formerly `with_gil`/`allow_threads`) require care in async code.
- `pyo3-log` bridges Rust `log` macros to Python's `logging` module — works well, recommended for ops.
- OpenTelemetry tracing in Rust → spans available in Python via the `opentelemetry` Python SDK.

### Docker / deploy

Most production deployments use multi-stage Docker:
- Stage 1: `rust:1.83-slim` + `python:3.12-slim`, build the wheel with `maturin build --release`
- Stage 2: `python:3.12-slim` + `pip install ./target/wheels/*.whl`

Final image is small (~150 MB) since the Rust toolchain is dropped. Build time ~3-8 min on a small CI runner; `cargo` caching helps a lot.

### Cost summary (Mysa Mail context)

| Concern | Pure Python (subprocess to Rust CLI) | PyO3 (in-process FFI) |
|---|---|---|
| **Latency per call** | 5-50 ms (subprocess spawn + IPC) | Microseconds (function call) |
| **Memory model** | Separate processes, copy data via stdin/stdout/JSON | Shared memory with Python heap |
| **Build complexity** | Compile a Rust binary, ship alongside Python | Compile a Rust extension module, distribute as wheel |
| **CI complexity** | One Rust build, one Python build | Matrix of (OS × Python × arch) wheel builds |
| **Deploy complexity** | Two artifacts to deploy, version-skew possible | One Python package, single source of truth |
| **Debugging** | Process boundary = clean separation, easy logs | FFI boundary = careful, mixed stack traces |
| **Type safety** | JSON/protobuf at boundary, runtime-checked | Rust types ↔ Python types, compile-time-checked on Rust side |
| **Failure mode** | Subprocess crashes; supervisor can restart it | A Rust panic in a hot path can kill the whole Python process if uncaught |
| **Use case fit** | One-shot CLIs, batch jobs, infrequent calls | Hot loops, per-request validation, large data exchange |

## Comparison: PyO3 vs subprocess/CLI integration

For the Mysa Mail use case (calendar/reminders/email backend), the **subprocess pattern is operationally simpler** unless one of these applies:

1. **You're calling Rust thousands of times per request.** PyO3 wins on latency.
2. **You're exchanging large data (>1 MB).** PyO3 wins on memory copies.
3. **You need fine-grained types across the boundary.** PyO3's `#[pyclass]` exposure is much cleaner than JSON serialization.
4. **You want deterministic error propagation.** PyO3 lets Rust `Result::Err` become a Python exception cleanly.

For workflows like "fetch calendar events once a minute" (10s-of-calls, modest data), **subprocess is plenty.** You ship one Rust binary as part of your container, call it via `asyncio.create_subprocess_exec`, parse JSON output. Skip the wheel matrix entirely. This is what the `tokei` Rust binary does for editor integration; what `ripgrep` does inside VS Code; what the `1Password CLI` does inside the 1Password app.

## When subprocess is dangerously naive

Subprocess gets ugly when:
- The operation is **stateful** (e.g. a long-running session, an open file handle). Then you need IPC (Unix sockets, pipes) — which is most of what PyO3 gives you for free.
- You need to **stream** results. JSON over stdout works but you reinvent framing.
- The Rust process needs **secrets** that the Python process has — you have to pass via env vars (visible in `/proc`) or pipes (more code).

For Mysa Mail's putative Rust→Python migration: if the Rust subsystem is doing one-shot operations (e.g. "fetch all calendar events for the next 7 days, return as JSON"), subprocess is perfect. If it's running a long-lived sync loop with shared state, PyO3 or a separate microservice make more sense.

## Real-world articles & evidence

From the official "Articles and other media" list at pyo3.rs:

- **"Making Python 100x faster with less than 100 lines of Rust"** (2023-03-28, Ohad Ravid) — concrete benchmark, ~4 min read. Uses PyO3 to replace a numpy hot loop.
- **"How Pydantic V2 leverages Rust's Superpowers"** (2023-02-04, Samuel Colvin) — narrative of moving Pydantic's validation engine from Python to Rust; quantifies 5-50× perf wins on common workloads.
- **"How we extended the River stats module with Rust using PyO3"** (2022-12-23) — incremental migration of a Python ML library.
- **"Incrementally porting a small Python project to Rust"** (2021-04-29, Davis Silverman) — direct match for the Mysa Mail Rust-absorption question, explicit incremental strategy.
- **"Vortexa - Integrating Rust into Python"** (2021-04-12) — production case study of a shipping-data company moving hot paths to Rust.

## Safety and security

- PyO3 itself does not introduce unsafety beyond the FFI boundary; the `unsafe` blocks are localized to the `pyo3-ffi` crate, audited regularly. The 0.28.0/0.28.1 yank in Feb 2026 demonstrates a fast soundness-fix turnaround (within 17 days).
- **CVE history:** PyO3 has had soundness issues (most recently the abi3 native-subclassing issue fixed in 0.28.2) but no security CVEs in the GitHub Advisories database as of crawl. Search: https://github.com/PyO3/pyo3/security/advisories — empty.
- **Supply chain:** Rust dependencies are visible in `Cargo.toml`, audited by `cargo audit`. Python wheels go through PyPI normally.

## Free-threaded Python (the looming change)

Python 3.13t (released Oct 2024) and 3.14t introduce free-threaded ("no-GIL") interpreters. PyO3 0.26 renamed `Python::with_gil` → `Python::attach` to reflect this, and 0.26+ supports the free-threaded build out of the box. Production users (pydantic-core, polars) are testing on 3.14t now.

For Mysa Mail (3.11+), this is a future consideration — not relevant today, but worth knowing PyO3 is leading the ecosystem here, not lagging.

## Verdict for this project

**For Mysa Mail's putative Rust absorption:** PyO3 is technically excellent and battle-tested, but **operationally heavier** than subprocess for the likely workloads (calendar/email integrations, periodic jobs). The wheel matrix and build complexity buy ~10-100x latency improvement that you probably don't need for I/O-bound tasks dominated by network calls to Microsoft Graph / iCloud CalDAV.

**Recommendation preview** (full version in recommendations.md):
- If the existing Rust system is doing one-shot or batched I/O: **rewrite in pure Python**, skip the FFI entirely.
- If the existing Rust system has hot inner loops (parsing, crypto, dataframe ops): **wrap with PyO3** via maturin.
- If the existing Rust system is its own service (HTTP server): **either keep it as a service** (and call it via httpx) or **port to FastAPI** if you want one deployment unit.

## Cross-references

- PyO3 user guide (stable): https://pyo3.rs/v0.28.3/
- PyO3 main: https://pyo3.rs/main/
- PyO3 GitHub: https://github.com/PyO3/pyo3
- maturin: https://github.com/PyO3/maturin
- cibuildwheel: https://github.com/pypa/cibuildwheel
- pydantic-core (canonical example): https://github.com/pydantic/pydantic-core
- polars (canonical example): https://github.com/pola-rs/polars
