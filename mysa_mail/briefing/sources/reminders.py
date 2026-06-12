"""Reminders briefing source.

The source accepts an injected async loader so we can validate grouping and
rendering before wiring real iCloud CalDAV credentials. This is not procrastination;
this is how adults avoid testing against their spouse's grocery list.
"""

from collections.abc import Awaitable, Callable
from datetime import date, timedelta
from typing import Any

from mysa_mail.briefing.models import (
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
    BriefingSourceResult,
)
from mysa_mail.briefing.protocol import BriefingSource
from mysa_mail.services.caldav_todo import CalDAVTodo, todo_due_date

ReminderLoader = Callable[[], Awaitable[list[CalDAVTodo]]]


class RemindersBriefingSource(BriefingSource):
    """Group reminder todos into overdue/today/soon briefing sections."""

    def __init__(self, loader: ReminderLoader, *, soon_days: int = 3) -> None:
        self._loader = loader
        self.soon_days = soon_days

    @property
    def name(self) -> str:
        return "reminders.caldav"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        del slot, context
        todos = [todo for todo in await self._loader() if not todo.is_completed]
        overdue = []
        today = []
        soon = []
        soon_cutoff = briefing_date + timedelta(days=self.soon_days)

        for todo in todos:
            due = todo_due_date(todo)
            if due is None:
                continue
            if due < briefing_date:
                overdue.append(todo)
            elif due == briefing_date:
                today.append(todo)
            elif due <= soon_cutoff:
                soon.append(todo)

        return BriefingSourceResult(
            source_name=self.name,
            sections=[
                section
                for section in [
                    _section(
                        "reminders_overdue",
                        "Overdue Reminders",
                        "🚨",
                        overdue,
                        BriefingPriority.HIGH,
                    ),
                    _section("reminders_today", "Due Today", "✅", today, BriefingPriority.MEDIUM),
                    _section("reminders_soon", "Due Soon", "🗓️", soon, BriefingPriority.LOW),
                ]
                if section.items
            ],
            metadata={"soon_days": self.soon_days},
        )


def _section(
    section_id: str,
    title: str,
    icon: str,
    todos: list[CalDAVTodo],
    default_priority: BriefingPriority,
) -> BriefingSection:
    return BriefingSection(
        id=section_id,
        title=title,
        icon=icon,
        items=[
            _item(todo, default_priority=default_priority) for todo in sorted(todos, key=_sort_key)
        ],
    )


def _item(todo: CalDAVTodo, *, default_priority: BriefingPriority) -> BriefingItem:
    priority = _priority(todo, default_priority=default_priority)
    due = todo.due.isoformat() if todo.due else None
    return BriefingItem(
        headline=todo.summary,
        summary=todo.description,
        why_it_matters="This reminder is time-sensitive and can affect today's plan.",
        recommended_action="Handle or reschedule this reminder.",
        priority=priority,
        metadata={
            "uid": todo.uid,
            "due": due,
            "list_name": todo.list_name,
            "priority": todo.priority,
            "priority_label": todo.priority_label,
        },
    )


def _priority(todo: CalDAVTodo, *, default_priority: BriefingPriority) -> BriefingPriority:
    if todo.priority_label == "high":
        return BriefingPriority.HIGH
    if todo.priority_label == "medium" and default_priority == BriefingPriority.LOW:
        return BriefingPriority.MEDIUM
    return default_priority


def _sort_key(todo: CalDAVTodo) -> tuple[str, str]:
    due = todo.due.isoformat() if todo.due else "9999"
    return (due, todo.summary.lower())
