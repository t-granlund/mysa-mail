"""Tests for personal-intelligence briefing API endpoints."""

from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from mysa_mail.api.routes.briefing import router
from mysa_mail.briefing import BriefingSlot
from mysa_mail.briefing.defaults import sample_briefing
from mysa_mail.storage.briefing_runs import upsert_briefing_run
from mysa_mail.storage.database import close_db, init_db


@pytest.fixture
async def fresh_db(monkeypatch: pytest.MonkeyPatch) -> None:
    from mysa_mail.config import get_settings

    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    get_settings.cache_clear()
    await init_db()
    try:
        yield
    finally:
        await close_db()
        get_settings.cache_clear()


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    return TestClient(app)


def test_get_today_briefing_sample_json() -> None:
    """Sample JSON endpoint feeds the future /today PWA."""
    response = _client().get(
        "/api/v1/briefing/today",
        params={"sample": "true", "slot": "morning", "date": "2026-04-30"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["slot"] == "morning"
    assert data["briefing_date"] == "2026-04-30"
    assert data["item_count"] == 8
    assert data["sections"][0]["id"] == "right_now"
    assert [section["id"] for section in data["sections"]] == [
        "right_now",
        "calendar_today",
        "reminders_today",
        "email_urgent",
        "weather",
        "ai",
        "nwa",
        "walmart",
    ]


def test_get_today_briefing_sample_html() -> None:
    """HTML endpoint returns static briefing output."""
    response = _client().get(
        "/api/v1/briefing/today.html",
        params={"sample": "true", "slot": "morning", "date": "2026-04-30"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Briefing engine is alive" in response.text
    assert "<!DOCTYPE html>" in response.text


def test_get_today_briefing_rejects_bad_slot() -> None:
    """Slot query is constrained at the API boundary."""
    response = _client().get("/api/v1/briefing/today", params={"slot": "breakfast"})

    assert response.status_code == 422


def test_live_email_requires_bearer_token() -> None:
    """Live email intelligence requires explicit Graph auth."""
    response = _client().get(
        "/api/v1/briefing/today",
        params={"sample": "false", "weather": "false", "news": "false", "email": "true"},
    )

    assert response.status_code == 401
    assert "email=true" in response.json()["detail"]


@pytest.mark.usefixtures("fresh_db")
async def test_get_latest_briefing_returns_persisted_run() -> None:
    """Latest endpoint returns stored briefing payloads for /today clients."""
    briefing = sample_briefing(
        slot=BriefingSlot.EVENING,
        briefing_date=date(2026, 4, 30),
        user_id="tyler",
    )
    await upsert_briefing_run(briefing)

    response = _client().get(
        "/api/v1/briefing/latest",
        params={"user_id": "tyler", "slot": "evening", "date": "2026-04-30"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["idempotency_key"] == "briefing:tyler:2026-04-30:evening"
    assert data["item_count"] == 8


@pytest.mark.usefixtures("fresh_db")
async def test_get_latest_briefing_404_when_missing() -> None:
    """Missing stored briefing returns a real 404."""
    response = _client().get("/api/v1/briefing/latest", params={"user_id": "tyler"})

    assert response.status_code == 404
