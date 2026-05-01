"""Static briefing export helpers.

Mirrors the useful News-Household behavior: write an archived HTML file and
update ``Current.html`` using atomic temp-file renames.
"""

from dataclasses import dataclass
from pathlib import Path

import aiofiles

from mysa_mail.briefing.models import Briefing
from mysa_mail.briefing.renderer import BriefingHtmlRenderer


@dataclass(frozen=True)
class BriefingExportResult:
    """Paths written by one static export."""

    archive_path: Path
    current_path: Path
    removed_archives: int = 0


class StaticBriefingExporter:
    """Write static HTML briefings to a local folder."""

    def __init__(
        self,
        output_dir: Path | str,
        *,
        renderer: BriefingHtmlRenderer | None = None,
    ) -> None:
        self.output_dir = Path(output_dir).expanduser()
        self.renderer = renderer or BriefingHtmlRenderer()

    async def export_current(
        self,
        briefing: Briefing,
        *,
        keep_count: int | None = None,
    ) -> BriefingExportResult:
        """Write archived briefing + ``Current.html`` atomically."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        html = self.renderer.render(briefing)
        archive_path = self.output_dir / archive_filename(briefing)
        current_path = self.output_dir / "Current.html"

        await atomic_write_text(archive_path, html)
        await atomic_write_text(current_path, html)
        removed = cleanup_old_briefings(self.output_dir, keep_count) if keep_count else 0
        return BriefingExportResult(
            archive_path=archive_path,
            current_path=current_path,
            removed_archives=removed,
        )


def archive_filename(briefing: Briefing) -> str:
    """Generate News-Household-style timestamped archive filename."""
    timestamp = briefing.generated_at.strftime("%Y-%m-%d-%H%M")
    return f"{briefing.slot.value}-{timestamp}.html"


async def atomic_write_text(path: Path, content: str) -> None:
    """Write text using a temp file and atomic rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".tmp")
    async with aiofiles.open(tmp_path, "w", encoding="utf-8") as file:
        await file.write(content)
    tmp_path.replace(path)


def cleanup_old_briefings(output_dir: Path, keep_count: int) -> int:
    """Remove old archived HTML files, keeping newest ``keep_count``.

    ``Current.html`` is never removed. Sorting by mtime mirrors News-Household's
    behavior and avoids depending on filename parsing.
    """
    if keep_count < 0:
        msg = "keep_count must be >= 0"
        raise ValueError(msg)

    entries = [
        p
        for p in output_dir.iterdir()
        if p.is_file() and p.suffix == ".html" and p.name != "Current.html"
    ]
    entries.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    removed = 0
    for path in entries[keep_count:]:
        path.unlink(missing_ok=True)
        removed += 1
    return removed
