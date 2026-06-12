#!/usr/bin/env python3
"""Bootstrap dev environment — fetch, classify, persist, serve.

One-shot script that:
1. Authenticates with Microsoft Graph (device code flow)
2. Fetches recent inbox messages
3. Classifies each message + tracks subscriptions
4. Persists results to the SQLite DB
5. Starts the dev server

Usage:
    poetry run python scripts/bootstrap_dev.py
    poetry run python scripts/bootstrap_dev.py --limit 200
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def _open_url(url: str) -> None:
    """Open a URL in the default browser."""
    subprocess.run(["open", url], check=False)  # macOS


def _copy_to_clipboard(text: str) -> None:
    """Copy text to macOS clipboard."""
    subprocess.run(["pbcopy"], input=text.encode(), check=True)


async def bootstrap(limit: int = 100, port: int = 8001) -> None:
    """Run the bootstrap pipeline."""
    from mysa_mail.config import get_settings
    from mysa_mail.storage.database import close_db, init_db, get_session
    from mysa_mail.storage.database import InboxIndex
    from mysa_mail.services.auth import get_auth_service, AuthService
    from mysa_mail.services.graph_client import GraphClient
    from mysa_mail.classifiers.orchestrator import ClassificationOrchestrator
    from mysa_mail.workflows.subscription_manager import SubscriptionManager

    settings = get_settings()

    # ── Step 1: Authenticate ────────────────────────────────────────────
    print("\n🔐 Step 1: Authenticating with Microsoft Graph...")
    auth = get_auth_service()

    if auth.is_authenticated():
        print("   ✅ Already authenticated (using cached token).")
    else:
        print("   No cached token — starting device code flow...")
        # We need to drive the device code flow ourselves so we can
        # open the browser + copy the code to clipboard.
        import msal

        if auth._app is None:
            auth._initialize_app()

        if not isinstance(auth._app, msal.PublicClientApplication):
            print("   ❌ Confidential client — can't do device code flow.")
            return

        flow = auth._app.initiate_device_flow(scopes=auth.scopes)
        if "error" in flow:
            print(f"   ❌ Device code flow failed: {flow.get('error')}")
            return

        device_code = flow.get("device_code", "")
        user_code = flow.get("user_code", "")
        verification_url = flow.get("verification_uri", "https://login.microsoft.com/device")

        # Copy code to clipboard + open browser
        _copy_to_clipboard(user_code)
        _open_url(verification_url)

        print(f"\n   📋 Code '{user_code}' copied to clipboard!")
        print(f"   🌐 Browser opened to {verification_url}")
        print(f"   👉 Paste the code and sign in.\n")

        # Poll for token completion (blocking call)
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as pool:
            result = await asyncio.get_event_loop().run_in_executor(
                pool, auth._app.acquire_token_by_device_flow, flow
            )

        if result is None or "error" in result:
            err = result.get("error_description", "unknown") if result else "no result"
            print(f"   ❌ Authentication failed: {err}")
            return

        if "access_token" not in result:
            print("   ❌ No access token in result.")
            return

        # Save the token cache
        auth._token_cache.save()
        print("   ✅ Authenticated!")

    # ── Step 2: Fetch inbox messages ───────────────────────────────────
    print(f"\n📬 Step 2: Fetching up to {limit} inbox messages from Graph...")
    async with GraphClient(auth) as graph:
        user_info = await graph.get_me()
        user_email = user_info.get("mail", user_info.get("userPrincipalName", "unknown"))
        print(f"   Logged in as: {user_info.get('displayName', 'Unknown')} ({user_email})")

        all_messages = []
        page_size = 100
        for offset in range(0, limit, page_size):
            batch_size = min(page_size, limit - offset)
            msgs = await graph.get_inbox_messages(
                limit=batch_size,
                skip=offset,
                include_body=False,
                include_headers=True,
            )
            all_messages.extend(msgs)
            print(f"   Fetched {len(all_messages)} messages so far...")
            if len(msgs) < batch_size:
                break  # No more messages

    print(f"   ✅ Fetched {len(all_messages)} messages total.")

    if not all_messages:
        print("   ⚠️  No messages found. Your inbox might be empty.")
        print("   Starting server anyway...\n")
        await _start_server(port)
        return

    # ── Step 3: Classify + persist ─────────────────────────────────────
    print(f"\n🏷️  Step 3: Classifying {len(all_messages)} messages...")
    await init_db()

    orchestrator = ClassificationOrchestrator()
    sub_manager = SubscriptionManager()
    classified = 0
    indexed = 0

    async with get_session() as session:
        for i, msg in enumerate(all_messages, 1):
            # Classify
            result = await orchestrator.classify(msg)

            # Persist to inbox_index
            existing = await session.get(InboxIndex, msg.id)
            if existing:
                continue  # Skip already-processed messages

            record = InboxIndex(
                id=str(uuid.uuid4()),
                message_id=msg.id,
                conversation_id=msg.conversation_id,
                subject=msg.subject or "(no subject)",
                sender_email=msg.from_address.email if msg.from_address else "unknown",
                sender_domain=msg.from_address.domain if msg.from_address else "unknown",
                storage_bucket=result.storage_bucket.value,
                action_buckets=json.dumps([b.value for b in result.action_buckets]),
                reason_codes=json.dumps([r.value for r in result.reason_codes]),
                confidence=result.confidence,
                requires_approval=result.requires_approval,
                processed_at=datetime.now(UTC),
                received_at=msg.received_at,
                is_read=msg.is_read,
                extra_data=json.dumps({
                    "sender_name": msg.from_address.name if msg.from_address else None,
                    "list_unsubscribe": msg.list_unsubscribe,
                    "list_id": msg.list_id,
                }),
            )
            session.add(record)
            classified += 1

            # Track subscription
            if msg.from_address:
                try:
                    await sub_manager.track_subscription(msg, result.signals)
                    indexed += 1
                except Exception:
                    pass  # Best-effort

            if i % 10 == 0:
                print(f"   Processed {i}/{len(all_messages)} ({classified} new classifications)")

        await session.commit()

    print(f"   ✅ Classified {classified} messages, tracked {indexed} subscriptions.")

    # ── Step 4: Summary ────────────────────────────────────────────────
    print(f"\n📊 Summary:")
    print(f"   Messages fetched:   {len(all_messages)}")
    print(f"   New classifications: {classified}")
    print(f"   Subscriptions tracked: {indexed}")
    print(f"   Database: {settings.database_url}")

    await close_db()

    # ── Step 5: Start dev server ───────────────────────────────────────
    await _start_server(port)


async def _start_server(port: int) -> None:
    """Start the uvicorn dev server."""
    import uvicorn

    print(f"\n🚀 Starting dev server on http://localhost:{port}")
    print(f"   API docs:  http://localhost:{port}/docs")
    print(f"   Health:    http://localhost:{port}/health")
    print(f"   Engine:    http://localhost:{port}/api/v1/engine/status")
    print(f"\n   Press Ctrl+C to stop.\n")

    config = uvicorn.Config(
        "mysa_mail.main:app",
        host="0.0.0.0",
        port=port,
        log_level="info",
    )
    server = uvicorn.Server(config)
    await server.serve()


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap Mysa Mail dev environment")
    parser.add_argument(
        "--limit", type=int, default=100,
        help="Max inbox messages to fetch (default: 100)",
    )
    parser.add_argument(
        "--port", type=int, default=8001,
        help="Dev server port (default: 8001)",
    )
    args = parser.parse_args()

    asyncio.run(bootstrap(limit=args.limit, port=args.port))


if __name__ == "__main__":
    main()
