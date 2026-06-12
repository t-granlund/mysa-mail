"""Rule definition models for email classification.

This module defines the rule system used for custom email routing
and classification. Rules can match on domain, sender, subject,
and other email attributes.

Example:
    >>> from mysa_mail.models.rule import Rule, RuleCondition, RuleOperator
    >>> rule = Rule(
    ...     name="Route HTT Emails",
    ...     conditions=[
    ...         RuleCondition(
    ...             field="sender_domain",
    ...             operator=RuleOperator.EQUALS,
    ...             value="primary.example.com",
    ...         )
    ...     ],
    ...     target_bucket=StorageBucket.WORK_PRIMARY,
    ... )
"""

from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

from mysa_mail.models.bucket import ActionBucket, StorageBucket


class RuleOperator(StrEnum):
    """Operators for rule condition matching.

    Attributes:
        EQUALS: Exact string match (case-insensitive).
        NOT_EQUALS: Negated exact match.
        CONTAINS: Substring match.
        NOT_CONTAINS: Negated substring match.
        STARTS_WITH: String prefix match.
        ENDS_WITH: String suffix match.
        MATCHES_REGEX: Regular expression match.
        IN_LIST: Value is in provided list.
        NOT_IN_LIST: Value is not in provided list.
        GREATER_THAN: Numeric comparison.
        LESS_THAN: Numeric comparison.
        IS_EMPTY: Field is empty/null.
        IS_NOT_EMPTY: Field has a value.
    """

    EQUALS = auto()
    NOT_EQUALS = auto()
    CONTAINS = auto()
    NOT_CONTAINS = auto()
    STARTS_WITH = auto()
    ENDS_WITH = auto()
    MATCHES_REGEX = auto()
    IN_LIST = auto()
    NOT_IN_LIST = auto()
    GREATER_THAN = auto()
    LESS_THAN = auto()
    IS_EMPTY = auto()
    IS_NOT_EMPTY = auto()

    @property
    def display_symbol(self) -> str:
        """Get symbol representation for UI display.

        Returns:
            Symbol string for this operator.
        """
        symbols: dict[RuleOperator, str] = {
            RuleOperator.EQUALS: "=",
            RuleOperator.NOT_EQUALS: "≠",
            RuleOperator.CONTAINS: "∋",
            RuleOperator.NOT_CONTAINS: "∌",
            RuleOperator.STARTS_WITH: "^",
            RuleOperator.ENDS_WITH: "$",
            RuleOperator.MATCHES_REGEX: "~",
            RuleOperator.IN_LIST: "∈",
            RuleOperator.NOT_IN_LIST: "∉",
            RuleOperator.GREATER_THAN: ">",
            RuleOperator.LESS_THAN: "<",
            RuleOperator.IS_EMPTY: "∅",
            RuleOperator.IS_NOT_EMPTY: "≢∅",
        }
        return symbols.get(self, "?")

    @property
    def requires_value(self) -> bool:
        """Check if operator requires a comparison value.

        Returns:
            True if operator needs a value to compare against.
        """
        return self not in {RuleOperator.IS_EMPTY, RuleOperator.IS_NOT_EMPTY}


class RuleCondition(BaseModel):
    """Single condition in a rule.

    A condition matches a specific field against a value using an operator.
    Multiple conditions can be combined in a rule.

    Attributes:
        field: Email field to match against.
        operator: Comparison operator.
        value: Value to compare against (optional for some operators).
        case_sensitive: Whether comparison is case-sensitive.
    """

    model_config = ConfigDict(frozen=True)

    field: str = Field(
        ...,
        description="Email field to match",
        examples=["sender_domain", "subject", "from_address.email"],
    )
    operator: RuleOperator = Field(..., description="Comparison operator")
    value: str | list[str] | None = Field(
        default=None,
        description="Value to compare against",
    )
    case_sensitive: bool = Field(
        default=False,
        description="Case-sensitive comparison",
    )

    @field_validator("field")
    @classmethod
    def validate_field(cls, v: str) -> str:
        """Validate that field name is allowed."""
        allowed_fields = {
            "sender_domain",
            "subject",
            "from_address.email",
            "from_address.name",
            "body_preview",
            "importance",
            "has_attachments",
            "categories",
        }
        if v not in allowed_fields:
            msg = f"Unknown field '{v}'. Allowed: {allowed_fields}"
            raise ValueError(msg)
        return v

    def to_display(self) -> str:
        """Get human-readable condition string.

        Returns:
            Formatted condition for display.
        """
        if not self.operator.requires_value:
            return f"{self.field} {self.operator.display_symbol}"
        return f"{self.field} {self.operator.display_symbol} {self.value!r}"


class RuleAction(BaseModel):
    """Action to perform when a rule matches.

    Defines what should happen when a rule's conditions match an email.

    Attributes:
        set_storage_bucket: Storage bucket to assign.
        add_action_buckets: Action buckets to add.
        remove_action_buckets: Action buckets to remove.
        add_categories: Microsoft 365 categories to add.
        mark_as_read: Whether to mark as read.
        move_to_folder: Folder ID to move to.
    """

    model_config = ConfigDict(frozen=True)

    set_storage_bucket: StorageBucket | None = Field(
        default=None,
        description="Storage bucket to assign",
    )
    add_action_buckets: list[ActionBucket] = Field(
        default_factory=list,
        description="Action buckets to add",
    )
    remove_action_buckets: list[ActionBucket] = Field(
        default_factory=list,
        description="Action buckets to remove",
    )
    add_categories: list[str] = Field(
        default_factory=list,
        description="Categories to add",
    )
    mark_as_read: bool | None = Field(
        default=None,
        description="Mark as read (None = no change)",
    )
    move_to_folder: str | None = Field(
        default=None,
        description="Folder ID to move to",
    )


class Rule(BaseModel):
    """Email classification rule.

    A complete rule with conditions, actions, and metadata.
    Rules are evaluated in priority order.

    Attributes:
        id: Unique rule identifier.
        name: Human-readable rule name.
        description: Detailed rule description.
        conditions: List of conditions (AND logic).
        action: Action to perform on match.
        target_bucket: Shortcut for storage bucket action.
        priority: Rule evaluation priority (lower = first).
        enabled: Whether rule is active.
        stop_processing: Stop evaluating more rules on match.
        created_at: When rule was created.
        updated_at: When rule was last modified.
        match_count: Number of times rule has matched.
    """

    model_config = ConfigDict(frozen=True)

    # Identity
    id: UUID = Field(default_factory=uuid4, description="Rule ID")
    name: str = Field(..., description="Rule name", min_length=1, max_length=200)
    description: str = Field(default="", description="Rule description")

    # Matching
    conditions: list[RuleCondition] = Field(
        default_factory=list,
        description="Rule conditions (AND logic)",
        min_length=1,
    )

    # Actions
    action: RuleAction = Field(
        default_factory=RuleAction,
        description="Actions to perform",
    )
    target_bucket: StorageBucket | None = Field(
        default=None,
        description="Shortcut: target storage bucket",
    )

    # Evaluation
    priority: int = Field(
        default=100,
        description="Evaluation priority (lower first)",
        ge=0,
    )
    enabled: bool = Field(default=True, description="Rule is active")
    stop_processing: bool = Field(
        default=True,
        description="Stop on match",
    )

    # Metadata
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Creation timestamp",
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Last update timestamp",
    )
    match_count: int = Field(default=0, description="Match count")

    @property
    def effective_storage_bucket(self) -> StorageBucket | None:
        """Get effective storage bucket from action or shortcut.

        Returns:
            Storage bucket or None if not set.
        """
        return self.action.set_storage_bucket or self.target_bucket

    def to_display(self) -> str:
        """Get human-readable rule summary.

        Returns:
            Formatted rule summary.
        """
        conditions_str = " AND ".join(c.to_display() for c in self.conditions)
        target = self.effective_storage_bucket
        target_str = target.display_name if target else "(no action)"
        return f"{self.name}: IF {conditions_str} THEN {target_str}"


class RuleSet(BaseModel):
    """Collection of rules with evaluation logic.

    Manages a set of rules and provides methods for ordered evaluation.

    Attributes:
        rules: List of rules in the set.
        name: Name for this rule set.
        description: Rule set description.
    """

    rules: list[Rule] = Field(default_factory=list, description="Rules in set")
    name: str = Field(default="default", description="Rule set name")
    description: str = Field(default="", description="Rule set description")

    @property
    def enabled_rules(self) -> list[Rule]:
        """Get enabled rules sorted by priority.

        Returns:
            List of enabled rules in priority order.
        """
        return sorted(
            [r for r in self.rules if r.enabled],
            key=lambda r: r.priority,
        )

    @property
    def rule_count(self) -> int:
        """Get total number of rules.

        Returns:
            Count of all rules.
        """
        return len(self.rules)

    def get_rule_by_id(self, rule_id: UUID) -> Rule | None:
        """Find rule by ID.

        Args:
            rule_id: UUID of rule to find.

        Returns:
            Rule if found, None otherwise.
        """
        for rule in self.rules:
            if rule.id == rule_id:
                return rule
        return None

    def get_stats(self) -> dict[str, Any]:
        """Get rule set statistics.

        Returns:
            Dictionary of stats including counts and match totals.
        """
        return {
            "total_rules": self.rule_count,
            "enabled_rules": len(self.enabled_rules),
            "total_matches": sum(r.match_count for r in self.rules),
            "buckets_targeted": len(
                {r.effective_storage_bucket for r in self.rules if r.effective_storage_bucket}
            ),
        }
