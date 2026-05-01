"""Comprehensive integration tests for Daily Brief API endpoints.

🐕 Testing /api/v1/brief/* routes with MAXIMUM coverage!

Endpoints covered:
- GET /api/v1/brief - Legacy redirect to /today
- GET /api/v1/brief/today - Today's brief
- GET /api/v1/brief/buckets - All bucket summaries
- GET /api/v1/brief/buckets/{bucket} - Specific bucket summary
- GET /api/v1/brief/unread-counts - Unread counts by bucket
- GET /api/v1/brief/urgent - Urgent messages
- GET /api/v1/brief/action-required - Action required messages
- GET /api/v1/brief/waiting-on - Waiting on messages
- GET /api/v1/brief/insights - Email insights
- GET /api/v1/brief/weekly - Weekly summary
- GET /api/v1/brief/{date} - Brief for specific date
"""

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.conftest import (
    ClassificationFactory,
    EmailFactory,
)
from mysa_mail.models.bucket import ActionBucket, StorageBucket


# =============================================================================
# Test: GET /api/v1/brief (Legacy)
# =============================================================================


class TestBriefLegacyEndpoint:
    """Tests for legacy brief endpoint that redirects to /today."""

    @pytest.mark.integration
    def test_brief_legacy_returns_daily_brief(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test legacy endpoint returns daily brief structure."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief")

        assert response.status_code == 200
        data = response.json()
        assert "date" in data
        assert "urgent" in data
        assert "actionRequired" in data
        assert "waitingOn" in data
        assert "bucketSummary" in data
        assert "totalUnread" in data
        assert "totalProcessedToday" in data
        assert "insights" in data

    @pytest.mark.integration
    def test_brief_legacy_with_limit_param(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test legacy endpoint respects limit parameter."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief?limit=25")

        assert response.status_code == 200
        mock_graph_client.get_unread_messages.assert_called_once_with(limit=25)


# =============================================================================
# Test: GET /api/v1/brief/today
# =============================================================================


class TestBriefTodayEndpoint:
    """Tests for today's daily brief endpoint."""

    @pytest.mark.integration
    def test_today_brief_empty_inbox(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test today's brief with empty inbox."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/today")

        assert response.status_code == 200
        data = response.json()
        assert data["totalUnread"] == 0
        assert data["urgent"] == []
        assert data["actionRequired"] == []
        assert data["waitingOn"] == []

    @pytest.mark.integration
    def test_today_brief_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test today's brief with messages."""
        emails = EmailFactory.create_batch(5)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/brief/today")

        assert response.status_code == 200
        data = response.json()
        assert data["totalUnread"] == 5
        assert data["totalProcessedToday"] == 5
        assert isinstance(data["bucketSummary"], list)

    @pytest.mark.integration
    def test_today_brief_with_urgent_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test today's brief correctly identifies urgent messages."""
        emails = [EmailFactory.create_urgent()]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        # Mock classification as urgent
        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                message_id=emails[0].id,
                action_buckets=[ActionBucket.URGENT],
            )
        )

        response = authenticated_client.get("/api/v1/brief/today")

        assert response.status_code == 200
        data = response.json()
        assert len(data["urgent"]) == 1
        assert data["urgent"][0]["subject"] == emails[0].subject

    @pytest.mark.integration
    def test_today_brief_with_action_required(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test today's brief correctly identifies action required messages."""
        emails = [EmailFactory.create(subject="Review this document")]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                message_id=emails[0].id,
                action_buckets=[ActionBucket.ACTION_REQUIRED],
            )
        )

        response = authenticated_client.get("/api/v1/brief/today")

        assert response.status_code == 200
        data = response.json()
        assert len(data["actionRequired"]) == 1

    @pytest.mark.integration
    def test_today_brief_with_waiting_on(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test today's brief correctly identifies waiting-on messages."""
        emails = [EmailFactory.create(subject="Waiting for your response")]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                message_id=emails[0].id,
                action_buckets=[ActionBucket.WAITING_ON],
            )
        )

        response = authenticated_client.get("/api/v1/brief/today")

        assert response.status_code == 200
        data = response.json()
        assert len(data["waitingOn"]) == 1

    @pytest.mark.integration
    def test_today_brief_limit_validation_min(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test limit parameter minimum validation."""
        response = authenticated_client.get("/api/v1/brief/today?limit=0")

        assert response.status_code == 422  # Validation error

    @pytest.mark.integration
    def test_today_brief_limit_validation_max(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test limit parameter maximum validation."""
        response = authenticated_client.get("/api/v1/brief/today?limit=999")

        assert response.status_code == 422  # Validation error

    @pytest.mark.integration
    def test_today_brief_generates_insights(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test today's brief generates insights."""
        # Create 6+ action required emails to trigger insight
        emails = EmailFactory.create_batch(6)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                action_buckets=[ActionBucket.ACTION_REQUIRED],
            )
        )

        response = authenticated_client.get("/api/v1/brief/today")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data["insights"], list)


# =============================================================================
# Test: GET /api/v1/brief/buckets
# =============================================================================


class TestBucketSummariesEndpoint:
    """Tests for bucket summaries endpoint."""

    @pytest.mark.integration
    def test_buckets_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test bucket summaries with no messages."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/buckets")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    @pytest.mark.integration
    def test_buckets_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test bucket summaries with messages."""
        emails = EmailFactory.create_batch(3)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/brief/buckets")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should have at least one bucket with messages
        if data:
            assert "bucket" in data[0]
            assert "totalCount" in data[0]
            assert "unreadCount" in data[0]
            assert "topSenders" in data[0]


# =============================================================================
# Test: GET /api/v1/brief/buckets/{bucket}
# =============================================================================


class TestSpecificBucketSummary:
    """Tests for specific bucket summary endpoint."""

    @pytest.mark.integration
    def test_specific_bucket_valid(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test getting summary for a valid bucket."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/buckets/archive")

        assert response.status_code == 200
        data = response.json()
        assert data["bucket"] == "archive"
        assert "totalCount" in data
        assert "unreadCount" in data

    @pytest.mark.integration
    def test_specific_bucket_invalid(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test getting summary for invalid bucket returns 400."""
        response = authenticated_client.get("/api/v1/brief/buckets/not_a_bucket")

        assert response.status_code == 400
        assert "Invalid bucket" in response.json()["detail"]

    @pytest.mark.integration
    def test_specific_bucket_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test specific bucket counts messages correctly."""
        emails = EmailFactory.create_batch(3)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        # Mock all to go to archive
        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                storage_bucket=StorageBucket.ARCHIVE,
            )
        )

        response = authenticated_client.get("/api/v1/brief/buckets/archive")

        assert response.status_code == 200
        data = response.json()
        assert data["totalCount"] == 3


# =============================================================================
# Test: GET /api/v1/brief/unread-counts
# =============================================================================


class TestUnreadCountsEndpoint:
    """Tests for unread counts endpoint."""

    @pytest.mark.integration
    def test_unread_counts_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test unread counts with no messages."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/unread-counts")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        # Should have all bucket keys with 0 counts
        assert all(v == 0 for v in data.values())

    @pytest.mark.integration
    def test_unread_counts_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test unread counts with messages."""
        emails = [EmailFactory.create(is_read=False) for _ in range(5)]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/brief/unread-counts")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        # Should have some non-zero counts
        assert sum(data.values()) == 5


# =============================================================================
# Test: GET /api/v1/brief/urgent
# =============================================================================


class TestUrgentMessagesEndpoint:
    """Tests for urgent messages endpoint."""

    @pytest.mark.integration
    def test_urgent_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test urgent endpoint with no urgent messages."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/urgent")

        assert response.status_code == 200
        data = response.json()
        assert data == []

    @pytest.mark.integration
    def test_urgent_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test urgent endpoint returns urgent messages."""
        emails = [EmailFactory.create_urgent()]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                message_id=emails[0].id,
                action_buckets=[ActionBucket.URGENT],
            )
        )

        response = authenticated_client.get("/api/v1/brief/urgent")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert "id" in data[0]
        assert "classification" in data[0]

    @pytest.mark.integration
    def test_urgent_respects_limit(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test urgent endpoint respects limit parameter."""
        emails = EmailFactory.create_batch(20)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                action_buckets=[ActionBucket.URGENT],
            )
        )

        response = authenticated_client.get("/api/v1/brief/urgent?limit=5")

        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 5


# =============================================================================
# Test: GET /api/v1/brief/action-required
# =============================================================================


class TestActionRequiredEndpoint:
    """Tests for action required messages endpoint."""

    @pytest.mark.integration
    def test_action_required_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test action required endpoint with no messages."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/action-required")

        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.integration
    def test_action_required_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test action required endpoint returns correct messages."""
        emails = [EmailFactory.create(subject="Please review")]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                action_buckets=[ActionBucket.ACTION_REQUIRED],
            )
        )

        response = authenticated_client.get("/api/v1/brief/action-required")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1


# =============================================================================
# Test: GET /api/v1/brief/waiting-on
# =============================================================================


class TestWaitingOnEndpoint:
    """Tests for waiting-on messages endpoint."""

    @pytest.mark.integration
    def test_waiting_on_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test waiting-on endpoint with no messages."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/waiting-on")

        assert response.status_code == 200
        assert response.json() == []


# =============================================================================
# Test: GET /api/v1/brief/insights
# =============================================================================


class TestInsightsEndpoint:
    """Tests for insights endpoint."""

    @pytest.mark.integration
    def test_insights_empty_inbox(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test insights with empty inbox."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/insights")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should have at least one insight (like "inbox looking good")
        assert len(data) >= 1

    @pytest.mark.integration
    def test_insights_with_urgent(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test insights generates urgent warning."""
        emails = [EmailFactory.create_urgent()]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                action_buckets=[ActionBucket.URGENT],
            )
        )

        response = authenticated_client.get("/api/v1/brief/insights")

        assert response.status_code == 200
        data = response.json()
        # Should mention urgent emails
        assert any("urgent" in insight.lower() for insight in data)


# =============================================================================
# Test: GET /api/v1/brief/weekly
# =============================================================================


class TestWeeklySummaryEndpoint:
    """Tests for weekly summary endpoint."""

    @pytest.mark.integration
    def test_weekly_summary_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test weekly summary with no messages."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/weekly")

        assert response.status_code == 200
        data = response.json()
        assert "totalProcessed" in data
        assert "byBucket" in data
        assert "topSenders" in data
        assert "busiestDay" in data
        assert "averageDailyCount" in data

    @pytest.mark.integration
    def test_weekly_summary_with_messages(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test weekly summary with messages."""
        emails = EmailFactory.create_batch(10)
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/brief/weekly")

        assert response.status_code == 200
        data = response.json()
        assert data["totalProcessed"] == 10
        assert isinstance(data["byBucket"], dict)
        assert isinstance(data["topSenders"], list)


# =============================================================================
# Test: GET /api/v1/brief/{date}
# =============================================================================


class TestBriefByDateEndpoint:
    """Tests for date-specific brief endpoint."""

    @pytest.mark.integration
    def test_brief_for_date_valid(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test brief for valid date format."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/2024-01-15")

        assert response.status_code == 200
        data = response.json()
        assert data["date"] == "2024-01-15"

    @pytest.mark.integration
    def test_brief_for_date_returns_structure(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test brief for date returns full structure."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief/2024-06-01")

        assert response.status_code == 200
        data = response.json()
        # Should have all fields of DailyBriefResponse
        assert "urgent" in data
        assert "actionRequired" in data
        assert "waitingOn" in data
        assert "bucketSummary" in data
        assert "totalUnread" in data
        assert "insights" in data


# =============================================================================
# Test: Authentication & Error Handling
# =============================================================================


class TestBriefAuthentication:
    """Tests for brief endpoint authentication."""

    @pytest.mark.integration
    def test_brief_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test brief endpoints require authentication."""
        response = unauthenticated_client.get("/api/v1/brief")

        assert response.status_code == 401

    @pytest.mark.integration
    def test_brief_rejects_invalid_token(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test brief endpoints reject invalid tokens."""
        response = unauthenticated_client.get(
            "/api/v1/brief",
            headers={"Authorization": "Bearer"},  # Empty token
        )

        assert response.status_code == 401


class TestBriefResponseFormat:
    """Tests for brief response format."""

    @pytest.mark.api
    def test_response_content_type(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test response has correct content type."""
        mock_graph_client.get_unread_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/brief")

        assert response.headers["content-type"] == "application/json"

    @pytest.mark.api
    def test_classified_message_format(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test classified message response format."""
        emails = [EmailFactory.create_urgent()]
        mock_graph_client.get_unread_messages = AsyncMock(return_value=emails)

        mock_orchestrator.classify = AsyncMock(
            return_value=ClassificationFactory.create(
                message_id=emails[0].id,
                action_buckets=[ActionBucket.URGENT],
            )
        )

        response = authenticated_client.get("/api/v1/brief/urgent")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

        msg = data[0]
        # Verify ClassifiedMessageResponse structure
        assert "id" in msg
        assert "subject" in msg
        assert "from" in msg
        assert "receivedDateTime" in msg
        assert "classification" in msg

        # Verify nested classification structure
        classification = msg["classification"]
        assert "bucket" in classification
        assert "overlayTags" in classification
        assert "confidence" in classification
        assert "reasonCode" in classification
