# FastAPI Production Hardening Patterns 2025-2026 — Raw Findings

> Sources: fastapi.tiangolo.com (Tier 1), httpx docs (Tier 1), Starlette docs (Tier 1), RFC 9457 (Tier 1 — IETF), purgatory/tenacity (Tier 2 — established OSS), Mysa Mail's own existing config (project context)

## FastAPI version landscape

- FastAPI **0.115.x** (Mysa Mail's pin) is the long-stable line as of mid-2026
- `0.115.0` released Sep 2024; `0.115.x` series has had ~6 patch releases since
- Starlette is the underlying ASGI toolkit; FastAPI 0.115 pairs with Starlette 0.40+
- Pydantic 2.x is required (Mysa Mail uses ^2.9.0 — current)
- Python 3.9+ supported; 3.11+ recommended for performance (faster asyncio, exception groups, taskgroups)

## 1. Circuit breaker patterns for external API calls

### The pattern

Three states (per the canonical Nygard description):
- **Closed** — calls pass through normally; failure counter increments on errors
- **Open** — calls fail fast (raise without trying); resets after a timeout
- **Half-open** — single trial call; if it succeeds, close; if it fails, reopen

For FastAPI calling Microsoft Graph / iCloud CalDAV / OpenAI:
- **Without a breaker:** every Graph API outage causes hundreds of stuck requests, exhausting your worker pool, taking your API down with the upstream.
- **With a breaker:** after N failures in a window, the breaker opens; subsequent calls return immediately with a 503-style error; the queue drains; user gets graceful degradation (cached data, partial results).

### Library options (Python, asyncio-compatible)

| Library | Last release | Notes |
|---|---|---|
| **purgatory** (mardiros) | Active 2024-2026 | https://github.com/mardiros/purgatory — async-native, in-memory or Redis backend, event hooks, fully typed. Built for Blacksmith microservice library. |
| **pybreaker** | 2024 | Most mature; supports asyncio in 1.0+ |
| **aiobreaker** | Stale (~2020) | Async-only fork of pybreaker; less maintained |
| **circuitbreaker** | 2023 | Sync-first, has async wrappers |

**Recommendation:** purgatory if you want clean async + Redis state-sharing across replicas; pybreaker if you want mature/stable.

### Pattern: circuit breaker + httpx + retries

```python
from purgatory import AsyncCircuitBreakerFactory
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import httpx

breaker_factory = AsyncCircuitBreakerFactory()

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=8),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
)
async def call_graph_api(url: str) -> dict:
    breaker = await breaker_factory.get_breaker(
        "ms-graph",
        threshold=5,           # 5 failures opens
        ttl=30,                # 30s before half-open trial
    )
    async with breaker:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
```

**Order matters:** retry is the *inner* decorator; the breaker wraps the whole retried operation. Otherwise the breaker counts every retry as a separate failure and trips spuriously.

### Per-dependency breakers

You typically want **one breaker per upstream**, not one global breaker:
- `breaker.ms-graph`
- `breaker.icloud-caldav`
- `breaker.openai`
- `breaker.anthropic`

This way an OpenAI outage doesn't open the Graph breaker. Mysa Mail's `services/` package is the natural home — wrap each service client constructor with its dedicated breaker.

## 2. Backpressure handling

FastAPI's backpressure story has three layers:

### Layer A — uvicorn worker concurrency

`uvicorn --workers N --limit-concurrency M` caps concurrent connections per worker. If you exceed the limit, uvicorn returns **503 Service Unavailable** at the socket level, with no Python overhead. This is the simplest "shed load when overwhelmed" mechanism.

For Mysa Mail (Microsoft Graph backend, mostly I/O bound): `--workers 1 --limit-concurrency 256` per small instance is reasonable. Async event loops handle thousands of simultaneous in-flight I/O tasks fine, but you don't want unbounded.

### Layer B — semaphores around expensive operations

```python
from asyncio import Semaphore

GRAPH_API_SEM = Semaphore(20)   # at most 20 concurrent Graph calls

async def fetch_message(message_id: str):
    async with GRAPH_API_SEM:
        return await graph_client.get_message(message_id)
```

This is **per-process** backpressure — bounds the concurrency on a specific upstream regardless of how many requests are in flight. Critical for not getting throttled by Graph's per-tenant rate limits (10000 reqs/10min for Mail.Read currently).

### Layer C — explicit queues

For batch endpoints (Mysa Mail's `TriageBatchRequest`, the daily-brief generator), use an explicit queue:
- Enqueue work items
- A bounded worker pool processes them
- The endpoint returns 202 Accepted with a job ID; client polls for status

DBOS `Queue` (`dbos.Queue("name", concurrency=N, rate_limit_per_sec=R)`) is the natural fit since Mysa Mail is already adopting DBOS. Configures concurrency *and* rate limits (e.g. "no more than 10 Graph calls/second") in one declaration.

### Slowapi rate limiting (already in Mysa Mail)

`slowapi` (in Mysa Mail's pyproject) gives per-IP / per-user rate limits at the API edge. This is a *different* layer — it protects against abusive clients. You still need internal backpressure for non-abusive but bursty workloads (e.g. a user triaging 1000 emails in a batch).

## 3. Structured error contracts (RFC 9457)

### The standard

**RFC 9457** ("Problem Details for HTTP APIs", **published 2023-07**, supersedes RFC 7807) defines a media type `application/problem+json` for machine-readable error responses:

```json
{
  "type": "https://api.mysamail.app/errors/graph-throttled",
  "title": "Microsoft Graph rate limit reached",
  "status": 429,
  "detail": "Tenant exceeded 10000 Mail.Read requests in 10 minutes",
  "instance": "/api/v1/triage/queue?cursor=abc123",
  "retry_after_seconds": 87
}
```

Required fields: `type`, `title`, `status`, `detail`, `instance`. Custom fields are allowed and recommended for machine-actionable info (`retry_after_seconds`, `correlation_id`, `validation_errors[]`).

### Implementation in FastAPI

There's no built-in support, but the pattern is:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel

class ProblemDetails(BaseModel):
    type: str
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    # Custom extensions
    correlation_id: str | None = None
    retry_after_seconds: int | None = None

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        media_type="application/problem+json",
        content=ProblemDetails(
            type=f"{API_BASE}/errors/validation",
            title="Request validation failed",
            status=422,
            detail=str(exc.errors()),
            instance=str(request.url.path),
            correlation_id=request.state.correlation_id,
        ).model_dump(),
    )
```

### Libraries

- **`fastapi-problem-details`** (small, recent) — adds RFC 9457 helpers
- **`asgi-correlation-id`** — generates per-request correlation IDs that propagate to all logs and error bodies (essential for production debugging)

Mysa Mail's existing global exception handler (per `DBOS_MIGRATION_PLAN.md` §2.1) "sanitizes output" — ideal place to standardize on RFC 9457.

## 4. API versioning strategies

Three industry-canonical approaches, each with FastAPI patterns:

### A. URL versioning (current Mysa Mail pattern)

`/api/v1/triage/queue` ← Mysa Mail today

**Pros:**
- Discoverable; visible in logs and OpenAPI
- Easy to introspect ("oh, this is a v1 endpoint")
- Can run v1 and v2 side-by-side under the same FastAPI app

**Cons:**
- "URL is forever"; you can never delete v1 without breaking clients
- Deprecation strategy must be communicated separately (headers, deprecation policy doc)

**Implementation:**
```python
v1_router = APIRouter(prefix="/api/v1")
v2_router = APIRouter(prefix="/api/v2")
app.include_router(v1_router)
app.include_router(v2_router)
```

### B. Header versioning

Client sends `Accept: application/vnd.mysamail.v2+json`. Server picks handler.

**Pros:**
- URL stays stable
- Cleaner per-resource versioning

**Cons:**
- Harder to debug (versions invisible in URL)
- Caching layers may not key on Accept header
- FastAPI doesn't natively dispatch on Accept; needs middleware

### C. Date-based versioning (Stripe-style)

Client sends `X-API-Version: 2026-01-15`. Server picks the schema/behavior set as of that date.

**Pros:**
- Granular evolution
- New customers default to "latest"
- Older customers pin to a date

**Cons:**
- Most complex to implement (Stripe maintains a lattice of "version diff" transformers)
- Overkill for personal-scale apps

### Best-practice annotations

FastAPI 0.115 supports:
- `deprecated=True` on individual routes (shown in OpenAPI)
- `tags=["v1", "deprecated"]` for grouping
- `summary=` / `description=` for migration notes

Add a `Deprecation: Sun, 11 Nov 2026 23:59:59 GMT` and `Sunset: Sun, 31 Dec 2026 23:59:59 GMT` response header on deprecated v1 routes (RFC 8594 — "Sunset" header).

## 5. What a production-grade FastAPI deployment looks like

Layers, in priority order:

### Reverse proxy / TLS termination
- **NGINX** or **Caddy** in front; TLS at the edge; HTTP/2 (or HTTP/3 with Caddy) downstream → uvicorn
- Or **Cloudflare** edge proxy; uvicorn-only origin
- HTTPS Strict Transport Security, `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`

### ASGI server
- **uvicorn** with `--workers $(nproc)` for CPU-bound, `--workers 1 --limit-concurrency 1000` for I/O-bound
- **Granian** is a Rust-based alternative; faster on benchmarks but smaller ecosystem
- `--proxy-headers --forwarded-allow-ips '*'` if behind a trusted proxy

### Middleware stack (in order; outermost first)
1. **CORS** (Starlette's `CORSMiddleware`) — restrict origins
2. **GZip** (`GZipMiddleware`) — compress responses >500 bytes
3. **TrustedHost** (`TrustedHostMiddleware`) — block Host-header attacks
4. **Correlation ID** (`asgi-correlation-id`) — request tracing
5. **Security headers** — `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Content-Security-Policy: ...` (Mysa Mail already has)
6. **Authentication** (custom)
7. **Rate limiting** (`slowapi`) — Mysa Mail already has
8. **Logging** (structlog request middleware)
9. **Metrics** (prometheus-fastapi-instrumentator)

### Lifespan-managed resources
The `@asynccontextmanager` lifespan is where you:
- Open the SQLAlchemy engine (`init_db()`)
- Open httpx client(s) for outbound calls (so connection pools persist)
- Launch DBOS (`DBOS.launch()`) and apply schedules (`DBOS.apply_schedules()`)
- Close everything cleanly on shutdown

Mysa Mail's `mysa_mail/main.py:create_app()` already does this correctly per the migration plan.

### Health/readiness contract
- `/` — service identity (200 always, even if degraded)
- `/health` — process is up (200 if Python is breathing)
- `/ready` — process can serve traffic (200 only if DB connection works AND critical upstream deps are reachable / breaker is closed)
- `/version` — git sha / package version / build timestamp

Mysa Mail already has all four. The `/ready` should additionally check:
- DBOS system DB connectivity
- App DB connectivity (lightweight `SELECT 1`)
- Optional: Graph reachability (cached, refreshed every 30s — don't actually call on every probe)

### Observability
- **Structured logs** — Mysa Mail uses `structlog` (good)
- **OpenTelemetry traces** — DBOS supports OTLP export natively (`enable_otlp=True`)
- **Metrics** — `prometheus-fastapi-instrumentator` gives request counts, latencies, status code histograms
- **Error tracking** — Sentry or self-hosted GlitchTip with the `sentry-sdk[fastapi]` integration

### Process supervision
- **systemd** for VPS deploys
- **Docker + a restart policy** for container deploys
- **Fly.io / Railway / Render** for managed PaaS (Mysa Mail's likely target per `research/fastapi-hosting-2025/`)

### Database concerns
- Connection pool sized to: `(workers × max_connections_per_worker) + DBOS pool size + 5 buffer < Postgres `max_connections`
- Mysa Mail caveat: DBOS defaults `sys_db_pool_size=20`. On a small Postgres (Fly.io's 256-conn default), running 4 worker replicas × (20 system + 10 app) = 120 conns — fine. On a managed Postgres with a 20-conn limit (some cheap tiers), you must lower DBOS's pool

### Security baseline
- Secrets in env vars only (never in repo) — Mysa Mail has `.env.example`
- TLS-only outbound (httpx defaults to verify=True; keep it)
- Pydantic strict mode for inputs (already on per ruff config — strict markers in `pyproject.toml`)
- `mypy --strict` (already on per `pyproject.toml`)
- `pip-audit` / `safety` in CI for dependency CVE scanning
- Pin `uvicorn[standard]` (Mysa Mail does)

### Deploy hygiene
- Single artifact (Docker image or built wheel)
- Reproducible builds (Mysa Mail has `poetry.lock`)
- Health check during rolling deploy — only mark new container ready after `/ready` returns 200 for N seconds
- Database migrations run as a separate one-shot job, not on every container start (`mysa-mail db migrate` is correct)

## 6. Specific patterns Mysa Mail should add

Looking at `pyproject.toml` and `DBOS_MIGRATION_PLAN.md` §2.1:

**Already present** (good):
- structlog, slowapi, security headers middleware
- Health endpoints (/, /health, /ready, /version)
- Pydantic 2 + Pydantic Settings
- mypy strict
- DBOS migration in progress

**Missing / recommended additions:**
1. **Circuit breakers** around `services/graph_client.py` and any future CalDAV / OpenAI clients — purgatory or pybreaker
2. **Tenacity retries** with exponential backoff at the step level (DBOS's built-in `@DBOS.step(retries_allowed=True, max_attempts=N)` covers this for workflow steps; but pure-async non-workflow code should use tenacity directly)
3. **RFC 9457 problem-details** response shape (small change to existing exception handler)
4. **`asgi-correlation-id`** for request tracing
5. **`prometheus-fastapi-instrumentator`** for metrics; export via DBOS's OTLP if you want one observability pipeline
6. **DBOS `Queue` rate limits** for Graph API calls — `Queue("graph-calls", concurrency=20, rate_limit_per_sec=10)`
7. **Sunset/Deprecation headers** when v2 routes start landing

## Cross-references

- FastAPI deployment concepts: https://fastapi.tiangolo.com/deployment/concepts/
- FastAPI advanced middleware: https://fastapi.tiangolo.com/advanced/middleware/
- FastAPI exception handling: https://fastapi.tiangolo.com/tutorial/handling-errors/
- httpx transports/retries: https://www.python-httpx.org/advanced/transports/
- RFC 9457 (Problem Details): https://www.rfc-editor.org/rfc/rfc9457
- RFC 8594 (Sunset header): https://www.rfc-editor.org/rfc/rfc8594
- purgatory: https://github.com/mardiros/purgatory
- tenacity: https://github.com/jd/tenacity
- asgi-correlation-id: https://github.com/snok/asgi-correlation-id
- prometheus-fastapi-instrumentator: https://github.com/trallnag/prometheus-fastapi-instrumentator
