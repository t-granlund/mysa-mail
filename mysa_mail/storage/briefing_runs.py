"""Persistence helpers for generated briefing runs."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select

from mysa_mail.briefing.models import Briefing, BriefingSlot
from mysa_mail.storage.database import BriefingRunDB, get_session


@dataclass(frozen=True)
class StoredBriefingRun:
    """Stored briefing run projection returned by repository helpers."""

    idempotency_key: str
    briefing: Briefing
    html_path: str | None = None


async def upsert_briefing_run(
    briefing: Briefing,
    *,
    html_path: str | None = None,
) -> StoredBriefingRun:
    """Insert or update a briefing run by its idempotency key."""
    payload = briefing.model_dump(mode="json")
    async with get_session() as session:
        result = await session.execute(
            select(BriefingRunDB).where(
                BriefingRunDB.idempotency_key == briefing.idempotency_key,
            )
        )
        record = result.scalar_one_or_none()
        if record is None:
            record = BriefingRunDB(idempotency_key=briefing.idempotency_key)
            session.add(record)

        record.user_id = briefing.user_id
        record.briefing_date = briefing.briefing_date.isoformat()
        record.slot = briefing.slot.value
        record.title = briefing.title
        record.item_count = briefing.item_count
        record.warning_count = len(briefing.warnings)
        record.payload = payload
        record.html_path = html_path
        record.generated_at = briefing.generated_at

    return StoredBriefingRun(
        idempotency_key=briefing.idempotency_key,
        briefing=briefing,
        html_path=html_path,
    )


async def get_briefing_run(idempotency_key: str) -> StoredBriefingRun | None:
    """Fetch a briefing run by idempotency key."""
    async with get_session() as session:
        result = await session.execute(
            select(BriefingRunDB).where(BriefingRunDB.idempotency_key == idempotency_key)
        )
        record = result.scalar_one_or_none()
        return _to_stored(record) if record else None


async def get_latest_briefing_run(
    *,
    user_id: str = "default",
    slot: BriefingSlot | None = None,
    briefing_date: date | None = None,
) -> StoredBriefingRun | None:
    """Fetch latest persisted briefing for a user, optionally scoped."""
    stmt = select(BriefingRunDB).where(BriefingRunDB.user_id == user_id)
    if slot is not None:
        stmt = stmt.where(BriefingRunDB.slot == slot.value)
    if briefing_date is not None:
        stmt = stmt.where(BriefingRunDB.briefing_date == briefing_date.isoformat())
    stmt = stmt.order_by(BriefingRunDB.generated_at.desc()).limit(1)

    async with get_session() as session:
        result = await session.execute(stmt)
        record = result.scalar_one_or_none()
        return _to_stored(record) if record else None


def _to_stored(record: BriefingRunDB) -> StoredBriefingRun:
    return StoredBriefingRun(
        idempotency_key=record.idempotency_key,
        briefing=Briefing.model_validate(record.payload),
        html_path=record.html_path,
    )
