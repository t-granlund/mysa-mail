#!/usr/bin/env python3
"""Azure AD App Registration Setup Script.

This script guides you through setting up an Azure AD application
for Mysa Mail to access Microsoft 365 email.

Usage:
    python scripts/setup_azure_app.py

    Or via CLI:
    mysa-mail setup
"""

import os
import re
import sys
from pathlib import Path

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def print_header(title: str) -> None:
    """Print a formatted header."""
    print()
    print("=" * 70)
    print(f"  {title}")
    print("=" * 70)
    print()


def print_step(number: int, title: str) -> None:
    """Print a step header."""
    print()
    print(f"📌 Step {number}: {title}")
    print("-" * 50)


def validate_uuid(value: str) -> bool:
    """Validate a UUID string."""
    pattern = r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$'
    return bool(re.match(pattern, value))


def print_azure_instructions() -> None:
    """Print step-by-step Azure Portal instructions."""
    
    print_header("🔧 Azure AD App Registration Setup")
    
    print("""
    Mysa Mail needs an Azure AD application to access your Microsoft 365
    mailbox. This script will guide you through the setup process.

    You'll need:
    ✓ Access to Azure Portal (https://portal.azure.com)
    ✓ Global Admin or Application Administrator role
    ✓ About 10 minutes
    """)
    
    input("\n    Press Enter to continue...")
    
    # Step 1: Navigate to Azure AD
    print_step(1, "Navigate to Azure AD App Registrations")
    print("""
    1. Go to https://portal.azure.com
    2. Search for "App registrations" in the top search bar
    3. Click "App registrations" under Services
    4. Click "+ New registration" button
    """)
    input("    Press Enter when ready...")
    
    # Step 2: Create the app
    print_step(2, "Create the Application")
    print("""
    Fill in the registration form:
    
    ┌─────────────────────────────────────────────────────────────┐
    │ Name:                    Mysa Mail                          │
    │                                                             │
    │ Supported account types: Accounts in this organizational   │
    │                          directory only (Single tenant)    │
    │                                                             │
    │ Redirect URI:            (Leave blank for now)             │
    └─────────────────────────────────────────────────────────────┘
    
    Click "Register" button.
    """)
    input("    Press Enter when the app is created...")
    
    # Step 3: Copy IDs
    print_step(3, "Copy Application IDs")
    print("""
    After registration, you'll see the Overview page.
    Copy these two values (you'll need them in a moment):
    
    ┌─────────────────────────────────────────────────────────────┐
    │ Application (client) ID:   xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxx │
    │ Directory (tenant) ID:     xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxx │
    └─────────────────────────────────────────────────────────────┘
    """)
    input("    Press Enter when you've copied both IDs...")
    
    # Step 4: Configure permissions
    print_step(4, "Configure API Permissions")
    print("""
    1. In the left sidebar, click "API permissions"
    2. Click "+ Add a permission"
    3. Select "Microsoft Graph"
    4. Select "Delegated permissions"
    5. Search for and ADD each of these permissions:
    
    ┌─────────────────────────────────────────────────────────────┐
    │  ✓ Mail.Read           - Read user mail                    │
    │  ✓ Mail.ReadWrite      - Read and write user mail          │
    │  ✓ User.Read           - Sign in and read user profile     │
    │  ✓ offline_access      - Maintain access (for token refresh)│
    └─────────────────────────────────────────────────────────────┘
    
    6. Click "Add permissions" button
    """)
    input("    Press Enter when permissions are added...")
    
    # Step 5: Grant admin consent
    print_step(5, "Grant Admin Consent")
    print("""
    As a Global Admin, you can grant consent for the organization:
    
    1. On the "API permissions" page, you'll see your permissions listed
    2. Click "Grant admin consent for [Your Org Name]"
    3. Click "Yes" to confirm
    
    You should see green checkmarks (✓) next to each permission
    indicating "Granted for [Your Org]"
    """)
    input("    Press Enter when consent is granted...")
    
    # Step 6: Enable public client
    print_step(6, "Enable Public Client (for Device Code Flow)")
    print("""
    To use device code authentication (browser login):
    
    1. In the left sidebar, click "Authentication"
    2. Scroll down to "Advanced settings"
    3. Find "Allow public client flows"
    4. Set it to "Yes"
    5. Click "Save" at the top
    
    ┌─────────────────────────────────────────────────────────────┐
    │ Allow public client flows:  [Yes]                          │
    └─────────────────────────────────────────────────────────────┘
    """)
    input("    Press Enter when saved...")
    
    print()
    print("✅ Azure AD App Registration Complete!")
    print()


def prompt_for_credentials() -> tuple[str, str]:
    """Prompt user for Azure AD credentials."""
    
    print_header("📝 Enter Your Application Details")
    
    print("    Now enter the IDs you copied from Azure Portal:\n")
    
    # Tenant ID
    while True:
        tenant_id = input("    Directory (tenant) ID: ").strip()
        if validate_uuid(tenant_id):
            break
        print("    ❌ Invalid format. Should be: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx")
    
    # Client ID
    while True:
        client_id = input("    Application (client) ID: ").strip()
        if validate_uuid(client_id):
            break
        print("    ❌ Invalid format. Should be: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx")
    
    return tenant_id, client_id


def create_env_file(tenant_id: str, client_id: str, env_path: Path) -> None:
    """Create or update the .env file."""
    
    env_content = f"""# Mysa Mail Configuration
# Generated by setup script
# For your organization's tenant

# =============================================================================
# Azure AD / Microsoft Graph Configuration
# =============================================================================

# Azure AD Application (client) ID
AZURE_CLIENT_ID={client_id}

# Azure AD Directory (tenant) ID  
AZURE_TENANT_ID={tenant_id}

# Azure AD Client Secret - Leave empty for device code flow (browser auth)
AZURE_CLIENT_SECRET=

# Microsoft Graph API Scopes
GRAPH_SCOPES=Mail.Read,Mail.ReadWrite,User.Read,offline_access

# =============================================================================
# Database Configuration
# =============================================================================

# SQLite (default for development)
DATABASE_URL=sqlite+aiosqlite:///./mysa_mail.db

# =============================================================================
# Application Settings
# =============================================================================

# Logging level
LOG_LEVEL=INFO

# API Configuration
API_HOST=127.0.0.1
API_PORT=8000
API_RELOAD=false

# CORS Origins
CORS_ORIGINS=http://localhost:3000,http://localhost:5173

# =============================================================================
# Feature Flags
# =============================================================================

REQUIRE_APPROVAL=true
AUDIT_LOGGING=true
BATCH_SIZE=50
"""
    
    # Backup existing .env if present
    if env_path.exists():
        backup_path = env_path.with_suffix('.env.backup')
        env_path.rename(backup_path)
        print(f"\n    📦 Backed up existing .env to {backup_path.name}")
    
    env_path.write_text(env_content)
    print(f"\n    ✅ Created {env_path}")


def test_configuration() -> bool:
    """Test the configuration by attempting device code auth."""
    
    print_header("🧪 Testing Configuration")
    
    print("    Attempting to authenticate with Microsoft...\n")
    
    try:
        # Import after .env is created
        from dotenv import load_dotenv
        load_dotenv(override=True)
        
        from mysa_mail.config import get_settings
        from mysa_mail.services.auth import get_auth_service
        import asyncio
        
        settings = get_settings()
        print(f"    Tenant ID: {settings.azure_tenant_id}")
        print(f"    Client ID: {settings.azure_client_id}")
        print()
        
        auth = get_auth_service()
        
        async def do_auth():
            token = await auth.get_access_token()
            return token is not None
        
        success = asyncio.run(do_auth())
        
        if success:
            print("\n    ✅ Authentication successful!")
            
            # Try to get user info
            async def get_user():
                from mysa_mail.services.graph_client import GraphClient
                async with GraphClient(auth) as client:
                    return await client.get_me()
            
            user = asyncio.run(get_user())
            print(f"\n    👤 Logged in as: {user.get('displayName', 'Unknown')}")
            print(f"    📧 Email: {user.get('mail', user.get('userPrincipalName', 'Unknown'))}")
            return True
        else:
            print("\n    ❌ Authentication failed")
            return False
            
    except ImportError as e:
        print(f"\n    ⚠️  Missing dependencies: {e}")
        print("    Run 'poetry install' or 'pip install msal httpx' first")
        return False
    except Exception as e:
        print(f"\n    ❌ Error: {e}")
        return False


def main() -> int:
    """Main setup flow."""
    
    print()
    print("╔═══════════════════════════════════════════════════════════════════╗")
    print("║                                                                   ║")
    print("║   🧘 Mysa Mail - Azure AD Setup                                    ║")
    print("║                                                                   ║")
    print("║   This wizard will help you configure Mysa Mail to access         ║")
    print("║   your Microsoft 365 mailbox.                                    ║")
    print("║                                                                   ║")
    print("╚═══════════════════════════════════════════════════════════════════╝")
    
    # Check if already configured
    project_root = Path(__file__).parent.parent
    env_path = project_root / ".env"
    
    if env_path.exists():
        print("\n    ⚠️  A .env file already exists.")
        response = input("    Do you want to reconfigure? (y/N): ").strip().lower()
        if response != 'y':
            print("\n    Using existing configuration.")
            if input("    Test the connection? (Y/n): ").strip().lower() != 'n':
                test_configuration()
            return 0
    
    # Check if user needs Azure setup instructions
    print("\n    Do you already have an Azure AD app registered for Mysa Mail?")
    has_app = input("    (y/N): ").strip().lower() == 'y'
    
    if not has_app:
        print_azure_instructions()
    
    # Get credentials
    tenant_id, client_id = prompt_for_credentials()
    
    # Create .env file
    create_env_file(tenant_id, client_id, env_path)
    
    # Test configuration
    print("\n    Would you like to test the configuration now?")
    if input("    This will open a browser for authentication. (Y/n): ").strip().lower() != 'n':
        success = test_configuration()
        if success:
            print_header("🎉 Setup Complete!")
            print("""
    Mysa Mail is now configured and ready to use! Find your calm in the chaos.
    
    Quick start:
    
        # Initialize the database
        mysa-mail db init
        
        # Get your daily email brief
        mysa-mail brief
        
        # Start the API server
        mysa-mail serve
        
        # View all commands
        mysa-mail --help
    """)
        else:
            print("\n    ⚠️  Configuration saved but authentication failed.")
            print("    Please check your Azure AD app settings and try again.")
            return 1
    else:
        print("\n    ✅ Configuration saved!")
        print("    Run 'mysa-mail auth login' when ready to authenticate.")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
