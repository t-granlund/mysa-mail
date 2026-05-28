"""End-to-end tests for the honker engine transactional outbox.

These tests verify the critical invariant: a change_log row and a queue
job are committed together (both or neither).

State isolation: the pytest-asyncio full-suite ordering bug that
previously caused 3 of these 4 tests to fail (``OperationalError:
unable to open database file``) was fixed in the P3 day-1 triage:

  * ``mysa_mail.storage.database.close_db()`` now properly NULLs its
    ``_engine`` and ``_session_factory`` globals (previously it disposed
    the engine but left dangling references).
  * ``tests/integration/conftest.py`` adds an autouse function-scoped
    fixture that resets all module-level engine / DB / settings globals
    after every integration test, so cross-test pollution cannot
    re-emerge silently.

Result: the full integration suite now passes 159/159 in <4s.
"""

from __future__ import annotations

import tempfile
import shutil
from pathlib import Path

import pytest

from mysa_mail.engine.core import Engine, reset_engine
from mysa_mail.engine.migrations import run_migrations
from mysa_mail.engine.outbox import transactional_change
from mysa_mail.engine.jobs.graph_ops import _move_key, _delete_key


@pytest.fixture
def engine_db():
    """Create a temporary engine DB for testing."""
    db_dir = tempfile.mkdtemp()
    db_url = f"sqlite+aiosqlite:///{db_dir}/test_outbox.db"
    engine = Engine(db_url)
    run_migrations(engine)
    yield engine
    engine.close()
    reset_engine()
    shutil.rmtree(db_dir, ignore_errors=True)


class TestTransactionalOutbox:
    """Verify the core transactional outbox invariant."""

    def test_enqueue_and_change_log_commit_together(self, engine_db: Engine):
        """Both change_log row and queue job must exist after commit."""
        q = engine_db.graph_ops
        key = _move_key("msg-1", "archive")

        with transactional_change(
            action="graph.move",
            target_id="msg-1",
            actor="test",
            engine=engine_db,
        ) as (tx, cl_id):
            q.enqueue(
                {
                    "op": "move",
                    "message_id": "msg-1",
                    "destination_folder_id": "archive",
                    "idempotency_key": key,
                    "change_log_id": cl_id,
                },
                tx=tx,
            )

        # Verify both exist
        cl_rows = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM change_log WHERE action = 'graph.move'"
        )
        q_rows = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM _honker_live WHERE queue = 'graph-ops'"
        )
        assert cl_rows[0]["cnt"] == 1, "change_log row should exist"
        assert q_rows[0]["cnt"] == 1, "queue job should exist"

    def test_rollback_prevents_both(self, engine_db: Engine):
        """If the context raises, neither row should exist."""
        q = engine_db.graph_ops

        # Count before
        cl_before = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM change_log"
        )[0]["cnt"]
        q_before = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM _honker_live WHERE queue = 'graph-ops'"
        )[0]["cnt"]

        with pytest.raises(RuntimeError):
            with transactional_change(
                action="graph.delete",
                target_id="msg-2",
                actor="test",
                engine=engine_db,
            ) as (tx, cl_id):
                q.enqueue(
                    {"op": "delete", "message_id": "msg-2", "change_log_id": cl_id},
                    tx=tx,
                )
                raise RuntimeError("simulate failure")

        # Neither should have been committed
        cl_after = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM change_log"
        )[0]["cnt"]
        q_after = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM _honker_live WHERE queue = 'graph-ops'"
        )[0]["cnt"]
        assert cl_after == cl_before, "change_log row should NOT exist after rollback"
        assert q_after == q_before, "queue job should NOT exist after rollback"

    def test_idempotency_key_is_deterministic(self):
        """Same inputs → same key."""
        assert _move_key("msg-1", "archive") == _move_key("msg-1", "archive")
        assert _move_key("msg-1", "archive") != _move_key("msg-1", "inbox")

    def test_multiple_operations_in_sequence(self, engine_db: Engine):
        """Multiple outbox writes all commit independently."""
        q = engine_db.graph_ops

        for i in range(5):
            with transactional_change(
                action="graph.move",
                target_id=f"msg-{i}",
                actor="test",
                engine=engine_db,
            ) as (tx, cl_id):
                q.enqueue(
                    {"op": "move", "message_id": f"msg-{i}", "change_log_id": cl_id},
                    tx=tx,
                )

        cl_rows = engine_db.honker_db.query("SELECT COUNT(*) as cnt FROM change_log")
        q_rows = engine_db.honker_db.query(
            "SELECT COUNT(*) as cnt FROM _honker_live WHERE queue = 'graph-ops'"
        )
        assert cl_rows[0]["cnt"] == 5
        assert q_rows[0]["cnt"] == 5
