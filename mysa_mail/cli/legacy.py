"""``mysa-mail legacy ingest`` — read ``~/mail-remediation/`` into legacy_* tables.

CLI surface for :mod:`mysa_mail.legacy.ingest`. See module docstring there
for the full design. This file is intentionally thin — Typer plumbing only.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from mysa_mail.legacy.ingest import LEGACY_TARGETS, IngestResult, ingest_all
from mysa_mail.storage.database import get_session, init_db

legacy_app = typer.Typer(
    name="legacy",
    help="Ingest legacy mail-remediation data into Mysa Mail's SQLite DB.",
    no_args_is_help=True,
)

console = Console()


_STATUS_STYLES: dict[str, str] = {
    "inserted": "green",
    "skipped_already_ingested": "cyan",
    "missing_file": "yellow",
    "dry_run": "magenta",
}


def _render_results(results: list[IngestResult], *, dry_run: bool) -> None:
    """Pretty-print the per-target outcomes to the console."""
    table = Table(
        title="Legacy Ingest Results" + (" (DRY RUN)" if dry_run else ""),
        show_lines=False,
    )
    table.add_column("Target", style="bold")
    table.add_column("Status")
    table.add_column("Rows", justify="right")
    table.add_column("SHA-256 (12)", style="dim")

    for r in results:
        style = _STATUS_STYLES.get(r.status, "white")
        table.add_row(
            r.target_name,
            f"[{style}]{r.status}[/{style}]",
            str(r.rows_inserted),
            (r.file_sha256[:12] if r.file_sha256 else "—"),
        )

    console.print(table)

    # Summary line
    total_inserted = sum(r.rows_inserted for r in results if r.status == "inserted")
    total_skipped = sum(1 for r in results if r.status == "skipped_already_ingested")
    total_missing = sum(1 for r in results if r.status == "missing_file")
    console.print(
        f"\nSummary: "
        f"[green]{total_inserted}[/green] rows inserted, "
        f"[cyan]{total_skipped}[/cyan] targets already ingested, "
        f"[yellow]{total_missing}[/yellow] missing files."
    )


@legacy_app.command("ingest")
def ingest_command(
    source: Path = typer.Option(
        Path.home() / "mail-remediation",
        "--source",
        "-s",
        help="Root directory of the mail-remediation workspace.",
        exists=True,
        file_okay=False,
        dir_okay=True,
        resolve_path=True,
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Read files and report row counts without writing.",
    ),
    list_targets: bool = typer.Option(
        False,
        "--list",
        help="List the registered ingestion targets and exit.",
    ),
) -> None:
    """Ingest legacy mail-remediation CSVs into the Mysa Mail DB.

    Idempotent: a second run with unchanged source files is a no-op.
    """
    if list_targets:
        table = Table(title="Registered Legacy Ingest Targets")
        table.add_column("Target")
        table.add_column("Source (relative)")
        table.add_column("Canonical (IMPL §5)")
        for target in LEGACY_TARGETS:
            table.add_row(
                target.name,
                target.relative_path,
                "✅" if target.required_in_impl_5 else "⏳ proposed",
            )
        console.print(table)
        raise typer.Exit(0)

    async def _run() -> list[IngestResult]:
        # init_db is idempotent and creates the legacy_* tables on first run.
        await init_db()
        async with get_session() as session:
            return await ingest_all(
                source_root=source,
                session=session,
                dry_run=dry_run,
            )

    console.print(
        f"[bold]Ingesting from:[/bold] {source}"
        + ("  [magenta](DRY RUN)[/magenta]" if dry_run else "")
    )
    results = asyncio.run(_run())
    _render_results(results, dry_run=dry_run)
