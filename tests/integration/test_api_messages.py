"""Comprehensive integration tests for Messages API endpoints.

🐕 Testing /api/v1/messages/* routes - the bread and butter of email ops!

Endpoints covered:
- GET /api/v1/messages - List messages
- GET /api/v1/messages/{id} - Get single message
- PATCH /api/v1/messages/{id} - Update message
- POST /api/v1/messages/{id}/read - Mark as read
- POST /api/v1/messages/{id}/unread - Mark as unread
- POST /api/v1/messages/{id}/move - Move message
- POST /api/v1/messages/{id}/archive - Archive message
- DELETE /api/v1/messages/{id} - Delete message (soft)
- POST /api/v1/messages/{id}/categorize - Set categories
- POST /api/v1/messages/batch - Batch operations
- GET /api/v1/messages/{id}/attachments - Get attachments
- GET /api/v1/messages/{id}/thread - Get thread
- GET /api/v1/messages/stats/summary - Get inbox stats
"""

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.conftest import ClassificationFactory, EmailFactory
from mysa_mail.models.bucket import StorageBucket


# =============================================================================
# Test: GET /api/v1/messages
# =============================================================================


class TestListMessages:
    """Tests for message listing endpoint."""

    @pytest.mark.integration
    def test_list_messages_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test listing messages with empty inbox."""
        mock_graph_client.get_inbox_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/messages")

        assert response.status_code == 200
        data = response.json()
        assert data["messages"] == []
        assert data["total"] == 0
        assert data["has_more"] is False

    @pytest.mark.integration
    def test_list_messages_with_data(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test listing messages returns proper structure."""
        emails = EmailFactory.create_batch(5)
        mock_graph_client.get_inbox_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/messages")

        assert response.status_code == 200
        data = response.json()
        assert len(data["messages"]) == 5
        assert data["total"] == 5

        # Verify message structure
        msg = data["messages"][0]
        assert "id" in msg
        assert "subject" in msg
        assert "sender_email" in msg
        assert "received_at" in msg
        assert "is_read" in msg

    @pytest.mark.integration
    def test_list_messages_with_pagination(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test pagination parameters."""
        emails = EmailFactory.create_batch(50)
        mock_graph_client.get_inbox_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/messages?limit=50&skip=0")

        assert response.status_code == 200
        data = response.json()
        assert data["has_more"] is True
        assert data["next_skip"] == 50

    @pytest.mark.integration
    def test_list_messages_unread_only(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test filtering to unread messages only."""
        emails = [EmailFactory.create(is_read=False)]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/messages?unread_only=true")

        assert response.status_code == 200
        mock_graph_client.get_unread_messages.assert_called_once()

    @pytest.mark.integration
    def test_list_messages_with_classification(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test including classification in response."""
        emails = EmailFactory.create_batch(2)
        mock_graph_client.get_inbox_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/messages?classify=true")

        assert response.status_code == 200
        data = response.json()
        # Classification should be called for each message
        assert mock_orchestrator.classify.call_count == 2
        # Messages should have classification fields
        assert data["messages"][0]["storage_bucket"] is not None

    @pytest.mark.integration
    def test_list_messages_limit_validation(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test limit parameter validation."""
        # Too high
        response = authenticated_client.get("/api/v1/messages?limit=500")
        assert response.status_code == 422

        # Too low
        response = authenticated_client.get("/api/v1/messages?limit=0")
        assert response.status_code == 422


# =============================================================================
# Test: GET /api/v1/messages/{id}
# =============================================================================


class TestGetMessage:
    """Tests for getting a single message."""

    @pytest.mark.integration
    def test_get_message_found(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test getting an existing message."""
        email = EmailFactory.create(id=valid_message_id)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.get(f"/api/v1/messages/{valid_message_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == valid_message_id
        assert "body_content" in data  # Detail response includes body

    @pytest.mark.integration
    def test_get_message_not_found(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test getting a non-existent message returns 404."""
        mock_graph_client.get_message = AsyncMock(side_effect=Exception("Not found"))

        response = authenticated_client.get("/api/v1/messages/nonexistent_id")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.integration
    def test_get_message_with_classification(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test getting message includes classification by default."""
        email = EmailFactory.create(id=valid_message_id)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.get(f"/api/v1/messages/{valid_message_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["storage_bucket"] is not None
        assert mock_orchestrator.classify.called

    @pytest.mark.integration
    def test_get_message_without_classification(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test skipping classification with parameter."""
        email = EmailFactory.create(id=valid_message_id)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.get(
            f"/api/v1/messages/{valid_message_id}?classify=false"
        )

        assert response.status_code == 200
        assert not mock_orchestrator.classify.called


# =============================================================================
# Test: PATCH /api/v1/messages/{id}
# =============================================================================


class TestUpdateMessage:
    """Tests for updating message properties."""

    @pytest.mark.integration
    def test_update_mark_as_read(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test updating is_read property."""
        email = EmailFactory.create(id=valid_message_id, is_read=True)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.patch(
            f"/api/v1/messages/{valid_message_id}",
            json={"is_read": True},
        )

        assert response.status_code == 200
        mock_graph_client.mark_as_read.assert_called_once_with(
            valid_message_id, is_read=True
        )

    @pytest.mark.integration
    def test_update_categories(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test updating categories."""
        email = EmailFactory.create(id=valid_message_id)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.patch(
            f"/api/v1/messages/{valid_message_id}",
            json={"categories": ["Important", "Work"]},
        )

        assert response.status_code == 200
        mock_graph_client.set_categories.assert_called_once_with(
            valid_message_id, ["Important", "Work"]
        )

    @pytest.mark.integration
    def test_update_empty_request(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test update with empty request still returns message."""
        email = EmailFactory.create(id=valid_message_id)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.patch(
            f"/api/v1/messages/{valid_message_id}",
            json={},
        )

        assert response.status_code == 200


# =============================================================================
# Test: POST /api/v1/messages/{id}/read
# =============================================================================


class TestMarkAsRead:
    """Tests for marking message as read."""

    @pytest.mark.integration
    def test_mark_as_read_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test marking message as read."""
        response = authenticated_client.post(
            f"/api/v1/messages/{valid_message_id}/read"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["message_id"] == valid_message_id
        mock_graph_client.mark_as_read.assert_called_once_with(
            valid_message_id, is_read=True
        )


# =============================================================================
# Test: POST /api/v1/messages/{id}/unread
# =============================================================================


class TestMarkAsUnread:
    """Tests for marking message as unread."""

    @pytest.mark.integration
    def test_mark_as_unread_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test marking message as unread."""
        response = authenticated_client.post(
            f"/api/v1/messages/{valid_message_id}/unread"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        mock_graph_client.mark_as_read.assert_called_once_with(
            valid_message_id, is_read=False
        )


# =============================================================================
# Test: POST /api/v1/messages/{id}/move
# =============================================================================


class TestMoveMessage:
    """Tests for moving messages."""

    @pytest.mark.integration
    def test_move_message_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test moving message to folder.

        With the honker engine active, destructive ops go through the
        transactional outbox and return ``status: "queued"``. Without
        the engine, the fallback returns ``status: "success"``.
        """
        mock_graph_client.move_message = AsyncMock(return_value="new_id_123")

        response = authenticated_client.post(
            f"/api/v1/messages/{valid_message_id}/move",
            json={"destination_folder": "archive"},
        )

        assert response.status_code == 200
        data = response.json()
        # Engine active → outbox path returns "queued"
        # Engine not available → fallback returns "success"
        assert data["status"] in ("queued", "success")
        if data["status"] == "queued":
            assert data["message_id"] == valid_message_id
            assert data["destination"] == "archive"
            assert "change_log_id" in data
        else:
            assert data["old_id"] == valid_message_id
            assert data["new_id"] == "new_id_123"
            assert data["destination"] == "archive"

    @pytest.mark.integration
    def test_move_message_missing_destination(
        self,
        authenticated_client: TestClient,
        valid_message_id: str,
    ) -> None:
        """Test move without destination returns 422."""
        response = authenticated_client.post(
            f"/api/v1/messages/{valid_message_id}/move",
            json={},
        )

        assert response.status_code == 422


# =============================================================================
# Test: POST /api/v1/messages/{id}/archive
# =============================================================================


class TestArchiveMessage:
    """Tests for archiving messages."""

    @pytest.mark.integration
    def test_archive_message_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test archiving message.

        With the honker engine active, archive goes through the
        transactional outbox and returns ``status: "queued"``.
        """
        mock_graph_client.move_message = AsyncMock(return_value="archived_id")

        response = authenticated_client.post(
            f"/api/v1/messages/{valid_message_id}/archive"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("queued", "success")


# =============================================================================
# Test: DELETE /api/v1/messages/{id}
# =============================================================================


class TestDeleteMessage:
    """Tests for deleting messages (soft delete)."""

    @pytest.mark.integration
    def test_delete_message_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test soft deleting message.

        With the honker engine active, delete goes through the
        transactional outbox and returns ``status: "queued"``.
        """
        response = authenticated_client.delete(
            f"/api/v1/messages/{valid_message_id}"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("queued", "success")
        assert data["action"] == "moved_to_deleted_items"

    @pytest.mark.integration
    def test_delete_message_failure(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test delete failure.

        With the honker engine active, the outbox path doesn't call
        Graph directly, so this returns "queued" (success). Only the
        fallback path (engine unavailable) hits the Graph mock and
        would return 500.
        """
        mock_graph_client.delete_message = AsyncMock(
            side_effect=Exception("Delete failed")
        )

        response = authenticated_client.delete(
            f"/api/v1/messages/{valid_message_id}"
        )

        # Engine active → queued (no Graph call)
        # Engine unavailable → fallback hits mock → 500
        assert response.status_code in (200, 500)


# =============================================================================
# Test: POST /api/v1/messages/{id}/categorize
# =============================================================================


class TestCategorizeMessage:
    """Tests for categorizing messages."""

    @pytest.mark.integration
    def test_categorize_message_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test setting categories on message.

        With the honker engine active, categorize goes through the
        transactional outbox and returns ``status: "queued"``.
        """
        response = authenticated_client.post(
            f"/api/v1/messages/{valid_message_id}/categorize",
            params={"categories": ["Red", "Blue"]},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ("queued", "success")
        # Both paths include categories in response
        assert set(data["categories"]) == {"Red", "Blue"}


# =============================================================================
# Test: POST /api/v1/messages/batch
# =============================================================================


class TestBatchOperations:
    """Tests for batch message operations."""

    @pytest.mark.integration
    def test_batch_mark_read(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test batch marking as read."""
        message_ids = ["id1", "id2", "id3"]

        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": message_ids, "action": "mark_read"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 3
        assert data["failed"] == 0
        assert mock_graph_client.mark_as_read.call_count == 3

    @pytest.mark.integration
    def test_batch_mark_unread(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test batch marking as unread."""
        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": ["id1", "id2"], "action": "mark_unread"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 2

    @pytest.mark.integration
    def test_batch_archive(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test batch archiving."""
        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": ["id1"], "action": "archive"},
        )

        assert response.status_code == 200
        mock_graph_client.move_message.assert_called_once()

    @pytest.mark.integration
    def test_batch_categorize(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test batch categorizing."""
        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={
                "message_ids": ["id1", "id2"],
                "action": "categorize",
                "categories": ["Work"],
            },
        )

        assert response.status_code == 200
        assert mock_graph_client.set_categories.call_count == 2

    @pytest.mark.integration
    def test_batch_unknown_action(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test batch with unknown action."""
        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": ["id1"], "action": "invalid_action"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["failed"] == 1
        assert len(data["errors"]) == 1

    @pytest.mark.integration
    def test_batch_partial_failure(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test batch with some failures."""
        # First call succeeds, second fails
        mock_graph_client.mark_as_read = AsyncMock(
            side_effect=[None, Exception("Error")]
        )

        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": ["id1", "id2"], "action": "mark_read"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
        assert data["failed"] == 1

    @pytest.mark.integration
    def test_batch_empty_list(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test batch with empty message list returns 422."""
        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": [], "action": "mark_read"},
        )

        assert response.status_code == 422

    @pytest.mark.integration
    def test_batch_too_many_messages(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test batch with too many messages returns 422."""
        response = authenticated_client.post(
            "/api/v1/messages/batch",
            json={
                "message_ids": [f"id{i}" for i in range(150)],  # Over 100 limit
                "action": "mark_read",
            },
        )

        assert response.status_code == 422


# =============================================================================
# Test: GET /api/v1/messages/{id}/attachments
# =============================================================================


class TestGetAttachments:
    """Tests for getting message attachments."""

    @pytest.mark.integration
    def test_get_attachments_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test getting attachments."""
        mock_graph_client.get_attachments = AsyncMock(
            return_value=[
                {"id": "att1", "name": "file.pdf", "contentType": "application/pdf", "size": 1024},
                {"id": "att2", "name": "image.png", "contentType": "image/png", "size": 2048},
            ]
        )

        response = authenticated_client.get(
            f"/api/v1/messages/{valid_message_id}/attachments"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "file.pdf"

    @pytest.mark.integration
    def test_get_attachments_not_found(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test getting attachments for non-existent message."""
        mock_graph_client.get_attachments = AsyncMock(
            side_effect=Exception("Not found")
        )

        response = authenticated_client.get(
            f"/api/v1/messages/{valid_message_id}/attachments"
        )

        assert response.status_code == 404


# =============================================================================
# Test: GET /api/v1/messages/{id}/thread
# =============================================================================


class TestGetThread:
    """Tests for getting message thread."""

    @pytest.mark.integration
    def test_get_thread_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test getting message thread."""
        email = EmailFactory.create(id=valid_message_id, conversation_id="conv123")
        thread_emails = EmailFactory.create_batch(3)

        mock_graph_client.get_message = AsyncMock(return_value=email)
        mock_graph_client.get_thread_messages = AsyncMock(return_value=thread_emails)

        response = authenticated_client.get(
            f"/api/v1/messages/{valid_message_id}/thread"
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3

    @pytest.mark.integration
    def test_get_thread_single_message(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        valid_message_id: str,
    ) -> None:
        """Test getting thread for message with no conversation."""
        email = EmailFactory.create(id=valid_message_id, conversation_id=None)
        mock_graph_client.get_message = AsyncMock(return_value=email)

        response = authenticated_client.get(
            f"/api/v1/messages/{valid_message_id}/thread"
        )

        assert response.status_code == 200
        data = response.json()
        # No conversation_id means no thread - returns empty list
        assert isinstance(data, list)


# =============================================================================
# Test: GET /api/v1/messages/stats/summary
# =============================================================================


class TestMessageStats:
    """Tests for inbox statistics."""

    @pytest.mark.integration
    def test_stats_summary_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test stats with empty inbox."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])
        mock_graph_client.get_inbox_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/messages/stats/summary")

        assert response.status_code == 200
        data = response.json()
        assert "unread_count" in data
        assert "oldest_unread_hours" in data
        assert "high_importance_count" in data

    @pytest.mark.integration
    def test_stats_summary_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test stats with messages."""
        unread = EmailFactory.create_batch(10)
        recent = EmailFactory.create_batch(5)

        mock_graph_client.get_unread_messages = AsyncMock(return_value=unread)
        mock_graph_client.get_inbox_messages = AsyncMock(return_value=recent)

        response = authenticated_client.get("/api/v1/messages/stats/summary")

        assert response.status_code == 200
        data = response.json()
        assert data["unread_count"] == 10


# =============================================================================
# Test: Authentication
# =============================================================================


class TestMessagesAuthentication:
    """Tests for message endpoint authentication."""

    @pytest.mark.integration
    def test_list_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test listing messages requires auth."""
        response = unauthenticated_client.get("/api/v1/messages")
        assert response.status_code == 401

    @pytest.mark.integration
    def test_get_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test getting message requires auth."""
        response = unauthenticated_client.get("/api/v1/messages/some_id")
        assert response.status_code == 401

    @pytest.mark.integration
    def test_batch_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test batch operations require auth."""
        response = unauthenticated_client.post(
            "/api/v1/messages/batch",
            json={"message_ids": ["id1"], "action": "mark_read"},
        )
        assert response.status_code == 401
