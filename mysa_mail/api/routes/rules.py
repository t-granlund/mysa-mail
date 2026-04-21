"""Rule management API endpoints.

This module provides endpoints for creating, updating, and managing
email classification rules.
"""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from mysa_mail.api.deps import RuleEngineDep
from mysa_mail.models.bucket import StorageBucket
from mysa_mail.models.rule import Rule, RuleCondition, RuleOperator
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/rules")


class RuleCreateRequest(BaseModel):
    """Request to create a new rule."""

    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    conditions: list[dict[str, Any]]
    target_bucket: StorageBucket | None = None
    priority: int = 100
    enabled: bool = True
    stop_processing: bool = True


class RuleUpdateRequest(BaseModel):
    """Request to update a rule."""

    name: str | None = None
    description: str | None = None
    conditions: list[dict[str, Any]] | None = None
    target_bucket: StorageBucket | None = None
    priority: int | None = None
    enabled: bool | None = None
    stop_processing: bool | None = None


class RuleResponse(BaseModel):
    """Rule response model."""

    id: str
    name: str
    description: str
    conditions: list[dict[str, Any]]
    target_bucket: str | None
    priority: int
    enabled: bool
    stop_processing: bool
    match_count: int

    @classmethod
    def from_rule(cls, rule: Rule) -> "RuleResponse":
        """Create response from Rule model."""
        return cls(
            id=str(rule.id),
            name=rule.name,
            description=rule.description,
            conditions=[c.model_dump() for c in rule.conditions],
            target_bucket=rule.target_bucket.value if rule.target_bucket else None,
            priority=rule.priority,
            enabled=rule.enabled,
            stop_processing=rule.stop_processing,
            match_count=rule.match_count,
        )


class RuleListResponse(BaseModel):
    """List of rules response."""

    rules: list[RuleResponse]
    total: int
    enabled_count: int


@router.get("", response_model=RuleListResponse)
async def list_rules(
    rule_engine: RuleEngineDep,
) -> RuleListResponse:
    """List all classification rules.

    Args:
        rule_engine: Rule engine instance.

    Returns:
        RuleListResponse with all rules.
    """
    rules = rule_engine.rule_set.rules
    enabled = rule_engine.rule_set.enabled_rules

    return RuleListResponse(
        rules=[RuleResponse.from_rule(r) for r in rules],
        total=len(rules),
        enabled_count=len(enabled),
    )


@router.post("", response_model=RuleResponse, status_code=status.HTTP_201_CREATED)
async def create_rule(
    request: RuleCreateRequest,
    rule_engine: RuleEngineDep,
) -> RuleResponse:
    """Create a new classification rule.

    Args:
        request: Rule creation request.
        rule_engine: Rule engine instance.

    Returns:
        Created RuleResponse.
    """
    # Parse conditions
    conditions: list[RuleCondition] = []
    for cond_data in request.conditions:
        try:
            condition = RuleCondition(
                field=cond_data["field"],
                operator=RuleOperator(cond_data["operator"]),
                value=cond_data.get("value"),
                case_sensitive=cond_data.get("case_sensitive", False),
            )
            conditions.append(condition)
        except (KeyError, ValueError) as e:
            logger.warning("Invalid rule condition", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid rule condition. Please check your input.",
            ) from e

    rule = Rule(
        name=request.name,
        description=request.description,
        conditions=conditions,
        target_bucket=request.target_bucket,
        priority=request.priority,
        enabled=request.enabled,
        stop_processing=request.stop_processing,
    )

    rule_engine.add_rule(rule)
    logger.info("Created rule", rule_id=str(rule.id), name=rule.name)

    return RuleResponse.from_rule(rule)


@router.get("/{rule_id}", response_model=RuleResponse)
async def get_rule(
    rule_id: str,
    rule_engine: RuleEngineDep,
) -> RuleResponse:
    """Get a rule by ID.

    Args:
        rule_id: UUID of the rule.
        rule_engine: Rule engine instance.

    Returns:
        RuleResponse.

    Raises:
        HTTPException: If rule not found.
    """
    try:
        uuid = UUID(rule_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid rule ID format",
        ) from e

    rule = rule_engine.rule_set.get_rule_by_id(uuid)
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rule not found",
        )

    return RuleResponse.from_rule(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: str,
    rule_engine: RuleEngineDep,
) -> None:
    """Delete a rule.

    Args:
        rule_id: UUID of the rule to delete.
        rule_engine: Rule engine instance.

    Raises:
        HTTPException: If rule not found.
    """
    if not rule_engine.remove_rule(rule_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rule not found",
        )

    logger.info("Deleted rule", rule_id=rule_id)


@router.get("/stats/summary")
async def get_rule_stats(
    rule_engine: RuleEngineDep,
) -> dict[str, Any]:
    """Get rule statistics.

    Returns:
        Dictionary with rule statistics.
    """
    return rule_engine.rule_set.get_stats()
