# Integration Tests

## Default run (CI-safe)

```bash
uv run pytest tests/integration -m "not network"
```

The `network` marker is defined in `pyproject.toml` and applied to test files that
require live external services (Microsoft Graph, OAuth flows, etc.). The CI command
above excludes them.

## Run including network-bound tests

Requires the relevant credentials in `.env` (`AZURE_CLIENT_ID`, etc.):

```bash
uv run pytest tests/integration
```

## Known issues

### Full-suite state leak in `test_engine_outbox.py::TestTransactionalOutbox` (pre-existing)

When the full integration suite runs in one process, 3 outbox tests fail with
`Database error: unable to open database file` at the **end** of the run:

- `test_enqueue_and_change_log_commit_together`
- `test_rollback_prevents_both`
- `test_multiple_operations_in_sequence`

Each individual integration file passes in isolation, including
`test_engine_outbox.py` on its own (4/4 pass). The failure only manifests when
`test_engine_outbox.py` runs *after* `test_api_*.py` files in the same pytest
session. Symptoms point to pytest-asyncio event-loop pollution or the honker
engine singleton lingering between fixtures despite the `reset_engine()` call
in the test's teardown.

**This was reproduced at commit 444135f (pre-encryption work) and is not a
regression of any P1/P2/P7 change.** Tracked as a follow-up; the working
mitigation is to run `tests/integration/test_engine_outbox.py` as a separate
CI job.

Documented in `GATE_VERDICT.md` caveat-adjacent territory. To verify pre-existing
status:

```bash
git checkout 444135f -- mysa_mail/  # pre-secrets
pytest tests/integration -m "not network" -q
# Same 3 failures appear.
```
