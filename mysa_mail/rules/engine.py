"""Rule matching engine for email classification.

This module provides the rule evaluation engine that matches emails
against configured rules to determine classification actions.

Example:
    >>> engine = RuleEngine()
    >>> engine.add_rule(rule)
    >>> result = await engine.evaluate(message)
    >>> if result.matched:
    ...     print(f"Matched rule: {result.rule.name}")
"""

import re
from dataclasses import dataclass

from mysa_mail.models.email import EmailMessage
from mysa_mail.models.rule import Rule, RuleAction, RuleCondition, RuleOperator, RuleSet
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class RuleMatch:
    """Result of rule evaluation.

    Attributes:
        matched: Whether the rule matched.
        rule: The rule that matched (if any).
        action: Action to perform.
        conditions_matched: Which conditions matched.
    """

    matched: bool
    rule: Rule | None = None
    action: RuleAction | None = None
    conditions_matched: list[RuleCondition] | None = None


class RuleEngine:
    """Engine for evaluating rules against emails.

    Provides rule matching with support for multiple operators,
    condition combinations, and priority-based evaluation.

    Attributes:
        rule_set: The set of rules to evaluate.
        _compiled_patterns: Cached compiled regex patterns.
    """

    def __init__(self, rule_set: RuleSet | None = None) -> None:
        """Initialize rule engine.

        Args:
            rule_set: Initial rule set. Creates empty set if not provided.
        """
        self.rule_set = rule_set or RuleSet()
        self._compiled_patterns: dict[str, re.Pattern[str]] = {}

    def add_rule(self, rule: Rule) -> None:
        """Add a rule to the engine.

        Args:
            rule: Rule to add.
        """
        # Create new list with the rule added
        rules = list(self.rule_set.rules)
        rules.append(rule)
        self.rule_set = RuleSet(rules=rules, name=self.rule_set.name)
        logger.info("Added rule", rule_name=rule.name, rule_id=str(rule.id))

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a rule by ID.

        Args:
            rule_id: UUID of rule to remove.

        Returns:
            True if rule was removed.
        """
        from uuid import UUID

        try:
            uuid = UUID(rule_id)
        except ValueError:
            return False

        rules = [r for r in self.rule_set.rules if r.id != uuid]
        if len(rules) < len(self.rule_set.rules):
            self.rule_set = RuleSet(rules=rules, name=self.rule_set.name)
            logger.info("Removed rule", rule_id=rule_id)
            return True
        return False

    def _get_field_value(self, message: EmailMessage, field: str) -> str | bool | list[str]:
        """Extract field value from message.

        Args:
            message: Email message.
            field: Field path to extract.

        Returns:
            Field value (string, bool, or list).
        """
        if field == "sender_domain":
            return message.sender_domain or ""
        if field == "subject":
            return message.subject
        if field == "from_address.email":
            return message.from_address.email if message.from_address else ""
        if field == "from_address.name":
            return message.from_address.name or "" if message.from_address else ""
        if field == "body_preview":
            return message.body_preview
        if field == "importance":
            return message.importance
        if field == "has_attachments":
            return message.has_attachments
        if field == "categories":
            return message.categories
        return ""

    def _match_condition(
        self,
        value: str | bool | list[str],
        condition: RuleCondition,
    ) -> bool:
        """Check if value matches condition.

        Args:
            value: Field value to check.
            condition: Condition to match against.

        Returns:
            True if condition is satisfied.
        """
        # Handle boolean fields
        if isinstance(value, bool):
            if condition.operator == RuleOperator.EQUALS:
                return value == (str(condition.value).lower() == "true")
            if condition.operator == RuleOperator.NOT_EQUALS:
                return value != (str(condition.value).lower() == "true")
            return False

        # Handle list fields
        if isinstance(value, list):
            if condition.operator == RuleOperator.CONTAINS:
                return any(str(condition.value).lower() in v.lower() for v in value)
            if condition.operator == RuleOperator.IS_EMPTY:
                return len(value) == 0
            if condition.operator == RuleOperator.IS_NOT_EMPTY:
                return len(value) > 0
            return False

        # Handle string fields
        str_value = str(value)
        condition_value = str(condition.value) if condition.value else ""

        # Case sensitivity
        if not condition.case_sensitive:
            str_value = str_value.lower()
            condition_value = condition_value.lower()

        match condition.operator:
            case RuleOperator.EQUALS:
                return str_value == condition_value
            case RuleOperator.NOT_EQUALS:
                return str_value != condition_value
            case RuleOperator.CONTAINS:
                return condition_value in str_value
            case RuleOperator.NOT_CONTAINS:
                return condition_value not in str_value
            case RuleOperator.STARTS_WITH:
                return str_value.startswith(condition_value)
            case RuleOperator.ENDS_WITH:
                return str_value.endswith(condition_value)
            case RuleOperator.MATCHES_REGEX:
                pattern = self._compiled_patterns.get(condition_value)
                if not pattern:
                    try:
                        flags = 0 if condition.case_sensitive else re.IGNORECASE
                        pattern = re.compile(condition_value, flags)
                        self._compiled_patterns[condition_value] = pattern
                    except re.error:
                        return False
                return bool(pattern.search(str_value))
            case RuleOperator.IN_LIST:
                if isinstance(condition.value, list):
                    check_values = (
                        [v.lower() for v in condition.value]
                        if not condition.case_sensitive
                        else condition.value
                    )
                    return str_value in check_values
                return False
            case RuleOperator.NOT_IN_LIST:
                if isinstance(condition.value, list):
                    check_values = (
                        [v.lower() for v in condition.value]
                        if not condition.case_sensitive
                        else condition.value
                    )
                    return str_value not in check_values
                return True
            case RuleOperator.IS_EMPTY:
                return not str_value.strip()
            case RuleOperator.IS_NOT_EMPTY:
                return bool(str_value.strip())
            case _:
                return False

    def _evaluate_rule(self, message: EmailMessage, rule: Rule) -> RuleMatch:
        """Evaluate a single rule against a message.

        Args:
            message: Email message to evaluate.
            rule: Rule to check.

        Returns:
            RuleMatch with result.
        """
        if not rule.enabled:
            return RuleMatch(matched=False)

        # All conditions must match (AND logic)
        matched_conditions: list[RuleCondition] = []
        for condition in rule.conditions:
            value = self._get_field_value(message, condition.field)
            if self._match_condition(value, condition):
                matched_conditions.append(condition)
            else:
                # Condition failed - rule doesn't match
                return RuleMatch(matched=False)

        # All conditions matched
        return RuleMatch(
            matched=True,
            rule=rule,
            action=rule.action,
            conditions_matched=matched_conditions,
        )

    async def evaluate(self, message: EmailMessage) -> RuleMatch:
        """Evaluate all rules against a message.

        Evaluates rules in priority order and returns the first match.

        Args:
            message: Email message to evaluate.

        Returns:
            RuleMatch with the first matching rule, or no match.
        """
        for rule in self.rule_set.enabled_rules:
            result = self._evaluate_rule(message, rule)
            if result.matched:
                logger.debug(
                    "Rule matched",
                    rule_name=rule.name,
                    rule_id=str(rule.id),
                    message_id=message.id,
                )
                if rule.stop_processing:
                    return result

        return RuleMatch(matched=False)

    async def evaluate_all(self, message: EmailMessage) -> list[RuleMatch]:
        """Evaluate all rules and return all matches.

        Unlike evaluate(), this returns all matching rules
        regardless of stop_processing flag.

        Args:
            message: Email message to evaluate.

        Returns:
            List of all matching rules.
        """
        matches: list[RuleMatch] = []
        for rule in self.rule_set.enabled_rules:
            result = self._evaluate_rule(message, rule)
            if result.matched:
                matches.append(result)
        return matches
