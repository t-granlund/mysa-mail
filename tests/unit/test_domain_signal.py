"""Tests for domain signal detection.

Tests the DomainSignal class which routes emails based on sender domain.
"""

import pytest

from mysa_mail.classifiers.signals.domain import DomainSignal
from mysa_mail.models.email import EmailAddress, EmailMessage


@pytest.fixture
def domain_signal() -> DomainSignal:
    """Create a DomainSignal instance."""
    return DomainSignal()


class TestDomainSignal:
    """Test domain-based email routing."""

    @pytest.mark.unit
    async def test_signal_name(self, domain_signal: DomainSignal) -> None:
        """Test signal has correct name."""
        assert domain_signal.name == "domain"

    @pytest.mark.unit
    async def test_work_primary_domain_detection(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test Work Primary domain is correctly identified."""
        email = email_factory.create(
            sender_email="john@primary.example.com",
            subject="Q4 Report",
        )

        signals = await domain_signal.detect(email)

        assert len(signals) >= 1
        # Should route to WORK_PRIMARY bucket
        htt_signal = next(
            (s for s in signals if "primary" in s.pattern.lower()),
            None,
        )
        assert htt_signal is not None
        assert htt_signal.confidence >= 0.9

    @pytest.mark.unit
    async def test_work_brand_a_domain_detection(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test Work Brand A domain variants are detected."""
        test_domains = [
            "info@branda-modern.example.com",
            "support@branda-bar.example.com",
            "manager@branda.example.com",
        ]

        for sender in test_domains:
            email = email_factory.create(sender_email=sender)
            signals = await domain_signal.detect(email)

            # Should detect work_brand_a domain
            assert len(signals) >= 1, f"Failed for {sender}"

    @pytest.mark.unit
    async def test_work_brand_b_domain_detection(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test Work Brand B domain detection."""
        email = email_factory.create(
            sender_email="franchise@brandb.example.com",
            subject="Franchise Update",
        )

        signals = await domain_signal.detect(email)

        assert len(signals) >= 1
        lash_signal = next(
            (s for s in signals if "brandb" in s.pattern.lower()),
            None,
        )
        assert lash_signal is not None

    @pytest.mark.unit
    async def test_work_brand_c_domain_detection(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test Work Brand C domain detection."""
        email = email_factory.create(
            sender_email="info@brandc-cuts.example.com",
            subject="Store Update",
        )

        signals = await domain_signal.detect(email)

        assert len(signals) >= 1

    @pytest.mark.unit
    async def test_unknown_domain_no_match(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test that unknown domains don't match business routes."""
        email = email_factory.create(
            sender_email="random@unknowndomain.com",
            subject="Random Email",
        )

        signals = await domain_signal.detect(email)

        # Should have no business domain matches
        business_signals = [
            s for s in signals
            if any(x in s.pattern.lower() for x in ["primary", "branda", "brandb", "brandc"])
        ]
        assert len(business_signals) == 0

    @pytest.mark.unit
    async def test_subdomain_handling(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test that subdomains are correctly handled."""
        email = email_factory.create(
            sender_email="support@mail.primary.example.com",
            subject="Support Ticket",
        )

        signals = await domain_signal.detect(email)

        # Should still match primary work domain
        assert len(signals) >= 1

    @pytest.mark.unit
    async def test_case_insensitive_matching(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test that domain matching is case insensitive."""
        email = email_factory.create(
            sender_email="JOHN@PRIMARY.EXAMPLE.COM",
            subject="Test",
        )

        signals = await domain_signal.detect(email)

        assert len(signals) >= 1

    @pytest.mark.unit
    async def test_no_sender_address(
        self,
        domain_signal: DomainSignal,
    ) -> None:
        """Test handling of email without sender address."""
        email = EmailMessage(
            id="test123",
            subject="No Sender",
            from_address=None,
            body_preview="Test",
        )

        signals = await domain_signal.detect(email)

        # Should return empty list, not error
        assert signals == []

    @pytest.mark.unit
    async def test_signal_metadata_contains_bucket(
        self,
        domain_signal: DomainSignal,
        email_factory: "EmailFactory",
    ) -> None:
        """Test that signal metadata contains bucket information."""
        email = email_factory.create(
            sender_email="info@primary.example.com",
        )

        signals = await domain_signal.detect(email)

        assert len(signals) >= 1
        signal = signals[0]
        assert "bucket" in signal.metadata
        assert signal.metadata["bucket"] is not None


class TestDomainSignalEdgeCases:
    """Edge case tests for domain signal."""

    @pytest.mark.unit
    async def test_empty_email_address(
        self,
        domain_signal: DomainSignal,
    ) -> None:
        """Test handling of empty email address."""
        email = EmailMessage(
            id="test123",
            subject="Test",
            from_address=EmailAddress(email="", name="Test"),
            body_preview="Test",
        )

        signals = await domain_signal.detect(email)
        assert signals == []

    @pytest.mark.unit
    async def test_malformed_email_address(
        self,
        domain_signal: DomainSignal,
    ) -> None:
        """Test handling of malformed email address."""
        email = EmailMessage(
            id="test123",
            subject="Test",
            from_address=EmailAddress(email="notanemail", name="Test"),
            body_preview="Test",
        )

        # Should not crash
        signals = await domain_signal.detect(email)
        assert isinstance(signals, list)

    @pytest.mark.unit
    async def test_multiple_at_symbols(
        self,
        domain_signal: DomainSignal,
    ) -> None:
        """Test handling of email with multiple @ symbols."""
        email = EmailMessage(
            id="test123",
            subject="Test",
            from_address=EmailAddress(email="user@sub@domain.com", name="Test"),
            body_preview="Test",
        )

        # Should not crash
        signals = await domain_signal.detect(email)
        assert isinstance(signals, list)
