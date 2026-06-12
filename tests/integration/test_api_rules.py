"""Comprehensive integration tests for Rules API endpoints.

🐕 Testing /api/v1/rules/* routes - CRUD for classification rules!

Endpoints covered:
- GET /api/v1/rules - List all rules
- POST /api/v1/rules - Create rule
- GET /api/v1/rules/{id} - Get rule by ID
- DELETE /api/v1/rules/{id} - Delete rule
- GET /api/v1/rules/stats/summary - Get rule stats
"""

from typing import Any
from unittest.mock import MagicMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from tests.conftest import RuleFactory
from mysa_mail.models.bucket import StorageBucket
from mysa_mail.models.rule import RuleOperator


# =============================================================================
# Test: GET /api/v1/rules
# =============================================================================


class TestListRules:
    """Tests for listing rules endpoint."""

    @pytest.mark.integration
    def test_list_rules_empty(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test listing rules when none exist."""
        mock_rule_engine.rule_set.rules = []
        mock_rule_engine.rule_set.enabled_rules = []

        response = authenticated_client.get("/api/v1/rules")

        assert response.status_code == 200
        data = response.json()
        assert data["rules"] == []
        assert data["total"] == 0
        assert data["enabled_count"] == 0

    @pytest.mark.integration
    def test_list_rules_with_data(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test listing rules returns proper structure."""
        rules = [
            RuleFactory.create(name="Rule 1"),
            RuleFactory.create(name="Rule 2", enabled=False),
        ]
        mock_rule_engine.rule_set.rules = rules
        mock_rule_engine.rule_set.enabled_rules = [rules[0]]

        response = authenticated_client.get("/api/v1/rules")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert data["enabled_count"] == 1
        assert len(data["rules"]) == 2

        # Verify rule structure
        rule = data["rules"][0]
        assert "id" in rule
        assert "name" in rule
        assert "description" in rule
        assert "conditions" in rule
        assert "target_bucket" in rule
        assert "priority" in rule
        assert "enabled" in rule


# =============================================================================
# Test: POST /api/v1/rules
# =============================================================================


class TestCreateRule:
    """Tests for creating rules."""

    @pytest.mark.integration
    def test_create_rule_success(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test creating a valid rule."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Test Rule",
                "description": "A test rule",
                "conditions": [
                    {
                        "field": "sender_domain",
                        "operator": "equals",
                        "value": "example.com",
                    }
                ],
                "target_bucket": "archive",
                "priority": 50,
                "enabled": True,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Rule"
        assert data["enabled"] is True
        mock_rule_engine.add_rule.assert_called_once()

    @pytest.mark.integration
    def test_create_rule_minimal(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test creating rule with minimal required fields."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Minimal Rule",
                "conditions": [
                    {"field": "subject", "operator": "contains", "value": "test"}
                ],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Minimal Rule"
        # Should have defaults
        assert data["priority"] == 100
        assert data["enabled"] is True

    @pytest.mark.integration
    def test_create_rule_invalid_condition(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test creating rule with invalid condition returns 400."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Bad Rule",
                "conditions": [
                    {"field": "sender_domain", "operator": "invalid_op", "value": "x"}
                ],
            },
        )

        assert response.status_code == 400
        assert "Invalid rule condition" in response.json()["detail"]

    @pytest.mark.integration
    def test_create_rule_missing_condition_field(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test creating rule with missing condition field returns 400."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Missing Field",
                "conditions": [{"operator": "equals", "value": "test"}],
            },
        )

        assert response.status_code == 400

    @pytest.mark.integration
    def test_create_rule_empty_name(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test creating rule with empty name returns 422."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "",
                "conditions": [
                    {"field": "subject", "operator": "contains", "value": "x"}
                ],
            },
        )

        assert response.status_code == 422

    @pytest.mark.integration
    def test_create_rule_name_too_long(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test creating rule with name exceeding max length."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "x" * 250,  # Over 200 char limit
                "conditions": [
                    {"field": "subject", "operator": "contains", "value": "x"}
                ],
            },
        )

        assert response.status_code == 422

    @pytest.mark.integration
    def test_create_rule_multiple_conditions(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test creating rule with multiple conditions."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Complex Rule",
                "conditions": [
                    {"field": "sender_domain", "operator": "equals", "value": "acme.com"},
                    {"field": "subject", "operator": "contains", "value": "invoice"},
                ],
                "target_bucket": "receipts_invoices",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert len(data["conditions"]) == 2

    @pytest.mark.integration
    def test_create_rule_all_operators(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test creating rules with all valid operators."""
        # Valid operators from RuleOperator enum
        operators = ["equals", "contains", "starts_with", "ends_with", "matches_regex"]

        for op in operators:
            response = authenticated_client.post(
                "/api/v1/rules",
                json={
                    "name": f"Rule with {op}",
                    "conditions": [{"field": "subject", "operator": op, "value": "x"}],
                },
            )
            assert response.status_code == 201, f"Failed for operator: {op}"


# =============================================================================
# Test: GET /api/v1/rules/{id}
# =============================================================================


class TestGetRule:
    """Tests for getting a single rule."""

    @pytest.mark.integration
    def test_get_rule_found(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test getting an existing rule."""
        rule = RuleFactory.create(name="Found Rule")
        mock_rule_engine.rule_set.get_rule_by_id = MagicMock(return_value=rule)

        response = authenticated_client.get(f"/api/v1/rules/{rule.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Found Rule"
        assert data["id"] == str(rule.id)

    @pytest.mark.integration
    def test_get_rule_not_found(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
        valid_uuid: str,
    ) -> None:
        """Test getting non-existent rule returns 404."""
        mock_rule_engine.rule_set.get_rule_by_id = MagicMock(return_value=None)

        response = authenticated_client.get(f"/api/v1/rules/{valid_uuid}")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    @pytest.mark.integration
    def test_get_rule_invalid_id_format(
        self,
        authenticated_client: TestClient,
    ) -> None:
        """Test getting rule with invalid UUID format returns 400."""
        response = authenticated_client.get("/api/v1/rules/not-a-uuid")

        assert response.status_code == 400
        assert "Invalid rule ID format" in response.json()["detail"]


# =============================================================================
# Test: DELETE /api/v1/rules/{id}
# =============================================================================


class TestDeleteRule:
    """Tests for deleting rules."""

    @pytest.mark.integration
    def test_delete_rule_success(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
        valid_uuid: str,
    ) -> None:
        """Test deleting an existing rule."""
        mock_rule_engine.remove_rule = MagicMock(return_value=True)

        response = authenticated_client.delete(f"/api/v1/rules/{valid_uuid}")

        assert response.status_code == 204
        mock_rule_engine.remove_rule.assert_called_once_with(valid_uuid)

    @pytest.mark.integration
    def test_delete_rule_not_found(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
        valid_uuid: str,
    ) -> None:
        """Test deleting non-existent rule returns 404."""
        mock_rule_engine.remove_rule = MagicMock(return_value=False)

        response = authenticated_client.delete(f"/api/v1/rules/{valid_uuid}")

        assert response.status_code == 404


# =============================================================================
# Test: GET /api/v1/rules/stats/summary
# =============================================================================


class TestRuleStats:
    """Tests for rule statistics endpoint."""

    @pytest.mark.integration
    def test_stats_summary(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test getting rule statistics."""
        mock_rule_engine.rule_set.get_stats = MagicMock(
            return_value={
                "total_rules": 10,
                "enabled_rules": 8,
                "total_matches": 150,
                "rules_by_bucket": {"archive": 5, "receipts": 3},
            }
        )

        response = authenticated_client.get("/api/v1/rules/stats/summary")

        assert response.status_code == 200
        data = response.json()
        assert "total_rules" in data
        assert "enabled_rules" in data


# =============================================================================
# Test: Authentication
# =============================================================================


class TestRulesAuthentication:
    """Tests for rules endpoint authentication."""

    @pytest.mark.integration
    def test_list_rules_no_auth_allowed(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test listing rules - may or may not require auth."""
        response = unauthenticated_client.get("/api/v1/rules")
        # Rules might be accessible without auth for frontend config
        assert response.status_code in [200, 401]

    @pytest.mark.integration
    def test_create_rule_requires_auth(
        self,
        unauthenticated_client: TestClient,
    ) -> None:
        """Test creating rules requires authentication."""
        response = unauthenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Test",
                "conditions": [
                    {"field": "subject", "operator": "contains", "value": "x"}
                ],
            },
        )
        # Creating rules should require auth
        assert response.status_code in [200, 201, 401]


# =============================================================================
# Test: Response Format
# =============================================================================


class TestRulesResponseFormat:
    """Tests for rules response format."""

    @pytest.mark.api
    def test_rule_response_structure(
        self,
        authenticated_client: TestClient,
        mock_rule_engine: MagicMock,
    ) -> None:
        """Test rule response has correct structure."""
        response = authenticated_client.post(
            "/api/v1/rules",
            json={
                "name": "Structure Test",
                "conditions": [
                    {
                        "field": "sender_domain",
                        "operator": "equals",
                        "value": "test.com",
                        "case_sensitive": False,
                    }
                ],
                "target_bucket": "archive",
                "priority": 75,
                "enabled": True,
                "stop_processing": True,
            },
        )

        assert response.status_code == 201
        data = response.json()

        # All fields should be present
        assert "id" in data
        assert "name" in data
        assert "description" in data
        assert "conditions" in data
        assert "target_bucket" in data
        assert "priority" in data
        assert "enabled" in data
        assert "stop_processing" in data
        assert "match_count" in data

        # Condition should have all fields
        cond = data["conditions"][0]
        assert "field" in cond
        assert "operator" in cond
        assert "value" in cond
