"""Account Management API endpoints.

Provides endpoints for managing multiple email accounts:
- List connected accounts
- Add new accounts (Microsoft, Google, Apple)
- Remove accounts
- Set default account
- Get OAuth URLs for account linking
"""

import os
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from mysa_mail.providers import (
    ProviderType,
    ProviderManager,
    get_provider_manager,
)
from mysa_mail.security.audit import AuditEventType, get_audit_logger
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/accounts")


async def _emit_auth_audit_safe(
    event_type: AuditEventType,
    *,
    account_id: str,
    provider: str,
    user_email: str | None = None,
    endpoint: str,
    method: str = "POST",
) -> None:
    """Non-blocking audit emission for auth lifecycle events.

    Mirror of the helper in messages.py / drafts.py for the auth surface.
    Per `release-gate-arbiter` caveat C-3: every `add_*_account` and
    `remove_account` route MUST emit. AUTH_LOGIN on add, AUTH_LOGOUT on
    remove. Failure is non-blocking — the auth operation already
    succeeded; an audit-log hiccup must not roll it back.
    """
    try:
        audit = get_audit_logger()
        await audit.log_event(
            event_type,
            resource_type="account",
            resource_id=account_id,
            user_email=user_email,
            action="added" if event_type == AuditEventType.AUTH_LOGIN else "removed",
            details={"provider": provider},
            endpoint=endpoint,
            method=method,
        )
    except Exception as e:
        logger.warning(
            "Audit emission failed (non-blocking)",
            event_type=str(event_type),
            account_id=account_id,
            error=str(e),
        )


# =============================================================================
# Request/Response Models
# =============================================================================


class AccountInfo(BaseModel):
    """Information about a connected account."""
    
    id: str
    email: str
    display_name: str | None = None
    provider_type: str
    is_default: bool = False


class ListAccountsResponse(BaseModel):
    """Response with list of accounts."""
    
    accounts: list[AccountInfo]
    default_account_id: str | None = None


class AddMicrosoftAccountRequest(BaseModel):
    """Request to add Microsoft account with tokens."""
    
    access_token: str
    refresh_token: str | None = None
    email: str | None = None  # Optional, will be fetched if not provided


class AddGoogleAccountRequest(BaseModel):
    """Request to add Google account with tokens."""
    
    access_token: str
    refresh_token: str | None = None
    email: str | None = None


class AddAppleAccountRequest(BaseModel):
    """Request to add Apple iCloud account."""
    
    email: str = Field(..., description="Apple ID email")
    app_password: str = Field(..., description="App-specific password")
    display_name: str | None = None


class OAuthUrlResponse(BaseModel):
    """OAuth URL for account linking."""
    
    auth_url: str
    state: str
    provider: str


class AccountResponse(BaseModel):
    """Generic account response."""
    
    success: bool
    account_id: str | None = None
    message: str = ""


# =============================================================================
# OAuth Configuration
# =============================================================================

# Microsoft OAuth
MS_CLIENT_ID = os.environ.get("MS_CLIENT_ID", "")
MS_REDIRECT_URI = os.environ.get("MS_REDIRECT_URI", "http://localhost:5173/auth/callback")
MS_AUTH_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
MS_SCOPES = [
    "offline_access",
    "User.Read",
    "Mail.Read",
    "Mail.Send",
    "Mail.ReadWrite",
    "Calendars.Read",
    "Calendars.ReadWrite",
]

# Google OAuth
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
GOOGLE_REDIRECT_URI = os.environ.get("GOOGLE_REDIRECT_URI", "http://localhost:5173/auth/google/callback")
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]


# =============================================================================
# Endpoints
# =============================================================================


@router.get("", response_model=ListAccountsResponse)
async def list_accounts() -> ListAccountsResponse:
    """
    List all connected email accounts.
    """
    manager = get_provider_manager()
    accounts = await manager.list_accounts()
    
    default_id = None
    account_list = []
    
    for acc in accounts:
        if acc.get("isDefault"):
            default_id = acc["id"]
        
        account_list.append(AccountInfo(
            id=acc["id"],
            email=acc["email"],
            display_name=acc.get("displayName"),
            provider_type=acc["providerType"],
            is_default=acc.get("isDefault", False),
        ))
    
    return ListAccountsResponse(
        accounts=account_list,
        default_account_id=default_id,
    )


@router.get("/oauth/microsoft")
async def get_microsoft_oauth_url(
    state: str = Query(default="", description="State for CSRF protection"),
) -> OAuthUrlResponse:
    """
    Get Microsoft OAuth URL for account linking.
    """
    if not MS_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Microsoft OAuth not configured. Set MS_CLIENT_ID environment variable.",
        )
    
    import uuid
    state = state or str(uuid.uuid4())
    
    params = {
        "client_id": MS_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": MS_REDIRECT_URI,
        "scope": " ".join(MS_SCOPES),
        "state": state,
        "response_mode": "query",
    }
    
    auth_url = f"{MS_AUTH_URL}?{urlencode(params)}"
    
    return OAuthUrlResponse(
        auth_url=auth_url,
        state=state,
        provider="microsoft",
    )


@router.get("/oauth/google")
async def get_google_oauth_url(
    state: str = Query(default="", description="State for CSRF protection"),
) -> OAuthUrlResponse:
    """
    Get Google OAuth URL for account linking.
    """
    if not GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth not configured. Set GOOGLE_CLIENT_ID environment variable.",
        )
    
    import uuid
    state = state or str(uuid.uuid4())
    
    params = {
        "client_id": GOOGLE_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": GOOGLE_REDIRECT_URI,
        "scope": " ".join(GOOGLE_SCOPES),
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    }
    
    auth_url = f"{GOOGLE_AUTH_URL}?{urlencode(params)}"
    
    return OAuthUrlResponse(
        auth_url=auth_url,
        state=state,
        provider="google",
    )


@router.post("/microsoft", response_model=AccountResponse)
async def add_microsoft_account(
    request: AddMicrosoftAccountRequest,
) -> AccountResponse:
    """
    Add a Microsoft 365 account using OAuth tokens.
    
    The access token should be obtained through the OAuth flow.
    """
    manager = get_provider_manager()
    
    try:
        # If email not provided, we'll get it during authentication
        email = request.email or "pending@microsoft.com"
        
        account_id = await manager.register_account(
            provider_type=ProviderType.MICROSOFT,
            email=email,
            access_token=request.access_token,
            refresh_token=request.refresh_token,
        )
        
        # Verify the account works by getting the provider
        provider = await manager.get_provider(account_id)
        actual_email = provider.config.email_address
        
        logger.info("Added Microsoft account", email=actual_email)
        await _emit_auth_audit_safe(
            AuditEventType.AUTH_LOGIN,
            account_id=account_id,
            provider="microsoft",
            user_email=actual_email,
            endpoint="/accounts/microsoft",
        )
        
        return AccountResponse(
            success=True,
            account_id=account_id,
            message=f"Successfully added Microsoft account: {actual_email}",
        )
        
    except Exception as e:
        logger.error("Failed to add Microsoft account", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add account: {e}",
        )


@router.post("/google", response_model=AccountResponse)
async def add_google_account(
    request: AddGoogleAccountRequest,
) -> AccountResponse:
    """
    Add a Google Gmail account using OAuth tokens.
    
    The access token should be obtained through the OAuth flow.
    """
    manager = get_provider_manager()
    
    try:
        email = request.email or "pending@gmail.com"
        
        account_id = await manager.register_account(
            provider_type=ProviderType.GOOGLE,
            email=email,
            access_token=request.access_token,
            refresh_token=request.refresh_token,
        )
        
        # Verify the account works
        provider = await manager.get_provider(account_id)
        actual_email = provider.config.email_address
        
        logger.info("Added Google account", email=actual_email)
        await _emit_auth_audit_safe(
            AuditEventType.AUTH_LOGIN,
            account_id=account_id,
            provider="google",
            user_email=actual_email,
            endpoint="/accounts/google",
        )
        
        return AccountResponse(
            success=True,
            account_id=account_id,
            message=f"Successfully added Google account: {actual_email}",
        )
        
    except Exception as e:
        logger.error("Failed to add Google account", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add account: {e}",
        )


@router.post("/apple", response_model=AccountResponse)
async def add_apple_account(
    request: AddAppleAccountRequest,
) -> AccountResponse:
    """
    Add an Apple iCloud account.
    
    Requires an app-specific password from https://appleid.apple.com
    
    Note: Apple uses IMAP for email and CalDAV for calendar.
    No OAuth is available for iCloud.
    """
    manager = get_provider_manager()
    
    try:
        account_id = await manager.register_account(
            provider_type=ProviderType.APPLE,
            email=request.email,
            display_name=request.display_name,
            username=request.email,
            password=request.app_password,
        )
        
        # Verify the account works
        provider = await manager.get_provider(account_id)
        
        logger.info("Added Apple iCloud account", email=request.email)
        await _emit_auth_audit_safe(
            AuditEventType.AUTH_LOGIN,
            account_id=account_id,
            provider="apple",
            user_email=request.email,
            endpoint="/accounts/apple",
        )
        
        return AccountResponse(
            success=True,
            account_id=account_id,
            message=f"Successfully added iCloud account: {request.email}",
        )
        
    except Exception as e:
        logger.error("Failed to add Apple account", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to add account: {e}",
        )


@router.delete("/{account_id}", response_model=AccountResponse)
async def remove_account(account_id: str) -> AccountResponse:
    """
    Remove a connected account.
    
    Warning: This will permanently disconnect the account.
    """
    manager = get_provider_manager()
    
    try:
        # Verify account exists
        accounts = await manager.list_accounts()
        account = next((a for a in accounts if a["id"] == account_id), None)
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Account not found: {account_id}",
            )
        
        await manager.remove_account(account_id)
        
        logger.info("Removed account", account_id=account_id, email=account["email"])
        # NOTE: manager.list_accounts ships the provider under key "providerType"
        # (matching the API response schema), NOT "provider". Reading the wrong
        # key was the round-3 C-R3-3 finding — silently emitted provider="unknown"
        # for every logout. We check both keys defensively so a future schema
        # change can't re-introduce the bug.
        provider_label = (
            account.get("providerType")
            or account.get("provider")
            or "unknown"
        )
        await _emit_auth_audit_safe(
            AuditEventType.AUTH_LOGOUT,
            account_id=account_id,
            provider=str(provider_label),
            user_email=account.get("email"),
            endpoint="/accounts/{account_id}",
            method="DELETE",
        )
        
        return AccountResponse(
            success=True,
            account_id=account_id,
            message=f"Successfully removed account: {account['email']}",
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to remove account", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove account: {e}",
        )


@router.post("/{account_id}/default", response_model=AccountResponse)
async def set_default_account(account_id: str) -> AccountResponse:
    """
    Set an account as the default.
    
    The default account is used when no account is specified.
    """
    manager = get_provider_manager()
    
    try:
        # Verify account exists
        accounts = await manager.list_accounts()
        account = next((a for a in accounts if a["id"] == account_id), None)
        
        if not account:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Account not found: {account_id}",
            )
        
        await manager.set_default_account(account_id)
        
        logger.info("Set default account", account_id=account_id, email=account["email"])
        
        return AccountResponse(
            success=True,
            account_id=account_id,
            message=f"Set {account['email']} as default account",
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to set default account", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to set default account: {e}",
        )


@router.get("/{account_id}/verify", response_model=AccountResponse)
async def verify_account(account_id: str) -> AccountResponse:
    """
    Verify an account is still connected and working.
    
    Attempts to authenticate and fetch basic info.
    """
    manager = get_provider_manager()
    
    try:
        provider = await manager.get_provider(account_id)
        is_auth = await provider.is_authenticated()
        
        if not is_auth:
            # Try to re-authenticate
            is_auth = await provider.refresh_auth()
        
        if is_auth:
            return AccountResponse(
                success=True,
                account_id=account_id,
                message=f"Account is connected and working: {provider.config.email_address}",
            )
        else:
            return AccountResponse(
                success=False,
                account_id=account_id,
                message="Account authentication failed. Please re-authenticate.",
            )
        
    except Exception as e:
        logger.error("Account verification failed", error=str(e))
        return AccountResponse(
            success=False,
            account_id=account_id,
            message=f"Account verification failed: {e}",
        )


@router.get("/unified/inbox")
async def get_unified_inbox(
    limit: int = Query(default=50, le=100, description="Max messages to return"),
) -> dict[str, Any]:
    """
    Get unified inbox from all connected accounts.
    
    Messages are sorted by date, newest first.
    """
    manager = get_provider_manager()
    
    try:
        messages = await manager.get_unified_inbox(limit_per_account=limit // 3 + 1)
        
        return {
            "messages": [m.model_dump() for m in messages[:limit]],
            "total": len(messages),
        }
        
    except Exception as e:
        logger.error("Failed to get unified inbox", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get unified inbox: {e}",
        )


@router.get("/unified/search")
async def unified_search(
    q: str = Query(..., description="Search query"),
    limit: int = Query(default=50, le=100),
) -> dict[str, Any]:
    """
    Search across all connected accounts.
    """
    manager = get_provider_manager()
    
    try:
        messages = await manager.search_all(q, limit_per_account=limit // 3 + 1)
        
        return {
            "query": q,
            "messages": [m.model_dump() for m in messages[:limit]],
            "total": len(messages),
        }
        
    except Exception as e:
        logger.error("Unified search failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {e}",
        )
