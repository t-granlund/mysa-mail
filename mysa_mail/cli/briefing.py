"""Briefing CLI commands.

Local-first control surface for the News-Household absorption. These commands
work without the web app or honker engine running, which is the whole point of keeping a
local escape hatch instead of building a cloud-shaped dependency pretzel.
"""

from datetime import date
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from mysa_mail.briefing.defaults import (
    DEFAULT_ARCHIVE_KEEP_COUNT,
    DEFAULT_OUTPUT_DIR,
    build_default_briefing_service,
    current_slot,
    sample_briefing,
)
from mysa_mail.briefing.export import StaticBriefingExporter
from mysa_mail.briefing.loaders import GraphEmailIntelLoader
from mysa_mail.briefing.models import Briefing, BriefingSlot
from mysa_mail.briefing.sources.email_intel import EmailIntelBriefingSource
from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
from mysa_mail.services.auth import get_auth_service
from mysa_mail.services.graph_client import GraphClient

briefing_app = typer.Typer(
    help="Personal intelligence briefing commands",
    no_args_is_help=True,
)
console = Console()
DEFAULT_OUTPUT_PATH = Path(DEFAULT_OUTPUT_DIR)


def _parse_slot(value: str | None) -> BriefingSlot:
    if value is None or value == "auto":
        return current_slot()
    try:
        return BriefingSlot(value.lower())
    except ValueError as exc:
        msg = "slot must be one of: auto, morning, afternoon, evening"
        raise typer.BadParameter(msg) from exc


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        msg = "date must use YYYY-MM-DD format"
        raise typer.BadParameter(msg) from exc


async def _build_briefing(
    *,
    slot: BriefingSlot,
    briefing_date: date | None,
    sample: bool,
    include_weather: bool,
    include_news: bool,
    include_email: bool,
    email_limit: int,
    email_unread_only: bool,
) -> Briefing:
    if sample:
        return sample_briefing(slot=slot, briefing_date=briefing_date)

    graph: GraphClient | None = None
    try:
        extra_sources = []
        if include_email:
            auth = get_auth_service()
            if not auth.is_authenticated():
                raise typer.BadParameter(
                    "--email requires CLI auth; run `mysa-mail auth login` first"
                )
            graph = GraphClient(auth)
            loader = GraphEmailIntelLoader(
                graph=graph,
                orchestrator=ClassificationOrchestrator(),
                limit=email_limit,
                unread_only=email_unread_only,
            )
            extra_sources.append(EmailIntelBriefingSource(loader))

        service = build_default_briefing_service(
            include_weather=include_weather,
            include_news=include_news,
            extra_sources=extra_sources,
        )
        return await service.generate(slot=slot, briefing_date=briefing_date)
    finally:
        if graph is not None:
            await graph.close()


@briefing_app.command("generate")
def generate_briefing(
    output: Path = typer.Option(
        DEFAULT_OUTPUT_PATH,
        "--output",
        "-o",
        help="Folder for Current.html and archived briefings",
    ),
    slot: str = typer.Option(
        "auto",
        "--slot",
        "-s",
        help="auto, morning, afternoon, or evening",
    ),
    briefing_date: str | None = typer.Option(
        None,
        "--date",
        help="Briefing date (YYYY-MM-DD). Defaults to today.",
    ),
    sample: bool = typer.Option(
        False,
        "--sample",
        help="Generate deterministic sample data instead of live network sources",
    ),
    include_weather: bool = typer.Option(
        True,
        "--weather/--no-weather",
        help="Include Open-Meteo weather source when not using --sample",
    ),
    include_news: bool = typer.Option(
        True,
        "--news/--no-news",
        help="Include RSS/Atom news sources when not using --sample",
    ),
    keep: int = typer.Option(
        DEFAULT_ARCHIVE_KEEP_COUNT,
        "--keep",
        min=0,
        help="Number of archived HTML briefings to keep (Current.html is always kept)",
    ),
    include_email: bool = typer.Option(
        False,
        "--email/--no-email",
        help="Include live Graph-backed email intelligence when not using --sample",
    ),
    email_limit: int = typer.Option(25, "--email-limit", min=1, max=100),
    email_unread_only: bool = typer.Option(True, "--email-unread-only/--email-all"),
) -> None:
    """Generate and export a static briefing HTML artifact."""
    import asyncio

    async def _run() -> None:
        selected_slot = _parse_slot(slot)
        briefing = await _build_briefing(
            slot=selected_slot,
            briefing_date=_parse_date(briefing_date),
            sample=sample,
            include_weather=include_weather,
            include_news=include_news,
            include_email=include_email,
            email_limit=email_limit,
            email_unread_only=email_unread_only,
        )
        result = await StaticBriefingExporter(output).export_current(
            briefing,
            keep_count=keep,
        )

        console.print(
            Panel(
                f"[green]Generated {briefing.title}[/green]\n\n"
                f"Archive: [bold]{result.archive_path}[/bold]\n"
                f"Current: [bold]{result.current_path}[/bold]\n"
                f"Items: [bold]{briefing.item_count}[/bold]\n"
                f"Warnings: [bold]{len(briefing.warnings)}[/bold]\n"
                f"Removed old archives: [bold]{result.removed_archives}[/bold]",
                title="🗞️ Briefing Exported",
                border_style="green",
            )
        )

    asyncio.run(_run())


@briefing_app.command("print")
def print_briefing(
    slot: str = typer.Option("auto", "--slot", "-s", help="auto, morning, afternoon, evening"),
    sample: bool = typer.Option(
        True,
        "--sample/--live",
        help="Print sample data by default; use --live for network sources",
    ),
    include_weather: bool = typer.Option(True, "--weather/--no-weather"),
    include_news: bool = typer.Option(True, "--news/--no-news"),
    include_email: bool = typer.Option(False, "--email/--no-email"),
    email_limit: int = typer.Option(25, "--email-limit", min=1, max=100),
    email_unread_only: bool = typer.Option(True, "--email-unread-only/--email-all"),
) -> None:
    """Print a concise terminal preview of a briefing."""
    import asyncio

    async def _run() -> None:
        briefing = await _build_briefing(
            slot=_parse_slot(slot),
            briefing_date=None,
            sample=sample,
            include_weather=include_weather,
            include_news=include_news,
            include_email=include_email,
            email_limit=email_limit,
            email_unread_only=email_unread_only,
        )
        _print_summary(briefing)

    asyncio.run(_run())


@briefing_app.command("status")
def status() -> None:
    """Show local briefing configuration/status."""
    table = Table(title="🗞️ Briefing Configuration")
    table.add_column("Setting", style="bold")
    table.add_column("Value")
    table.add_row("Default output", DEFAULT_OUTPUT_DIR)
    table.add_row("Default archive keep", str(DEFAULT_ARCHIVE_KEEP_COUNT))
    table.add_row("Current auto slot", current_slot().value)
    table.add_row(
        "Implemented sources",
        "Open-Meteo weather, RSS/Atom news, Graph email intel seam",
    )
    table.add_row("Pending sources", "Live Calendar, live Reminders, honker schedule, PWA /today")
    console.print(table)


def _print_summary(briefing: Briefing) -> None:
    console.print(
        Panel(
            f"[bold]{briefing.title}[/bold]\n"
            f"Slot: {briefing.slot.value}\n"
            f"Items: {briefing.item_count}\n"
            f"Warnings: {len(briefing.warnings)}\n"
            f"Key: {briefing.idempotency_key}",
            title="🗞️ Briefing Preview",
            border_style="blue",
        )
    )
    for section in briefing.sections:
        table = Table(title=f"{section.icon} {section.title}", show_header=True)
        table.add_column("Priority")
        table.add_column("Headline")
        table.add_column("Action")
        for item in section.items:
            table.add_row(
                item.priority.value,
                item.headline,
                item.recommended_action or "—",
            )
        console.print(table)

    if briefing.warnings:
        for warning in briefing.warnings:
            console.print(f"[yellow]⚠ {warning.source}: {warning.message}[/yellow]")
