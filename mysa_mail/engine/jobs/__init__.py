"""Job handlers — the ONLY code allowed to call mutating provider APIs.

Each handler is an async function that receives a claimed job, inspects the
payload, checks idempotency, applies the rate limiter, calls the provider
API, and acks/retries/fails the job.

Handlers are registered with the queue's task decorator at import time.

See HONKER_ARCHITECTURE_IMPL.md §4.4 for the idempotency pattern.
"""
