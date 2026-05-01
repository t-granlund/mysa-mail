"""Tests for Graph-backed email intelligence loader."""

from datetime import UTC, datetime

from mysa_mail.briefing.loaders.email_graph import GraphEmailIntelLoader
from mysa_mail.briefing.sources.email_intel import EmailIntelKind
from mysa_mail.models.bucket import ActionBucket, StorageBucket
from mysa_mail.models.classification import ClassificationBatch, ClassificationResult, ReasonCode
from mysa_mail.models.email import EmailAddress, EmailMessage


class FakeGraph:
    def __init__(self, messages: list[EmailMessage]) -> None:
        self.messages = messages
        self.unread_called = False
        self.inbox_called = False

    async def get_unread_messages(self, *, limit: int, include_headers: bool) -> list[EmailMessage]:
        self.unread_called = True
        assert limit == 10
        assert include_headers is True
        return self.messages

    async def get_inbox_messages(self, *, limit: int, include_headers: bool) -> list[EmailMessage]:
        self.inbox_called = True
        assert limit == 10
        assert include_headers is True
        return self.messages


class FakeOrchestrator:
    def __init__(self, results: list[ClassificationResult]) -> None:
        self.results = results

    async def classify_batch(self, messages: list[EmailMessage]) -> ClassificationBatch:
        return ClassificationBatch(
            results=self.results,
            processed_count=len(messages),
            error_count=0,
        )


def _message(message_id: str, subject: str) -> EmailMessage:
    return EmailMessage(
        id=message_id,
        subject=subject,
        body_preview="Preview text",
        from_address=EmailAddress(email="ops@example.com", name="Ops"),
        received_at=datetime(2026, 4, 30, 8, 15, tzinfo=UTC),
        web_link="https://outlook.example/message",
    )


def _result(
    message_id: str,
    *,
    action_buckets: list[ActionBucket],
    storage_bucket: StorageBucket = StorageBucket.ARCHIVE,
) -> ClassificationResult:
    return ClassificationResult(
        message_id=message_id,
        storage_bucket=storage_bucket,
        action_buckets=action_buckets,
        reason_codes=[ReasonCode.TIME_SENSITIVE],
        confidence=0.91,
    )


async def test_graph_email_loader_maps_classifications_to_intel_items() -> None:
    """Unread Graph messages are classified and adapted into briefing items."""
    messages = [_message("urgent", "Outage"), _message("fyi", "FYI")]
    graph = FakeGraph(messages)
    orchestrator = FakeOrchestrator([
        _result("urgent", action_buckets=[ActionBucket.URGENT]),
        _result("fyi", action_buckets=[ActionBucket.FYI]),
    ])

    items = await GraphEmailIntelLoader(graph, orchestrator, limit=10)()

    assert graph.unread_called is True
    assert len(items) == 1
    assert items[0].message_id == "urgent"
    assert items[0].kind == EmailIntelKind.URGENT
    assert items[0].sender == "Ops"
    assert items[0].confidence == 0.91
    assert items[0].link == "https://outlook.example/message"
    assert items[0].reason == "Time Sensitive"


async def test_graph_email_loader_can_scan_read_and_unread_inbox() -> None:
    """Loader can use the full inbox when requested."""
    graph = FakeGraph([_message("sub", "Newsletter")])
    orchestrator = FakeOrchestrator([
        _result(
            "sub",
            action_buckets=[ActionBucket.FYI],
            storage_bucket=StorageBucket.SUBSCRIPTIONS_REVIEW,
        )
    ])

    items = await GraphEmailIntelLoader(
        graph,
        orchestrator,
        limit=10,
        unread_only=False,
    )()

    assert graph.inbox_called is True
    assert items[0].kind == EmailIntelKind.SUBSCRIPTION_REVIEW
