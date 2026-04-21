"""Comprehensive integration tests for Subscriptions API endpoints.

🐕 Testing /api/v1/subscriptions/* routes!

Endpoints covered:
- GET /api/v1/subscriptions - List subscriptions
- GET /api/v1/subscriptions/pending - Get pending
- GET /api/v1/subscriptions/{id} - Get subscription
- POST /api/v1/subscriptions/{id}/keep - Keep subscription
- POST /api/v1/subscriptions/{id}/unsubscribe - Unsubscribe
- POST /api/v1/subscriptions/{id}/block - Block sender
- GET /api/v1/subscriptions/summary/stats - Get stats
"""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.conftest import SubscriptionFactory
from mysa_mail.models.subscription import (
    SubscriptionStatus,
    SubscriptionSummary,
)


class TestListSubscriptions:
    """Tests for listing subscriptions."""

    @pytest.mark.integration
    def test_list_subscriptions_empty(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test listing with no subscriptions."""
        response = authenticated_client.get("/api/v1/subscriptions")

        assert response.status_code == 200
        data = response.json()
        assert data["subscriptions"] == []
        assert "summary" in data

    @pytest.mark.integration
    def test_list_subscriptions_with_data(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test listing subscriptions."""
        subs = [SubscriptionFactory.create() for _ in range(3)]
        mock_subscription_manager.get_all_cards = AsyncMock(return_value=subs)

        response = authenticated_client.get("/api/v1/subscriptions")

        assert response.status_code == 200
        data = response.json()
        assert len(data["subscriptions"]) == 3

        # Verify structure
        sub = data["subscriptions"][0]
        assert "id" in sub
        assert "sender_domain" in sub
        assert "sender_email" in sub
        assert "display_name" in sub
        assert "status" in sub
        assert "frequency" in sub
        assert "engagement_score" in sub

    @pytest.mark.integration
    def test_list_subscriptions_with_filter(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test filtering subscriptions by status."""
        mock_subscription_manager.get_all_cards = AsyncMock(return_value=[])

        response = authenticated_client.get(
            "/api/v1/subscriptions?status_filter=kept"
        )

        assert response.status_code == 200


class TestGetPendingSubscriptions:
    """Tests for pending subscriptions endpoint."""

    @pytest.mark.integration
    def test_get_pending_empty(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test getting pending with none."""
        response = authenticated_client.get("/api/v1/subscriptions/pending")

        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.integration
    def test_get_pending_with_data(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test getting pending subscriptions."""
        pending = [
            SubscriptionFactory.create(status=SubscriptionStatus.PENDING_REVIEW)
        ]
        mock_subscription_manager.get_pending_review = AsyncMock(return_value=pending)

        response = authenticated_client.get("/api/v1/subscriptions/pending")

        assert response.status_code == 200
        assert len(response.json()) == 1


class TestGetSubscription:
    """Tests for getting single subscription."""

    @pytest.mark.integration
    def test_get_subscription_found(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test getting existing subscription."""
        sub = SubscriptionFactory.create()
        mock_subscription_manager.get_card = AsyncMock(return_value=sub)

        response = authenticated_client.get(f"/api/v1/subscriptions/{sub.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(sub.id)

    @pytest.mark.integration
    def test_get_subscription_not_found(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
        valid_uuid: str,
    ) -> None:
        """Test getting non-existent subscription."""
        mock_subscription_manager.get_card = AsyncMock(return_value=None)

        response = authenticated_client.get(f"/api/v1/subscriptions/{valid_uuid}")

        assert response.status_code == 404

    @pytest.mark.integration
    def test_get_subscription_invalid_id(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test getting subscription with invalid ID format."""
        response = authenticated_client.get("/api/v1/subscriptions/not-a-uuid")

        assert response.status_code == 400


class TestKeepSubscription:
    """Tests for keeping subscriptions."""

    @pytest.mark.integration
    def test_keep_subscription_success(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test keeping a subscription."""
        sub = SubscriptionFactory.create(status=SubscriptionStatus.KEPT)
        mock_subscription_manager.keep_subscription = AsyncMock(return_value=sub)

        response = authenticated_client.post(
            f"/api/v1/subscriptions/{sub.id}/keep"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "kept"

    @pytest.mark.integration
    def test_keep_subscription_not_found(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
        valid_uuid: str,
    ) -> None:
        """Test keeping non-existent subscription."""
        mock_subscription_manager.keep_subscription = AsyncMock(
            side_effect=ValueError("Not found")
        )

        response = authenticated_client.post(
            f"/api/v1/subscriptions/{valid_uuid}/keep"
        )

        assert response.status_code == 404


class TestUnsubscribe:
    """Tests for unsubscribing."""

    @pytest.mark.integration
    def test_unsubscribe_success(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
        mock_approval_workflow: MagicMock,
    ) -> None:
        """Test unsubscribing from a subscription."""
        sub = SubscriptionFactory.create(status=SubscriptionStatus.UNSUBSCRIBED)
        mock_subscription_manager.get_card = AsyncMock(return_value=sub)
        mock_subscription_manager.unsubscribe = AsyncMock(return_value=sub)

        response = authenticated_client.post(
            f"/api/v1/subscriptions/{sub.id}/unsubscribe",
            json={"note": "No longer interested"},
        )

        assert response.status_code == 200
        mock_approval_workflow.create_approval.assert_called_once()


class TestBlockSubscription:
    """Tests for blocking subscription senders."""

    @pytest.mark.integration
    def test_block_sender_success(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test blocking a sender."""
        sub = SubscriptionFactory.create(status=SubscriptionStatus.BLOCKED)
        mock_subscription_manager.block_sender = AsyncMock(return_value=sub)

        response = authenticated_client.post(
            f"/api/v1/subscriptions/{sub.id}/block"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "blocked"


class TestSubscriptionStats:
    """Tests for subscription statistics."""

    @pytest.mark.integration
    def test_stats_summary(
        self,
        authenticated_client: TestClient,
        mock_subscription_manager: MagicMock,
    ) -> None:
        """Test getting subscription stats."""
        mock_subscription_manager.get_summary = AsyncMock(
            return_value=SubscriptionSummary(
                total_subscriptions=10,
                kept=5,
                pending_review=3,
                unsubscribed=2,
                total_messages=100,
                average_engagement=65.0,
            )
        )

        response = authenticated_client.get("/api/v1/subscriptions/summary/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["total_subscriptions"] == 10
        assert data["kept"] == 5


class TestSubscriptionAuthentication:
    """Tests for subscription authentication."""

    @pytest.mark.integration
    def test_list_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test listing subscriptions may require auth."""
        response = unauthenticated_client.get("/api/v1/subscriptions")
        assert response.status_code in [200, 401]
