"""Business workflows for email operations.

This package contains workflow implementations for managing
subscriptions, handling automations, and approval processes.

Modules:
    subscription_manager: Subscription tracking and management
    automation_handler: Automated email handling
    approval: Approval workflow for destructive actions
"""

from mysa_mail.workflows.approval import ApprovalWorkflow, PendingApproval
from mysa_mail.workflows.automation_handler import AutomationHandler
from mysa_mail.workflows.subscription_manager import SubscriptionManager

__all__ = [
    "SubscriptionManager",
    "AutomationHandler",
    "ApprovalWorkflow",
    "PendingApproval",
]
