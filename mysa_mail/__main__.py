"""Entry point for running Mysa Mail as a module.

This allows running the CLI via:
    python -m mysa_mail

Or the specific commands:
    python -m mysa_mail serve
    python -m mysa_mail brief
    python -m mysa_mail auth login
"""

from mysa_mail.cli.commands import app

if __name__ == "__main__":
    app()
