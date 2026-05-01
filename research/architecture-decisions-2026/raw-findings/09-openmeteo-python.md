# Open-Meteo Python Client (`openmeteo-requests`) (April 2026)

> **Researcher:** web-puppy-2289fe
> **Use case:** Server-side weather lookup for briefings (forecast + current conditions). Project already depends on `httpx ^0.28`.

---

## TL;DR

✅ A maintained official Python SDK exists: **`openmeteo-requests`** (PyPI: 1.7.5, released 2026-01-19, MIT). Companion schema package: **`openmeteo-sdk`** (FlatBuffers schemas).

✅ The SDK provides a sync `Client` and an `AsyncClient`, integrates cleanly with `requests-cache` and `retry-requests`, and uses **FlatBuffers** (zero-copy → numpy / pandas / polars) instead of JSON for efficiency on time-series payloads.

⚠️ For a **single user, a few requests per briefing** (3×/day × N locations), the FlatBuffers payload is *over-engineered*. A direct `httpx` call to the JSON endpoint is ~10 lines, has zero extra dependencies, and is what Mysa Mail's stack is already aligned around. The SDK shines for data-science workloads pulling thousands of rows of hourly history.

🎯 **Recommendation for this project: call Open-Meteo with `httpx` directly** (already a dependency, async-native, plays well with DBOS `@DBOS.step`). Reach for `openmeteo-requests` only if/when you start ingesting bulk hourly history.

---

## 1. The official SDK at a glance

**PyPI:** https://pypi.org/project/openmeteo-requests/
**Source:** https://github.com/open-meteo/python-requests
**Schema repo:** https://github.com/open-meteo/sdk

| Attribute | Value |
|---|---|
| Latest version | **1.7.5** (Jan 19, 2026) |
| License | MIT |
| Underlying HTTP | `niquests` (a `requests`-compatible fork), so all `requests`/`requests-cache` middleware works |
| Async support | `openmeteo_requests.AsyncClient()` — works under asyncio |
| Wire format | **FlatBuffers** (set `Accept: application/x-flatbuffers`); SDK handles decode |
| Zero-copy interop | NumPy (`.ValuesAsNumpy()`), pandas, polars |
| Caching | Pass a `requests_cache.CachedSession` into `Client(session=...)` |
| Retries | Pass a `retry_requests.retry(session)` chain in |
| Multi-location / multi-model | Pass `latitude=[a,b]`, `longitude=[c,d]`, `models=[...]` — get array of responses |
| API auth | None for the free tier — no API key. Commercial tiers use `customer-` prefixed hostnames. |

### Minimal example (from official PyPI page, verified 2026-04-30)

```python
import openmeteo_requests

openmeteo = openmeteo_requests.Client()
url = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": 52.52,
    "longitude": 13.41,
    "hourly": ["temperature_2m", "precipitation", "wind_speed_10m"],
    "current": ["temperature_2m", "relative_humidity_2m"],
}
responses = openmeteo.weather_api(url, params=params)
response = responses[0]
current = response.Current()
temp = current.Variables(0).Value()              # ⚠️ positional, not by name
humidity = current.Variables(1).Value()
```

**Footgun:** FlatBuffers responses are positional. `Variables(0)` is whatever was first in your `current=[...]` list. Reorder the request and your reads silently change meaning. The JSON endpoint is keyed by name and is friendlier for small ad-hoc lookups.

---

## 2. The `httpx` direct alternative (recommended for Mysa Mail)

```python
import httpx
from typing import TypedDict

class CurrentWeather(TypedDict):
    temperature_2m: float
    relative_humidity_2m: float
    weather_code: int
    wind_speed_10m: float

@DBOS.step(retries_allowed=True, max_attempts=3, interval_seconds=2.0)
async def fetch_current_weather(lat: float, lon: float) -> CurrentWeather:
    async with httpx.AsyncClient(timeout=10.0) as client:
        r = await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
                "timezone": "auto",
            },
        )
        r.raise_for_status()
        return r.json()["current"]
```

Why this fits the project:
- **No new dependency** — `httpx ^0.28` is already in `pyproject.toml`.
- **Async-native** — fits FastAPI + DBOS workflow steps.
- **Named keys** — the JSON `current` block is `{"temperature_2m": 14.2, "relative_humidity_2m": 78, ...}`. No FlatBuffers positional gotcha.
- **DBOS step integration trivial** — wrap with `@DBOS.step(retries_allowed=True)` and you get free durable retry on transient network errors.

When to switch to the SDK:
- You start pulling **multi-week hourly history** (Historical Weather API back to 1940). Payload size in JSON balloons; FlatBuffers + zero-copy numpy is genuinely faster.
- You need to fetch many locations × many models × hourly time series in one call.
- You want polars/pandas DataFrames out the other end without a manual `pd.DataFrame(...)` step.

---

## 3. API surface relevant to briefings

Free, no-key endpoints:

| Endpoint | Purpose |
|---|---|
| `https://api.open-meteo.com/v1/forecast` | Forecast + current; up to 16 days ahead. Most useful for briefings. |
| `https://archive-api.open-meteo.com/v1/archive` | Historical weather (1940→). Useful for "this is the warmest March 14 in 5 years" type briefings. |
| `https://geocoding-api.open-meteo.com/v1/search` | Free geocoding for location names → lat/lon. |
| `https://air-quality-api.open-meteo.com/v1/air-quality` | PM2.5, ozone, etc. |
| `https://marine-api.open-meteo.com/v1/marine` | Wave height, swell. |

Useful current-weather variables for briefings: `temperature_2m`, `apparent_temperature`, `relative_humidity_2m`, `precipitation`, `weather_code` (WMO code → icon mapping), `wind_speed_10m`, `is_day`.

---

## 4. Free-tier limits (relevant for cost & rate-limit planning)

Source: https://open-meteo.com/en/terms (fetched 2026-04-30)

| Tier | Commercial use | Per-min | Per-hour | Per-day | Per-month |
|---|---|---|---|---|---|
| **Free / Open-Access (no key)** | ❌ Non-commercial only | ⚠️ 600 / min | ⚠️ 5,000 / hour | ⚠️ 10,000 / day | ⚠️ 300,000 / month |
| API Standard | ✅ | Unlimited | Unlimited | Unlimited | 1M / month |
| API Professional | ✅ | Unlimited | Unlimited | Unlimited | 5M / month |
| API Enterprise | ✅ | Unlimited | Unlimited | Unlimited | >50M / month |

**Mysa Mail implications:** Personal-assistant scale (≤ low thousands of users × 3 briefings/day × ~1 weather call) is well within the free non-commercial tier *if* the deployment is non-commercial. **For any commercial deployment, you must use a paid tier** even if call volume is tiny — the commercial gate is licensing, not throughput.

Cache aggressively. Open-Meteo updates current conditions roughly hourly; cache same-coordinate responses for 15–60 minutes to cut request volume by ~95%.

---

## 5. Sources & credibility

| Source | Tier | Currency | Notes |
|---|---|---|---|
| `https://pypi.org/project/openmeteo-requests/` | 1 (vendor primary) | v1.7.5, 2026-01-19 | Latest release, full docs incl. async client and caching pattern |
| `https://github.com/open-meteo/python-requests` | 1 (vendor primary) | Active | Repo for issue triage, schema versioning |
| `https://open-meteo.com/en/docs` | 1 (vendor primary) | Live | API endpoints, parameter reference |
| `https://open-meteo.com/en/terms` | 1 (vendor primary) | Live | Rate limits, commercial-use terms |

No conflicting authoritative sources found. The SDK is officially maintained by the Open-Meteo team (same GitHub org).
