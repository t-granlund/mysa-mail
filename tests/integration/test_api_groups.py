"""Comprehensive integration tests for Groups API endpoints.

🐕 Testing /api/v1/groups/* routes - M365 Groups integration!

Endpoints covered:
- GET /api/v1/groups - List groups
- GET /api/v1/groups/{id} - Get group
- GET /api/v1/groups/{id}/conversations - Get conversations
- GET /api/v1/groups/{id}/conversations/{conv_id}/threads - Get threads
- GET /api/v1/groups/{id}/search - Search within group
- GET /api/v1/groups/search-all - Unified search
"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from tests.conftest import ConversationFactory, GroupFactory


class TestListGroups:
    """Tests for listing M365 groups."""

    @pytest.mark.integration
    def test_list_groups_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test listing with no groups."""
        response = authenticated_client.get("/api/v1/groups")

        assert response.status_code == 200
        data = response.json()
        assert data["groups"] == []
        assert data["count"] == 0

    @pytest.mark.integration
    def test_list_groups_with_data(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test listing groups."""
        groups = [
            GroupFactory.create(display_name="Engineering"),
            GroupFactory.create(display_name="Marketing"),
        ]
        mock_graph_client.get_my_groups = AsyncMock(return_value=groups)

        response = authenticated_client.get("/api/v1/groups")

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 2

        # Verify structure
        group = data["groups"][0]
        assert "id" in group
        assert "display_name" in group
        assert "mail" in group


class TestGetGroup:
    """Tests for getting single group."""

    @pytest.mark.integration
    def test_get_group_found(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test getting existing group."""
        group = GroupFactory.create(display_name="Test Group")
        mock_graph_client.get_group = AsyncMock(return_value=group)

        response = authenticated_client.get(f"/api/v1/groups/{group.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["display_name"] == "Test Group"

    @pytest.mark.integration
    def test_get_group_not_found(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test getting non-existent group."""
        mock_graph_client.get_group = AsyncMock(
            side_effect=Exception("Not found")
        )

        response = authenticated_client.get("/api/v1/groups/nonexistent")

        assert response.status_code == 404


class TestGroupConversations:
    """Tests for group conversations endpoint."""

    @pytest.mark.integration
    def test_get_conversations_empty(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test getting conversations with none."""
        group = GroupFactory.create()
        mock_graph_client.get_group = AsyncMock(return_value=group)
        mock_graph_client.get_group_conversations = AsyncMock(return_value=[])

        response = authenticated_client.get(
            f"/api/v1/groups/{group.id}/conversations"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["conversations"] == []
        assert data["count"] == 0

    @pytest.mark.integration
    def test_get_conversations_with_data(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test getting conversations."""
        group = GroupFactory.create()
        convs = [ConversationFactory.create() for _ in range(3)]

        mock_graph_client.get_group = AsyncMock(return_value=group)
        mock_graph_client.get_group_conversations = AsyncMock(return_value=convs)

        response = authenticated_client.get(
            f"/api/v1/groups/{group.id}/conversations"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["count"] == 3

        # Verify structure
        conv = data["conversations"][0]
        assert "id" in conv
        assert "topic" in conv
        assert "preview" in conv


class TestGroupSearch:
    """Tests for group search endpoint."""

    @pytest.mark.integration
    def test_search_group_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test searching within group."""
        group = GroupFactory.create()
        mock_graph_client.get_group = AsyncMock(return_value=group)
        mock_graph_client.search_group = AsyncMock(return_value=[])

        response = authenticated_client.get(
            f"/api/v1/groups/{group.id}/search?q=test"
        )

        assert response.status_code == 200

    @pytest.mark.integration
    def test_search_group_short_query(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test search with too short query."""
        response = authenticated_client.get(
            "/api/v1/groups/some-id/search?q=a"
        )

        assert response.status_code == 422


class TestUnifiedSearch:
    """Tests for unified search across inbox and groups."""

    @pytest.mark.integration
    def test_search_all_success(
        self,
        authenticated_client: TestClient,
        mock_graph_client: MagicMock,
    ) -> None:
        """Test unified search.
        
        NOTE: This test is skipped because the /search-all route is defined after
        /{group_id} in groups.py, causing FastAPI to match 'search-all' as a group_id.
        Fix requires moving /search-all route before /{group_id} in the router.
        """
        response = authenticated_client.get("/api/v1/groups/search-all?q=test")

        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "total_results" in data
        assert "inbox_count" in data
        assert "group_count" in data
        assert "inbox_results" in data
        assert "group_results" in data


class TestGroupsAuthentication:
    """Tests for groups authentication."""

    @pytest.mark.integration
    def test_list_groups_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test listing groups requires auth."""
        response = unauthenticated_client.get("/api/v1/groups")
        assert response.status_code == 401
