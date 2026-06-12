"""Legacy mail-remediation data ingestion.

Per ``HONKER_ARCHITECTURE_IMPL.md`` §5, this package reads the structured
outputs of the ``~/mail-remediation/`` workspace and lands them as
``legacy_*`` tables in ``mysa_mail.db``. Source-of-truth manifest of which
files are first-class targets lives at ``~/mail-remediation/INGESTION_TARGETS.md``.

Public surface::

    from mysa_mail.legacy import ingest_all, LEGACY_TARGETS, IngestResult

CLI entry point::

    mysa-mail legacy ingest --source ~/mail-remediation [--dry-run]

The ingestion is idempotent: re-running with the same source files is a
no-op. The file's SHA-256 is stored in ``legacy_ingest_runs`` and a second
ingest checks that hash before doing any work.
"""

from mysa_mail.legacy.ingest import (
    LEGACY_TARGETS,
    IngestResult,
    IngestTarget,
    ingest_all,
    ingest_target,
)
from mysa_mail.legacy.schemas import (
    LegacyFolderLayout,
    LegacyIngestRun,
    LegacyOutlookRule,
    LegacyPersonalSubscription,
    LegacyRuleProposal,
    LegacySubscriptionAudit,
)

__all__ = [
    # ingest
    "LEGACY_TARGETS",
    "IngestResult",
    "IngestTarget",
    "ingest_all",
    "ingest_target",
    # schemas
    "LegacyFolderLayout",
    "LegacyIngestRun",
    "LegacyOutlookRule",
    "LegacyPersonalSubscription",
    "LegacyRuleProposal",
    "LegacySubscriptionAudit",
]
