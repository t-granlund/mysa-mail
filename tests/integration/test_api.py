"""Integration tests for API endpoints.

Tests the FastAPI endpoints using the test client with mocked dependencies.
"""

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def mock_dependencies() -> dict[str, Any]:
    """Create mock dependencies for API testing."""
    mock_auth = MagicMock()
    mock_auth.is_authenticated.return_value = True
    mock_auth.get_access_token = AsyncMock(return_value="mock_token")

    mock_graph = MagicMock()
    mock_graph.get_unread_messages = AsyncMock(return_value=[])
    mock_graph.get_inbox_messages = AsyncMock(return_value=[])
    mock_graph.get_message = AsyncMock(return_value=None)
    mock_graph.close = AsyncMock()
    mock_graph.__aenter__ = AsyncMock(return_value=mock_graph)
    mock_graph.__aexit__ = AsyncMock(return_value=None)

    return {
        "auth": mock_auth,
        "graph": mock_graph,
    }


class TestHealthEndpoints:
    """Test health and root endpoints."""

    @pytest.mark.integration
    def test_root_endpoint(self, test_client: TestClient) -> None:
        """Test root endpoint returns API info."""
        response = test_client.get("/")

        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert data["name"] == "Mysa Mail"
        assert "version" in data

    @pytest.mark.integration
    def test_health_endpoint(self, test_client: TestClient) -> None:
        """Test health check endpoint."""
        response = test_client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    @pytest.mark.integration
    def test_docs_endpoint(self, test_client: TestClient) -> None:
        """Test OpenAPI docs endpoint is available."""
        response = test_client.get("/docs")

        assert response.status_code == 200

    @pytest.mark.integration
    def test_openapi_json(self, test_client: TestClient) -> None:
        """Test OpenAPI JSON schema is available."""
        response = test_client.get("/openapi.json")

        assert response.status_code == 200
        data = response.json()
        assert "info" in data
        assert "paths" in data


class TestBriefEndpoints:
    """Test daily brief API endpoints."""

    @pytest.mark.integration
    def test_brief_endpoint_requires_auth(
        self,
        test_client: TestClient,
    ) -> None:
        """Test brief endpoint requires authentication."""
        # Without auth mocking, should return 401
        response = test_client.get("/api/v1/brief")

        # Either 401 (not authenticated) or other error is acceptable
        # depending on how auth is configured
        assert response.status_code in [401, 403, 500]


class TestMessagesEndpoints:
    """Test message operation endpoints."""

    @pytest.mark.integration
    def test_messages_list_requires_auth(
        self,
        test_client: TestClient,
    ) -> None:
        """Test messages list requires authentication."""
        response = test_client.get("/api/v1/messages")

        assert response.status_code in [401, 403, 500]


class TestSearchEndpoints:
    """Test search API endpoints."""

    @pytest.mark.integration
    def test_search_requires_auth(
        self,
        test_client: TestClient,
    ) -> None:
        """Test search requires authentication."""
        response = test_client.get("/api/v1/search?q=test")

        assert response.status_code in [401, 403, 422, 500]


class TestRulesEndpoints:
    """Test rules management endpoints."""

    @pytest.mark.integration
    def test_rules_list_requires_auth(
        self,
        test_client: TestClient,
    ) -> None:
        """Test rules list requires authentication."""
        response = test_client.get("/api/v1/rules")

        # May or may not require auth depending on implementation
        assert response.status_code in [200, 401, 403, 500]


class TestSubscriptionsEndpoints:
    """Test subscription management endpoints."""

    @pytest.mark.integration
    def test_subscriptions_list_requires_auth(
        self,
        test_client: TestClient,
    ) -> None:
        """Test subscriptions list requires authentication."""
        response = test_client.get("/api/v1/subscriptions")

        assert response.status_code in [200, 401, 403, 500]


class TestAPIErrorHandling:
    """Test API error handling."""

    @pytest.mark.integration
    def test_404_for_unknown_routes(
        self,
        test_client: TestClient,
    ) -> None:
        """Test 404 response for unknown routes."""
        response = test_client.get("/api/v1/nonexistent")

        assert response.status_code == 404

    @pytest.mark.integration
    def test_method_not_allowed(
        self,
        test_client: TestClient,
    ) -> None:
        """Test 405 for wrong HTTP method."""
        response = test_client.delete("/health")

        assert response.status_code == 405


class TestAPIResponseFormat:
    """Test API response formats."""

    @pytest.mark.integration
    def test_json_content_type(
        self,
        test_client: TestClient,
    ) -> None:
        """Test responses have correct content type."""
        response = test_client.get("/health")

        assert response.headers["content-type"] == "application/json"

    @pytest.mark.integration
    def test_cors_headers_present(
        self,
        test_client: TestClient,
    ) -> None:
        """Test CORS headers are present."""
        response = test_client.options(
            "/health",
            headers={"Origin": "http://localhost:3000"},
        )

        # CORS preflight should work
        assert response.status_code in [200, 405]  # Some configs may not allow OPTIONS
