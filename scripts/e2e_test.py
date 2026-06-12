#!/usr/bin/env python3
"""End-to-end test script for Mysa Mail.

This script tests the complete email classification pipeline:
1. Authenticates using stored tokens (or device code if needed)
2. Fetches real emails from your inbox
3. Runs classification on each email
4. Reports detailed results

Usage:
    python scripts/e2e_test.py
    python scripts/e2e_test.py --limit 20
    python scripts/e2e_test.py --verbose
"""

import argparse
import asyncio
import os
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment
from dotenv import load_dotenv
load_dotenv()


def print_header(title: str) -> None:
    """Print a formatted header."""
    print()
    print("=" * 70)
    print(f"  {title}")
    print("=" * 70)
    print()


def print_section(title: str) -> None:
    """Print a section header."""
    print()
    print(f"── {title} " + "─" * (60 - len(title)))
    print()


class E2ETestRunner:
    """End-to-end test runner for Mysa Mail."""
    
    def __init__(self, limit: int = 10, verbose: bool = False):
        self.limit = limit
        self.verbose = verbose
        self.results: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self.start_time: datetime | None = None
        self.end_time: datetime | None = None
    
    async def run(self) -> bool:
        """Run the complete E2E test suite."""
        self.start_time = datetime.now(UTC)
        
        print_header("🧪 Mysa Mail End-to-End Test")
        print(f"    Started: {self.start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        print(f"    Limit: {self.limit} emails")
        print(f"    Verbose: {self.verbose}")
        
        # Step 1: Verify configuration
        print_section("Step 1: Verify Configuration")
        if not await self._verify_config():
            return False
        
        # Step 2: Authenticate
        print_section("Step 2: Authenticate")
        auth = await self._authenticate()
        if not auth:
            return False
        
        # Step 3: Fetch emails
        print_section("Step 3: Fetch Emails")
        messages = await self._fetch_emails(auth)
        if not messages:
            return False
        
        # Step 4: Run classification
        print_section("Step 4: Run Classification")
        await self._classify_emails(messages)
        
        # Step 5: Generate report
        print_section("Step 5: Results")
        self._generate_report()
        
        self.end_time = datetime.now(UTC)
        duration = (self.end_time - self.start_time).total_seconds()
        
        print_section("Summary")
        print(f"    ✅ Completed in {duration:.2f} seconds")
        print(f"    📧 Emails processed: {len(self.results)}")
        print(f"    ❌ Errors: {len(self.errors)}")
        
        return len(self.errors) == 0
    
    async def _verify_config(self) -> bool:
        """Verify configuration is valid."""
        try:
            from mysa_mail.config import get_settings
            
            settings = get_settings()
            
            print(f"    ✅ Tenant ID: {settings.azure_tenant_id[:8]}...")
            print(f"    ✅ Client ID: {settings.azure_client_id[:8]}...")
            print(f"    ✅ Database: {settings.database_url}")
            print(f"    ✅ Scopes: {settings.graph_scopes}")
            
            return True
            
        except Exception as e:
            print(f"    ❌ Configuration error: {e}")
            self.errors.append(f"Config: {e}")
            return False
    
    async def _authenticate(self) -> Any:
        """Authenticate with Microsoft Graph."""
        try:
            from mysa_mail.services.auth import get_auth_service
            
            auth = get_auth_service()
            
            # Check if already authenticated
            if auth.is_authenticated():
                print("    ✅ Using cached authentication")
                accounts = auth.get_accounts()
                if accounts:
                    print(f"    👤 Account: {accounts[0].get('username', 'Unknown')}")
            else:
                print("    🔐 Initiating device code authentication...")
                print("    (A browser window will open for login)")
                token = await auth.get_access_token()
                if not token:
                    print("    ❌ Authentication failed")
                    self.errors.append("Authentication failed")
                    return None
                print("    ✅ Authentication successful")
            
            # Get user info
            from mysa_mail.services.graph_client import GraphClient
            async with GraphClient(auth) as client:
                user = await client.get_me()
                print(f"    👤 Logged in as: {user.get('displayName', 'Unknown')}")
                print(f"    📧 Email: {user.get('mail', user.get('userPrincipalName', 'Unknown'))}")
            
            return auth
            
        except Exception as e:
            print(f"    ❌ Authentication error: {e}")
            self.errors.append(f"Auth: {e}")
            return None
    
    async def _fetch_emails(self, auth: Any) -> list[Any]:
        """Fetch emails from inbox."""
        try:
            from mysa_mail.services.graph_client import GraphClient
            
            async with GraphClient(auth) as client:
                # Get unread messages first
                print(f"    Fetching up to {self.limit} unread messages...")
                messages = await client.get_unread_messages(limit=self.limit)
                
                if not messages:
                    print("    📭 No unread messages found")
                    print("    Fetching recent inbox messages instead...")
                    messages = await client.get_inbox_messages(limit=self.limit)
                
                print(f"    ✅ Fetched {len(messages)} messages")
                
                if self.verbose:
                    print()
                    for i, msg in enumerate(messages[:5], 1):
                        subject = msg.subject[:50] if msg.subject else "(no subject)"
                        sender = msg.from_address.email if msg.from_address else "Unknown"
                        print(f"       {i}. {subject}")
                        print(f"          From: {sender}")
                    if len(messages) > 5:
                        print(f"       ... and {len(messages) - 5} more")
                
                return messages
                
        except Exception as e:
            print(f"    ❌ Fetch error: {e}")
            self.errors.append(f"Fetch: {e}")
            return []
    
    async def _classify_emails(self, messages: list[Any]) -> None:
        """Classify each email."""
        try:
            from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
            from mysa_mail.models.bucket import ActionBucket
            
            orchestrator = ClassificationOrchestrator()
            
            print(f"    Classifying {len(messages)} messages...")
            print()
            
            for i, msg in enumerate(messages, 1):
                try:
                    result = await orchestrator.classify(msg)
                    
                    self.results.append({
                        "message_id": msg.id,
                        "subject": msg.subject or "(no subject)",
                        "sender": msg.from_address.email if msg.from_address else "Unknown",
                        "sender_domain": msg.from_address.domain if msg.from_address else None,
                        "storage_bucket": result.storage_bucket.value,
                        "storage_bucket_display": result.storage_bucket.display_name,
                        "action_buckets": [ab.value for ab in result.action_buckets],
                        "confidence": result.confidence,
                        "requires_approval": result.requires_approval,
                        "reason_codes": [rc.value for rc in result.reason_codes],
                        "signal_count": len(result.signals),
                        "is_urgent": ActionBucket.URGENT in result.action_buckets,
                        "is_action_required": ActionBucket.ACTION_REQUIRED in result.action_buckets,
                    })
                    
                    # Progress indicator
                    if self.verbose:
                        icon = "🔥" if result.is_urgent else "🎯" if result.requires_action else "📧"
                        print(f"    {icon} [{i}/{len(messages)}] {msg.subject[:40]}...")
                        print(f"       → {result.storage_bucket.display_name} ({result.confidence:.0%})")
                    else:
                        # Simple progress
                        if i % 10 == 0 or i == len(messages):
                            print(f"    Processed {i}/{len(messages)}...")
                    
                except Exception as e:
                    print(f"    ⚠️  Error classifying message {i}: {e}")
                    self.errors.append(f"Classify {msg.id}: {e}")
            
            print(f"\n    ✅ Classified {len(self.results)} messages")
            
        except Exception as e:
            print(f"    ❌ Classification error: {e}")
            self.errors.append(f"Classification: {e}")
    
    def _generate_report(self) -> None:
        """Generate classification report."""
        if not self.results:
            print("    No results to report")
            return
        
        # Aggregate statistics
        bucket_counts: dict[str, int] = defaultdict(int)
        action_counts: dict[str, int] = defaultdict(int)
        domain_counts: dict[str, int] = defaultdict(int)
        total_confidence = 0.0
        urgent_count = 0
        action_required_count = 0
        needs_approval_count = 0
        low_confidence_count = 0
        
        for r in self.results:
            bucket_counts[r["storage_bucket_display"]] += 1
            total_confidence += r["confidence"]
            
            for ab in r["action_buckets"]:
                action_counts[ab] += 1
            
            if r["sender_domain"]:
                domain_counts[r["sender_domain"]] += 1
            
            if r["is_urgent"]:
                urgent_count += 1
            if r["is_action_required"]:
                action_required_count += 1
            if r["requires_approval"]:
                needs_approval_count += 1
            if r["confidence"] < 0.7:
                low_confidence_count += 1
        
        avg_confidence = total_confidence / len(self.results)
        
        # Print summary
        print("    📊 Classification Summary")
        print("    " + "-" * 40)
        print(f"    Total Emails:        {len(self.results)}")
        print(f"    Avg Confidence:      {avg_confidence:.1%}")
        print(f"    🔥 Urgent:           {urgent_count}")
        print(f"    🎯 Action Required:  {action_required_count}")
        print(f"    ⚠️  Needs Approval:  {needs_approval_count}")
        print(f"    ❓ Low Confidence:   {low_confidence_count}")
        print()
        
        # Bucket distribution
        print("    📂 Storage Bucket Distribution")
        print("    " + "-" * 40)
        for bucket, count in sorted(bucket_counts.items(), key=lambda x: -x[1]):
            pct = count / len(self.results) * 100
            bar = "█" * int(pct / 5)
            print(f"    {bucket:25} {count:3} ({pct:5.1f}%) {bar}")
        print()
        
        # Top domains
        print("    🌐 Top Sender Domains")
        print("    " + "-" * 40)
        for domain, count in sorted(domain_counts.items(), key=lambda x: -x[1])[:10]:
            print(f"    {domain:30} {count:3}")
        print()
        
        # Show items needing attention
        attention_items = [r for r in self.results if r["is_urgent"] or r["is_action_required"]]
        if attention_items:
            print("    ⚡ Items Needing Attention")
            print("    " + "-" * 40)
            for r in attention_items[:10]:
                icon = "🔥" if r["is_urgent"] else "🎯"
                print(f"    {icon} {r['subject'][:45]}")
                print(f"       From: {r['sender'][:40]}")
            if len(attention_items) > 10:
                print(f"       ... and {len(attention_items) - 10} more")
            print()
        
        # Show low confidence items
        low_conf = [r for r in self.results if r["confidence"] < 0.7]
        if low_conf and self.verbose:
            print("    ❓ Low Confidence Classifications")
            print("    " + "-" * 40)
            for r in low_conf[:5]:
                print(f"    • {r['subject'][:45]} ({r['confidence']:.0%})")
                print(f"      → {r['storage_bucket_display']}")
            print()


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Run end-to-end tests for Mysa Mail"
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=10,
        help="Maximum number of emails to process (default: 10)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show verbose output"
    )
    
    args = parser.parse_args()
    
    runner = E2ETestRunner(limit=args.limit, verbose=args.verbose)
    success = asyncio.run(runner.run())
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
