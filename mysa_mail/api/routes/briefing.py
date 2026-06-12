"""Personal intelligence briefing endpoints.

These are the API counterparts to ``mysa-mail briefing`` CLI commands. They are
additive and deliberately source-light while the News-Household absorption
continues: sample mode is stable for frontend work, live mode uses the currently
ported weather/RSS sources.
"""

from datetime import date

from fastapi import APIRouter, Header, HTTPException, Query, status
from fastapi.responses import HTMLResponse

from mysa_mail.briefing.defaults import (
    build_default_briefing_service,
    current_slot,
    sample_briefing,
)
from mysa_mail.briefing.loaders import GraphEmailIntelLoader
from mysa_mail.briefing.models import Briefing, BriefingSlot
from mysa_mail.briefing.renderer import render_briefing_html
from mysa_mail.briefing.sources.email_intel import EmailIntelBriefingSource
from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.services.graph_client import GraphClient
from mysa_mail.storage.briefing_runs import get_latest_briefing_run

router = APIRouter(prefix="/briefing")


def _parse_slot(value: str) -> BriefingSlot:
    if value == "auto":
        return current_slot()
    return BriefingSlot(value.lower())


@router.get("/today", response_model=Briefing)
async def get_today_personal_briefing(
    slot: str = Query(default="auto", pattern="^(auto|morning|afternoon|evening)$"),
    sample: bool = Query(
        default=True,
        description="Return deterministic sample data. Set false for live weather/RSS sources.",
    ),
    briefing_date: date | None = Query(default=None, alias="date"),
    weather: bool = Query(default=True, description="Include Open-Meteo weather in live mode"),
    news: bool = Query(default=True, description="Include RSS/Atom news in live mode"),
    email: bool = Query(default=False, description="Include live Graph-backed email intelligence"),
    email_limit: int = Query(default=25, ge=1, le=100, description="Inbox messages to classify"),
    email_unread_only: bool = Query(default=True, description="Only scan unread inbox messages"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> Briefing:
    """Return the current personal-intelligence briefing as JSON."""
    selected_slot = _parse_slot(slot)
    if sample:
        return sample_briefing(slot=selected_slot, briefing_date=briefing_date)

    graph: GraphClient | None = None
    try:
        extra_sources = []
        if email:
            token = _bearer_token(authorization)
            graph = GraphClient.from_access_token(token)
            loader = GraphEmailIntelLoader(
                graph=graph,
                orchestrator=ClassificationOrchestrator(),
                limit=email_limit,
                unread_only=email_unread_only,
            )
            extra_sources.append(EmailIntelBriefingSource(loader))

        service = build_default_briefing_service(
            include_weather=weather,
            include_news=news,
            extra_sources=extra_sources,
        )
        return await service.generate(slot=selected_slot, briefing_date=briefing_date)
    finally:
        if graph is not None:
            await graph.close()


@router.get("/latest", response_model=Briefing)
async def get_latest_personal_briefing(
    user_id: str = Query(default="default"),
    slot: str | None = Query(default=None, pattern="^(morning|afternoon|evening)$"),
    briefing_date: date | None = Query(default=None, alias="date"),
) -> Briefing:
    """Return the latest persisted personal-intelligence briefing."""
    selected_slot = BriefingSlot(slot) if slot else None
    stored = await get_latest_briefing_run(
        user_id=user_id,
        slot=selected_slot,
        briefing_date=briefing_date,
    )
    if stored is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No persisted briefing run found",
        )
    return stored.briefing


@router.get("/today.html", response_class=HTMLResponse)
async def get_today_personal_briefing_html(
    slot: str = Query(default="auto", pattern="^(auto|morning|afternoon|evening)$"),
    sample: bool = Query(default=True),
    briefing_date: date | None = Query(default=None, alias="date"),
    weather: bool = Query(default=True),
    news: bool = Query(default=True),
    email: bool = Query(default=False),
    email_limit: int = Query(default=25, ge=1, le=100),
    email_unread_only: bool = Query(default=True),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> HTMLResponse:
    """Return the current personal-intelligence briefing as static HTML."""
    briefing = await get_today_personal_briefing(
        slot=slot,
        sample=sample,
        briefing_date=briefing_date,
        weather=weather,
        news=news,
        email=email,
        email_limit=email_limit,
        email_unread_only=email_unread_only,
        authorization=authorization,
    )
    return HTMLResponse(render_briefing_html(briefing))


def _bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization: Bearer <token> is required when email=true",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token is empty",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token
