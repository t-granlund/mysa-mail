"""Comprehensive integration tests for Triage API endpoints.

🐕 Testing /api/v1/triage/* routes - Email triage queue!

Endpoints covered:
- GET /api/v1/triage/queue - Get triage queue
- POST /api/v1/triage/process - Process triage decisions
- GET /api/v1/triage/stats - Get triage stats
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.conftest import ClassificationFactory, EmailFactory
from mysa_mail.models.bucket import ActionBucket, StorageBucket


class TestTriageQueue:
    """Tests for triage queue endpoint."""

    @pytest.mark.integration
    def test_queue_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test empty triage queue."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/triage/queue")

        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total_pending"] == 0
        assert data["requires_approval"] == 0

    @pytest.mark.integration
    def test_queue_with_items(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test queue with items needing review."""
        emails = EmailFactory.create_batch(3)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        # Low confidence = needs review
        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create_low_confidence()
        )

        response = authenticated_client.get("/api/v1/triage/queue")

        assert response.status_code == 200
        data = response.json()
        assert data["total_pending"] == 3

        # Verify item structure
        item = data["items"][0]
        assert "message_id" in item
        assert "subject" in item
        assert "sender" in item
        assert "preview" in item
        assert "classification" in item
        assert "suggested_action" in item

    @pytest.mark.integration
    def test_queue_filters_high_confidence(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test queue excludes high-confidence classifications."""
        emails = EmailFactory.create_batch(2)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        # High confidence = doesn't need review
        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(confidence=0.95)
        )

        response = authenticated_client.get("/api/v1/triage/queue")

        assert response.status_code == 200
        data = response.json()
        # High confidence items should be excluded
        assert data["total_pending"] == 0


class TestProcessTriage:
    """Tests for processing triage decisions."""

    @pytest.mark.integration
    def test_process_accept_decision(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_approval_workflow: MagicMock,
    ) -> None:
        """Test processing accept decision."""
        response = authenticated_client.post(
            "/api/v1/triage/process",
            json={
                "decisions": [
                    {
                        "message_id": "msg123",
                        "action": "accept",
                        "storage_bucket": "archive",
                        "action_buckets": ["fyi"],
                    }
                ]
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1
        assert data["failed"] == 0
        assert "change_set_id" in data

    @pytest.mark.integration
    def test_process_reject_decision(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_approval_workflow: MagicMock,
    ) -> None:
        """Test processing reject decision."""
        response = authenticated_client.post(
            "/api/v1/triage/process",
            json={
                "decisions": [
                    {"message_id": "msg456", "action": "reject"}
                ]
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1

    @pytest.mark.integration
    def test_process_defer_decision(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_approval_workflow: MagicMock,
    ) -> None:
        """Test processing defer decision."""
        response = authenticated_client.post(
            "/api/v1/triage/process",
            json={
                "decisions": [
                    {"message_id": "msg789", "action": "defer"}
                ]
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 1

    @pytest.mark.integration
    def test_process_unknown_action(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_approval_workflow: MagicMock,
    ) -> None:
        """Test processing unknown action."""
        response = authenticated_client.post(
            "/api/v1/triage/process",
            json={
                "decisions": [
                    {"message_id": "msg000", "action": "unknown_action"}
                ]
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["failed"] == 1
        assert len(data["errors"]) == 1

    @pytest.mark.integration
    def test_process_multiple_decisions(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_approval_workflow: MagicMock,
    ) -> None:
        """Test processing multiple decisions."""
        response = authenticated_client.post(
            "/api/v1/triage/process",
            json={
                "decisions": [
                    {"message_id": "msg1", "action": "accept", "storage_bucket": "archive"},
                    {"message_id": "msg2", "action": "reject"},
                    {"message_id": "msg3", "action": "defer"},
                ]
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["processed"] == 3
        assert data["failed"] == 0


class TestTriageStats:
    """Tests for triage statistics endpoint."""

    @pytest.mark.integration
    def test_stats_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test stats with empty inbox."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/triage/stats")

        assert response.status_code == 200
        data = response.json()
        assert "total_unread" in data
        assert "oldest_unread_hours" in data
        assert "high_importance" in data
        assert data["total_unread"] == 0

    @pytest.mark.integration
    def test_stats_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test stats with messages."""
        emails = EmailFactory.create_batch(10)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/triage/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["total_unread"] == 10


class TestTriageAuthentication:
    """Tests for triage authentication."""

    @pytest.mark.integration
    def test_queue_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test queue requires authentication."""
        response = unauthenticated_client.get("/api/v1/triage/queue")
        assert response.status_code == 401

    @pytest.mark.integration
    def test_process_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test processing requires authentication."""
        response = unauthenticated_client.post(
            "/api/v1/triage/process",
            json={"decisions": []},
        )
        assert response.status_code == 401
