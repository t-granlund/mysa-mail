"""End-to-end tests for the honker engine transactional outbox.

These tests verify the critical invariant: a change_log row and a queue
job are committed together (both or neither).

.. note:: TODO(P3) — pytest-asyncio state-leak under full-suite ordering.

   When this module is invoked **standalone** (``pytest test_engine_outbox.py``)
   all 4 tests pass cleanly. When invoked as part of the full integration suite
   (``pytest tests/integration/ -m 'not network'``), 3 of the 4 fail because
   an earlier test in the order pollutes a global engine / pytest-asyncio event
   loop fixture. Affected tests:

     - TestTransactionalOutbox::test_enqueue_and_change_log_commit_together
     - TestTransactionalOutbox::test_rollback_prevents_both
     - TestTransactionalOutbox::test_multiple_operations_in_sequence

   The arbiter round-3 verdict (`GATE_VERDICT_R3.md`) and the planning-agent's
   pre-merge brief both flagged these as P3-intake. Triage options once P3
   opens: (a) make ``reset_engine`` idempotent across loops, (b) move to
   ``pytest-asyncio`` ``asyncio_mode="strict"`` with per-test loops, (c) mark
   xfail(strict=False) with a Beads-tracked link.

   This is **not** a regression introduced by P1/P2/P7 closure — it predates
   the session — but it must be resolved before P3 ships its own engine-pipe
   changes, because right now it silently masks any new state-leak we add.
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
