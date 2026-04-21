"""Comprehensive integration tests for Search API endpoints.

🐕 Testing /api/v1/search/* routes!

Endpoints covered:
- GET /api/v1/search - General search
- GET /api/v1/search/by-sender - Search by sender
- GET /api/v1/search/by-subject - Search by subject
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.conftest import EmailFactory


class TestSearchEndpoint:
    """Tests for main search endpoint."""

    @pytest.mark.integration
    def test_search_empty_results(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test search with no results."""
        mock_graph_client.search_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/search?q=nonexistent")

        assert response.status_code == 200
        data = response.json()
        assert data["query"] == "nonexistent"
        assert data["results"] == []
        assert data["total"] == 0
        assert data["has_more"] is False

    @pytest.mark.integration
    def test_search_with_results(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test search returning results."""
        emails = EmailFactory.create_batch(5)
        mock_graph_client.search_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/search?q=test")

        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) == 5
        assert data["total"] == 5

        # Verify result structure
        result = data["results"][0]
        assert "message_id" in result
        assert "subject" in result
        assert "sender" in result
        assert "received_at" in result
        assert "preview" in result
        assert "is_read" in result

    @pytest.mark.integration
    def test_search_with_classification(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
        mock_orchestrator: MagicMock,
    ) -> None:
        """Test search with classification enabled."""
        emails = [EmailFactory.create()]
        mock_graph_client.search_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get("/api/v1/search?q=test&classify=true")

        assert response.status_code == 200
        data = response.json()
        assert data["results"][0]["storage_bucket"] is not None
        mock_orchestrator.classify.assert_called_once()

    @pytest.mark.integration
    def test_search_respects_limit(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test search respects limit parameter."""
        mock_graph_client.search_messages = AsyncMock(return_value=[])

        response = authenticated_client.get("/api/v1/search?q=test&limit=10")

        assert response.status_code == 200
        mock_graph_client.search_messages.assert_called_with("test", limit=10)

    @pytest.mark.integration
    def test_search_missing_query(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test search without query returns 422."""
        response = authenticated_client.get("/api/v1/search")
        assert response.status_code == 422

    @pytest.mark.integration
    def test_search_empty_query(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test search with empty query returns 422."""
        response = authenticated_client.get("/api/v1/search?q=")
        assert response.status_code == 422


class TestSearchBySender:
    """Tests for search by sender endpoint."""

    @pytest.mark.integration
    def test_search_by_sender_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test searching by sender email."""
        emails = EmailFactory.create_batch(3, sender_email="john@example.com")
        mock_graph_client.search_messages = AsyncMock(return_value=emails)

        response = authenticated_client.get(
            "/api/v1/search/by-sender?sender=john@example.com"
        )

        assert response.status_code == 200
        data = response.json()
        # API may wrap email in quotes
        assert "john@example.com" in data["query"]
        assert "from:" in data["query"]

    @pytest.mark.integration
    def test_search_by_sender_domain(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test searching by sender domain."""
        mock_graph_client.search_messages = AsyncMock(return_value=[])

        response = authenticated_client.get(
            "/api/v1/search/by-sender?sender=example.com"
        )

        assert response.status_code == 200
        data = response.json()
        # API may wrap domain in quotes
        assert "example.com" in data["query"]
        assert "from:" in data["query"]


class TestSearchBySubject:
    """Tests for search by subject endpoint."""

    @pytest.mark.integration
    def test_search_by_subject_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test searching by subject."""
        mock_graph_client.search_messages = AsyncMock(return_value=[])

        response = authenticated_client.get(
            "/api/v1/search/by-subject?subject=invoice"
        )

        assert response.status_code == 200
        data = response.json()
        assert "subject:invoice" in data["query"]


class TestSearchAuthentication:
    """Tests for search authentication."""

    @pytest.mark.integration
    def test_search_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test search requires authentication."""
        response = unauthenticated_client.get("/api/v1/search?q=test")
        assert response.status_code == 401
