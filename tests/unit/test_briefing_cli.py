"""CLI tests for local briefing commands."""

from typer.testing import CliRunner

from mysa_mail.cli.commands import app

runner = CliRunner()


def test_briefing_status() -> None:
    """Status command exposes implemented/pending source info."""
    result = runner.invoke(app, ["briefing", "status"])

    assert result.exit_code == 0
    assert "Open-Meteo weather" in result.stdout
    assert "Pending sources" in result.stdout


def test_briefing_print_sample() -> None:
    """Sample preview works without network access."""
    result = runner.invoke(app, ["briefing", "print", "--sample", "--slot", "morning"])

    assert result.exit_code == 0
    assert "Morning Briefing" in result.stdout
    assert "Briefing engine is alive" in result.stdout


def test_briefing_generate_sample(tmp_path) -> None:
    """Sample generation writes Current.html and archive."""
    result = runner.invoke(
        app,
        [
            "briefing",
            "generate",
            "--sample",
            "--slot",
            "morning",
            "--date",
            "2026-04-30",
            "--output",
            str(tmp_path),
            "--keep",
            "3",
        ],
    )

    assert result.exit_code == 0
    assert "Briefing Exported" in result.stdout
    assert (tmp_path / "Current.html").exists()
    archives = [p for p in tmp_path.glob("morning-*.html")]
    assert len(archives) == 1
    assert "Briefing engine is alive" in (tmp_path / "Current.html").read_text(encoding="utf-8")
