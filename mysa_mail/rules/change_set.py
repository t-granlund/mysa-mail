"""Change set management for batch operations and rule proposals.

This module provides change tracking and batch application for
email operations, supporting undo/redo and approval workflows.
It also supports rule proposals with test results and impact analysis.

Example:
    >>> # Create a change set from a proposed rule
    >>> change_set = ChangeSet.from_rule_proposal(
    ...     rule_name="Archive Marketing Emails",
    ...     matching_criteria=MatchingCriteria(
    ...         sender_domain="marketing.example.com",
    ...     ),
    ...     destination_bucket=StorageBucket.ARCHIVE,
    ... )
    >>> 
    >>> # Test the rule against sample messages
    >>> await change_set.test_on_samples(messages[:10])
    >>> 
    >>> # Review impact and approve
    >>> print(change_set.get_impact_analysis())
    >>> change_set.approve("user@example.com")
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum, auto
from typing import Any, TYPE_CHECKING
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from mysa_mail.utils.logging import get_logger

if TYPE_CHECKING:
    from mysa_mail.models.bucket import ActionBucket, StorageBucket
    from mysa_mail.models.email import EmailMessage

logger = get_logger(__name__)


class ChangeType(StrEnum):
    """Types of changes that can be applied to messages."""

    MOVE = auto()
    CATEGORIZE = auto()
    MARK_READ = auto()
    MARK_UNREAD = auto()
    DELETE = auto()
    ARCHIVE = auto()


class ChangeStatus(StrEnum):
    """Status of a change item."""

    PENDING = auto()
    APPROVED = auto()
    APPLIED = auto()
    FAILED = auto()
    REVERTED = auto()


class ChangeSetItem(BaseModel):
    """Single change item in a change set.

    Represents one atomic change to apply to an email message.

    Attributes:
        id: Unique identifier for this change.
        message_id: Microsoft Graph message ID.
        change_type: Type of change to apply.
        target_folder: Target folder for MOVE operations.
        categories: Categories for CATEGORIZE operations.
        status: Current status of this change.
        error: Error message if change failed.
        applied_at: When the change was applied.
        metadata: Additional change-specific data.
    """

    model_config = ConfigDict(frozen=False)

    id: UUID = Field(default_factory=uuid4, description="Change item ID")
    message_id: str = Field(..., description="Target message ID")
    change_type: ChangeType = Field(..., description="Type of change")

    # Change-specific fields
    target_folder: str | None = Field(default=None, description="Target folder for MOVE")
    categories: list[str] = Field(default_factory=list, description="Categories to apply")

    # Status tracking
    status: ChangeStatus = Field(default=ChangeStatus.PENDING, description="Change status")
    error: str | None = Field(default=None, description="Error message if failed")
    applied_at: datetime | None = Field(default=None, description="When applied")

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional data")

    def mark_applied(self) -> None:
        """Mark this change as successfully applied."""
        self.status = ChangeStatus.APPLIED
        self.applied_at = datetime.now(UTC)

    def mark_failed(self, error: str) -> None:
        """Mark this change as failed.

        Args:
            error: Error message describing the failure.
        """
        self.status = ChangeStatus.FAILED
        self.error = error


class ChangeSet(BaseModel):
    """Collection of changes to apply as a batch.

    Manages a set of changes with support for approval workflows,
    batch application, and status tracking.

    Attributes:
        id: Unique identifier for this change set.
        name: Human-readable name for the change set.
        description: Description of what this change set does.
        items: List of change items.
        requires_approval: Whether changes need human approval.
        approved_by: Who approved the changes.
        approved_at: When changes were approved.
        created_at: When change set was created.
    """

    model_config = ConfigDict(frozen=False)

    id: UUID = Field(default_factory=uuid4, description="Change set ID")
    name: str = Field(default="", description="Change set name")
    description: str = Field(default="", description="Description")

    items: list[ChangeSetItem] = Field(default_factory=list, description="Change items")

    # Approval workflow
    requires_approval: bool = Field(default=True, description="Needs approval")
    approved_by: str | None = Field(default=None, description="Approver ID")
    approved_at: datetime | None = Field(default=None, description="Approval timestamp")

    # Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Creation timestamp",
    )

    @property
    def pending_count(self) -> int:
        """Count of pending changes."""
        return sum(1 for item in self.items if item.status == ChangeStatus.PENDING)

    @property
    def applied_count(self) -> int:
        """Count of applied changes."""
        return sum(1 for item in self.items if item.status == ChangeStatus.APPLIED)

    @property
    def failed_count(self) -> int:
        """Count of failed changes."""
        return sum(1 for item in self.items if item.status == ChangeStatus.FAILED)

    @property
    def is_approved(self) -> bool:
        """Check if change set is approved."""
        return not self.requires_approval or self.approved_at is not None

    @property
    def is_complete(self) -> bool:
        """Check if all changes have been processed."""
        return all(
            item.status in {ChangeStatus.APPLIED, ChangeStatus.FAILED}
            for item in self.items
        )

    def add_item(self, item: ChangeSetItem) -> None:
        """Add a change item to the set.

        Args:
            item: Change item to add.
        """
        self.items.append(item)

    def add_move(
        self,
        message_id: str,
        target_folder: str,
        **metadata: Any,
    ) -> ChangeSetItem:
        """Add a move operation to the change set.

        Args:
            message_id: Message to move.
            target_folder: Destination folder.
            **metadata: Additional metadata.

        Returns:
            Created ChangeSetItem.
        """
        item = ChangeSetItem(
            message_id=message_id,
            change_type=ChangeType.MOVE,
            target_folder=target_folder,
            metadata=dict(metadata),
        )
        self.add_item(item)
        return item

    def add_categorize(
        self,
        message_id: str,
        categories: list[str],
        **metadata: Any,
    ) -> ChangeSetItem:
        """Add a categorize operation to the change set.

        Args:
            message_id: Message to categorize.
            categories: Categories to apply.
            **metadata: Additional metadata.

        Returns:
            Created ChangeSetItem.
        """
        item = ChangeSetItem(
            message_id=message_id,
            change_type=ChangeType.CATEGORIZE,
            categories=categories,
            metadata=dict(metadata),
        )
        self.add_item(item)
        return item

    def approve(self, approver_id: str) -> None:
        """Approve this change set.

        Args:
            approver_id: Identifier of the approver.
        """
        self.approved_by = approver_id
        self.approved_at = datetime.now(UTC)
        for item in self.items:
            if item.status == ChangeStatus.PENDING:
                item.status = ChangeStatus.APPROVED
        logger.info("Change set approved", change_set_id=str(self.id), approver=approver_id)

    def get_summary(self) -> dict[str, Any]:
        """Get summary statistics for this change set.

        Returns:
            Dictionary with counts and status information.
        """
        by_type: dict[str, int] = {}
        for item in self.items:
            by_type[item.change_type.value] = by_type.get(item.change_type.value, 0) + 1

        return {
            "id": str(self.id),
            "name": self.name,
            "total_items": len(self.items),
            "pending": self.pending_count,
            "applied": self.applied_count,
            "failed": self.failed_count,
            "by_type": by_type,
            "is_approved": self.is_approved,
            "is_complete": self.is_complete,
        }


# =============================================================================
# Rule Proposal and Matching Criteria
# =============================================================================


class MatchOperator(StrEnum):
    """Operators for matching criteria."""

    EQUALS = auto()
    CONTAINS = auto()
    STARTS_WITH = auto()
    ENDS_WITH = auto()
    REGEX = auto()
    IN_LIST = auto()


class MatchingCriteria(BaseModel):
    """Criteria for matching emails to a rule.
    
    Supports matching on sender, domain, headers, subject, and body keywords.
    
    Attributes:
        sender_email: Match on exact sender email.
        sender_domain: Match on sender domain.
        sender_pattern: Regex pattern for sender matching.
        subject_keywords: Keywords to match in subject.
        subject_pattern: Regex pattern for subject.
        body_keywords: Keywords to match in body.
        headers: Header-based matching rules.
        has_attachments: Filter by attachment presence.
        importance: Filter by importance level.
        categories: Filter by existing categories.
    """
    
    model_config = ConfigDict(frozen=True)
    
    # Sender matching
    sender_email: str | None = Field(default=None, description="Exact sender email")
    sender_emails: list[str] = Field(default_factory=list, description="List of sender emails")
    sender_domain: str | None = Field(default=None, description="Sender domain")
    sender_domains: list[str] = Field(default_factory=list, description="List of sender domains")
    sender_pattern: str | None = Field(default=None, description="Regex for sender")
    
    # Subject matching
    subject_keywords: list[str] = Field(default_factory=list, description="Subject keywords")
    subject_pattern: str | None = Field(default=None, description="Regex for subject")
    subject_operator: MatchOperator = Field(default=MatchOperator.CONTAINS)
    
    # Body matching
    body_keywords: list[str] = Field(default_factory=list, description="Body keywords")
    body_pattern: str | None = Field(default=None, description="Regex for body")
    
    # Header matching
    has_list_unsubscribe: bool | None = Field(default=None, description="Has List-Unsubscribe")
    has_list_id: bool | None = Field(default=None, description="Has list-id")
    list_id_pattern: str | None = Field(default=None, description="Pattern for list-id")
    
    # Metadata matching
    has_attachments: bool | None = Field(default=None, description="Has attachments")
    importance: str | None = Field(default=None, description="Importance level")
    categories: list[str] = Field(default_factory=list, description="Existing categories")
    
    # Exceptions (messages NOT to match)
    except_senders: list[str] = Field(default_factory=list, description="Senders to exclude")
    except_domains: list[str] = Field(default_factory=list, description="Domains to exclude")
    except_subject_keywords: list[str] = Field(default_factory=list, description="Subject keywords to exclude")
    
    def matches(self, message: "EmailMessage") -> bool:
        """Check if a message matches this criteria.
        
        Args:
            message: Email message to check.
            
        Returns:
            True if message matches all specified criteria.
        """
        import re
        
        # Check exceptions first
        if message.from_address:
            sender = message.from_address.email.lower()
            domain = message.from_address.domain.lower()
            
            if sender in [e.lower() for e in self.except_senders]:
                return False
            if domain in [d.lower() for d in self.except_domains]:
                return False
        
        if message.subject:
            for kw in self.except_subject_keywords:
                if kw.lower() in message.subject.lower():
                    return False
        
        # Check sender criteria
        if self.sender_email and message.from_address:
            if message.from_address.email.lower() != self.sender_email.lower():
                return False
        
        if self.sender_emails and message.from_address:
            if message.from_address.email.lower() not in [e.lower() for e in self.sender_emails]:
                return False
        
        if self.sender_domain and message.from_address:
            if message.from_address.domain.lower() != self.sender_domain.lower():
                return False
        
        if self.sender_domains and message.from_address:
            if message.from_address.domain.lower() not in [d.lower() for d in self.sender_domains]:
                return False
        
        if self.sender_pattern and message.from_address:
            if not re.search(self.sender_pattern, message.from_address.email, re.IGNORECASE):
                return False
        
        # Check subject criteria
        if self.subject_keywords:
            if not message.subject:
                return False
            subject_lower = message.subject.lower()
            if not any(kw.lower() in subject_lower for kw in self.subject_keywords):
                return False
        
        if self.subject_pattern:
            if not message.subject or not re.search(self.subject_pattern, message.subject, re.IGNORECASE):
                return False
        
        # Check body criteria
        if self.body_keywords:
            body_text = (message.body_preview or "") + (message.body_content or "")
            body_lower = body_text.lower()
            if not any(kw.lower() in body_lower for kw in self.body_keywords):
                return False
        
        # Check header criteria
        if self.has_list_unsubscribe is not None:
            if bool(message.list_unsubscribe) != self.has_list_unsubscribe:
                return False
        
        if self.has_list_id is not None:
            if bool(message.list_id) != self.has_list_id:
                return False
        
        if self.list_id_pattern and message.list_id:
            if not re.search(self.list_id_pattern, message.list_id, re.IGNORECASE):
                return False
        
        # Check metadata criteria
        if self.has_attachments is not None:
            if message.has_attachments != self.has_attachments:
                return False
        
        if self.importance:
            if message.importance.lower() != self.importance.lower():
                return False
        
        return True
    
    def describe(self) -> str:
        """Get human-readable description of criteria."""
        parts = []
        
        if self.sender_email:
            parts.append(f"from {self.sender_email}")
        if self.sender_domain:
            parts.append(f"from @{self.sender_domain}")
        if self.sender_domains:
            parts.append(f"from domains: {', '.join(self.sender_domains)}")
        if self.subject_keywords:
            parts.append(f"subject contains: {', '.join(self.subject_keywords)}")
        if self.has_list_unsubscribe:
            parts.append("has unsubscribe header")
        if self.has_attachments:
            parts.append("has attachments")
        
        return " AND ".join(parts) if parts else "(no criteria)"


@dataclass
class TestResult:
    """Result of testing a rule against a sample message.
    
    Attributes:
        message_id: ID of the tested message.
        subject: Subject of the message.
        sender: Sender email.
        matched: Whether the rule matched.
        would_apply: What changes would be applied.
        current_state: Current folder/categories.
    """
    
    message_id: str
    subject: str
    sender: str
    matched: bool
    would_apply: str
    current_folder: str | None = None
    current_categories: list[str] = field(default_factory=list)


@dataclass  
class ImpactAnalysis:
    """Analysis of a rule's potential impact.
    
    Attributes:
        estimated_weekly: Estimated messages affected per week.
        estimated_monthly: Estimated messages affected per month.
        sample_size: Number of messages tested.
        match_rate: Percentage of samples that matched.
        affected_senders: Unique senders that would be affected.
        affected_domains: Unique domains that would be affected.
        risk_level: Assessed risk (low, medium, high).
        risk_factors: List of identified risks.
    """
    
    estimated_weekly: int = 0
    estimated_monthly: int = 0
    sample_size: int = 0
    match_rate: float = 0.0
    affected_senders: list[str] = field(default_factory=list)
    affected_domains: list[str] = field(default_factory=list)
    risk_level: str = "low"
    risk_factors: list[str] = field(default_factory=list)


class RuleProposalStatus(StrEnum):
    """Status of a rule proposal."""
    
    DRAFT = auto()  # Being edited
    TESTING = auto()  # Testing on samples
    PENDING_APPROVAL = auto()  # Awaiting approval
    APPROVED = auto()  # Approved, ready to activate
    ACTIVE = auto()  # Currently active
    REJECTED = auto()  # Rejected by user
    ROLLED_BACK = auto()  # Was active, now rolled back


class RuleProposal(BaseModel):
    """A proposed rule with full workflow support.
    
    This extends the basic ChangeSet concept to support:
    - Named rules with matching criteria
    - Testing on sample messages
    - Impact analysis
    - Approval workflow
    - Rollback plan
    
    Attributes:
        id: Unique identifier.
        name: Human-readable rule name.
        description: What this rule does.
        matching_criteria: Criteria for matching emails.
        destination_bucket: Target storage bucket.
        action_tags: Action bucket tags to apply.
        status: Current status in workflow.
        test_results: Results from sample testing.
        impact_analysis: Estimated impact.
        rollback_plan: How to undo if needed.
    """
    
    model_config = ConfigDict(frozen=False)
    
    # Identity
    id: UUID = Field(default_factory=uuid4, description="Rule ID")
    name: str = Field(..., description="Rule name")
    description: str = Field(default="", description="Rule description")
    
    # Matching
    matching_criteria: MatchingCriteria = Field(..., description="Matching criteria")
    
    # Actions
    destination_bucket: str = Field(..., description="Target storage bucket")
    action_tags: list[str] = Field(default_factory=list, description="Action tags")
    categories_to_add: list[str] = Field(default_factory=list, description="Categories to add")
    mark_as_read: bool = Field(default=False, description="Mark matched messages as read")
    
    # Status
    status: RuleProposalStatus = Field(
        default=RuleProposalStatus.DRAFT,
        description="Workflow status",
    )
    
    # Testing
    test_results: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Test results on sample messages",
    )
    test_sample_count: int = Field(default=0, description="Number of samples tested")
    test_match_count: int = Field(default=0, description="Number of matches in test")
    
    # Impact Analysis
    estimated_weekly_impact: int = Field(default=0, description="Est. weekly messages")
    estimated_monthly_impact: int = Field(default=0, description="Est. monthly messages")
    affected_senders: list[str] = Field(default_factory=list, description="Affected senders")
    affected_domains: list[str] = Field(default_factory=list, description="Affected domains")
    risk_level: str = Field(default="low", description="Risk: low, medium, high")
    risk_notes: str = Field(default="", description="Risk assessment notes")
    
    # Rollback
    rollback_plan: str = Field(
        default="Disable rule and move affected messages back to inbox",
        description="How to undo this rule",
    )
    previous_state_snapshot: dict[str, Any] = Field(
        default_factory=dict,
        description="Snapshot for rollback",
    )
    
    # Approval
    requires_approval: bool = Field(default=True, description="Needs approval")
    approved_by: str | None = Field(default=None, description="Approver")
    approved_at: datetime | None = Field(default=None, description="Approval time")
    rejection_reason: str | None = Field(default=None, description="Why rejected")
    
    # Timestamps
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Creation time",
    )
    activated_at: datetime | None = Field(default=None, description="When activated")
    rolled_back_at: datetime | None = Field(default=None, description="When rolled back")
    
    # Source
    source: str = Field(
        default="manual",
        description="How rule was created: manual, ai_suggested, import",
    )
    confidence: float = Field(
        default=1.0,
        description="AI confidence if suggested (0-1)",
        ge=0.0,
        le=1.0,
    )
    
    async def test_on_samples(
        self,
        messages: list["EmailMessage"],
    ) -> list[TestResult]:
        """Test the rule on sample messages.
        
        Args:
            messages: Sample messages to test against.
            
        Returns:
            List of TestResult for each message.
        """
        results = []
        matched_senders = set()
        matched_domains = set()
        
        for msg in messages:
            matched = self.matching_criteria.matches(msg)
            
            result = TestResult(
                message_id=msg.id,
                subject=msg.subject or "(no subject)",
                sender=msg.from_address.email if msg.from_address else "unknown",
                matched=matched,
                would_apply=f"Move to {self.destination_bucket}" if matched else "No change",
                current_categories=msg.categories,
            )
            results.append(result)
            
            if matched and msg.from_address:
                matched_senders.add(msg.from_address.email)
                matched_domains.add(msg.from_address.domain)
            
            # Store as dict for serialization
            self.test_results.append({
                "message_id": result.message_id,
                "subject": result.subject[:50],
                "sender": result.sender,
                "matched": result.matched,
            })
        
        self.test_sample_count = len(messages)
        self.test_match_count = sum(1 for r in results if r.matched)
        self.affected_senders = list(matched_senders)
        self.affected_domains = list(matched_domains)
        self.status = RuleProposalStatus.TESTING
        
        # Estimate impact (rough calculation)
        if self.test_sample_count > 0:
            match_rate = self.test_match_count / self.test_sample_count
            # Assume sample represents ~1 week
            self.estimated_weekly_impact = int(self.test_match_count)
            self.estimated_monthly_impact = int(self.test_match_count * 4)
        
        # Assess risk
        self._assess_risk()
        
        logger.info(
            "Tested rule on samples",
            rule_name=self.name,
            samples=self.test_sample_count,
            matches=self.test_match_count,
        )
        
        return results
    
    def _assess_risk(self) -> None:
        """Assess the risk level of this rule."""
        risk_factors = []
        
        # High match rate could be risky
        if self.test_sample_count > 0:
            match_rate = self.test_match_count / self.test_sample_count
            if match_rate > 0.5:
                risk_factors.append(f"High match rate ({match_rate:.0%})")
        
        # Broad domain matching is risky
        if len(self.affected_domains) > 5:
            risk_factors.append(f"Affects {len(self.affected_domains)} domains")
        
        # Check for business-critical domains
        critical_domains = ["httbrands.com", "frenchies.com", "thelashlounge.com", "bishopscuts.com"]
        critical_affected = [d for d in self.affected_domains if d in critical_domains]
        if critical_affected:
            risk_factors.append(f"Affects business domains: {', '.join(critical_affected)}")
        
        # Set risk level
        if len(risk_factors) >= 2 or critical_affected:
            self.risk_level = "high"
        elif len(risk_factors) == 1:
            self.risk_level = "medium"
        else:
            self.risk_level = "low"
        
        self.risk_notes = "; ".join(risk_factors) if risk_factors else "No significant risks identified"
    
    def approve(self, approver: str) -> None:
        """Approve this rule proposal."""
        self.approved_by = approver
        self.approved_at = datetime.now(UTC)
        self.status = RuleProposalStatus.APPROVED
        logger.info("Rule approved", rule_name=self.name, approver=approver)
    
    def reject(self, reason: str) -> None:
        """Reject this rule proposal."""
        self.rejection_reason = reason
        self.status = RuleProposalStatus.REJECTED
        logger.info("Rule rejected", rule_name=self.name, reason=reason)
    
    def activate(self) -> None:
        """Activate this rule."""
        if self.status != RuleProposalStatus.APPROVED:
            raise ValueError("Rule must be approved before activation")
        self.status = RuleProposalStatus.ACTIVE
        self.activated_at = datetime.now(UTC)
        logger.info("Rule activated", rule_name=self.name)
    
    def rollback(self, reason: str = "") -> None:
        """Roll back this rule."""
        self.status = RuleProposalStatus.ROLLED_BACK
        self.rolled_back_at = datetime.now(UTC)
        if reason:
            self.risk_notes = f"Rolled back: {reason}"
        logger.info("Rule rolled back", rule_name=self.name, reason=reason)
    
    def to_change_set(self, message_ids: list[str]) -> ChangeSet:
        """Convert this rule to a change set for specific messages.
        
        Args:
            message_ids: Messages to apply the rule to.
            
        Returns:
            ChangeSet ready for application.
        """
        change_set = ChangeSet(
            name=f"Apply: {self.name}",
            description=self.description,
            requires_approval=self.requires_approval,
        )
        
        for msg_id in message_ids:
            change_set.add_move(
                message_id=msg_id,
                target_folder=self.destination_bucket,
                rule_id=str(self.id),
                rule_name=self.name,
            )
            
            if self.categories_to_add:
                change_set.add_categorize(
                    message_id=msg_id,
                    categories=self.categories_to_add,
                )
        
        return change_set
    
    def get_summary(self) -> dict[str, Any]:
        """Get summary for display."""
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "criteria": self.matching_criteria.describe(),
            "destination": self.destination_bucket,
            "test_results": {
                "samples": self.test_sample_count,
                "matches": self.test_match_count,
                "match_rate": (
                    self.test_match_count / self.test_sample_count
                    if self.test_sample_count > 0 else 0
                ),
            },
            "impact": {
                "weekly": self.estimated_weekly_impact,
                "monthly": self.estimated_monthly_impact,
                "senders": len(self.affected_senders),
                "domains": len(self.affected_domains),
            },
            "risk": {
                "level": self.risk_level,
                "notes": self.risk_notes,
            },
            "rollback_plan": self.rollback_plan,
        }
