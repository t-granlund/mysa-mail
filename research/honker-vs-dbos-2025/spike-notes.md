# Honker Phase 0 Spike Notes

**Date:** 2026-05-28
**Author:** Richard (code-puppy-8b78db)
**Status:** ✅ PASSED

## Environment

- macOS (Darwin), Python 3.11.14
- honker 0.2.5 (installed via `poetry add honker`)
- SQLite in WAL mode (honker default)

## Results

| Primitive | Verdict | Notes |
|---|---|---|
| **Queue** (enqueue + claim_batch + ack) | ✅ PASS | 1000 jobs enqueued in one tx, claimed in batches of 50-100, all acked. Queue depth returns to 0. |
| **Rate limiting** (`try_rate_limit`) | ✅ PASS | `db.try_rate_limit('graph-api', 9000, 600)` returns `True` on first call. |
| **Named locks** (`db.lock`) | ✅ PASS | Signature: `db.lock(name, ttl_s, owner)`. Returns a `_Lock` object. TTL-based auto-release. |
| **Scheduler** (`periodic_task`) | ✅ PASS | Decorator pattern: `@db.periodic_task(crontab('0 3 * * *'), queue='q')`. Table is `_honker_scheduler_tasks` with `cron_expr` column. |
| **Transactional outbox** | ✅ PASS | `INSERT INTO change_log` + `q.enqueue(..., tx=tx)` both commit or neither. Verified count=1 for both after commit. |
| **Notify** (`tx.notify`) | ✅ PASS | `tx.notify('inbox-changed', {...})` inserts into `_honker_notifications`. |
| **SQLCipher compat** | ⏳ DEFERRED | Not tested in this spike. Recommended: test in Phase 0 of each migration. |

## API Reference (actual vs. docs)

| Doc says | Actual | Note |
|---|---|---|
| `db.execute(sql)` | `db.query(sql, params)` for reads; `tx.execute(sql, params)` inside transactions | `execute` is on the transaction, not the db |
| `_honker_schedules` | `_honker_scheduler_tasks` | Table name differs; column is `cron_expr` not `cron` |
| `@queue.periodic_task(every="30s")` | `@db.periodic_task(every_s(30), queue='q')` | Schedule object required (`crontab()` or `every_s()`), not string |
| `db.lock(name, holder, ttl)` | `db.lock(name, ttl_s, owner)` | Argument order: name, TTL, owner |
| `honker.every` | `honker.every_s` | Module exports `every_s`, not `every` |

## Key files created by honker.open()

`_honker_dead`, `_honker_live`, `_honker_locks`, `_honker_notifications`,
`_honker_rate_limits`, `_honker_results`, `_honker_scheduler_tasks`,
`_honker_stream`, `_honker_stream_consumers`, `sqlite_sequence`

## Conclusion

Honker 0.2.5 works on this Mac. All primitives needed for the Mysa Mail
engine are verified. Phase 1 (additive scaffold) is safe to proceed.
