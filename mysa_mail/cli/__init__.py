"""Command-line interface for Mysa Mail.

This package provides the Typer-based CLI for interacting with
Mysa Mail from the terminal.

Modules:
    commands: Main CLI commands and subcommands
"""

from mysa_mail.cli.commands import app

__all__ = ["app"]
