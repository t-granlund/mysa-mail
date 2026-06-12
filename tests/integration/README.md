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

### Full-suite state leak in `test_engine_outbox.py::TestTransactionalOutbox` — ✅ **RESOLVED (P3 day-1)**

**Status:** Fixed. Full integration suite passes 159/159 in <4s.

**Was:** Running the full integration suite in one process triggered
`Database error: unable to open database file` on three outbox tests
(`test_enqueue_and_change_log_commit_together`, `test_rollback_prevents_both`,
`test_multiple_operations_in_sequence`) plus
`test_api_subscriptions::test_list_requires_auth`. Each test passed standalone.

**Root cause** (confirmed by direct probing):

1. `mysa_mail.storage.database.close_db()` disposed the SQLAlchemy engine but
   left the module-level `_engine` and `_session_factory` globals pointing at
   the now-disposed object.
2. No autouse cleanup between integration tests, so any fixture that flipped
   `DATABASE_URL` to `:memory:` (e.g. `fresh_db`, `test_db`) left poisoned
   globals behind for later tests using `TestClient(app)` lifespan.
3. Lifespan startup recreated SQLAlchemy state but the honker `Engine`
   singleton (`engine.core._engine`) and `app.state.engine` accumulated
   per-TestClient, exceeding the Rust extension's tolerance and producing
   the OS-level "unable to open database file" error.

**Fix:**

* `mysa_mail/storage/database.py::close_db()` now NULLs `_engine` and
  `_session_factory` after disposing.
* `tests/integration/conftest.py` adds an autouse function-scoped fixture
  that resets all module-level engine / DB / settings globals after every
  integration test.

Verify:

```bash
uv run pytest tests/integration -m "not network" -q
# → 159 passed in <4s
```
