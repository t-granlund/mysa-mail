# Mysa Mail Quick Start Guide 🧘‍♀️📧

This guide will get you up and running with Mysa Mail in about 10 minutes. Find your calm in the chaos!

## Prerequisites

- Python 3.11+
- Poetry (recommended) or pip
- Azure AD access (Global Admin or App Administrator)
- Microsoft 365 mailbox

## Step 1: Install Dependencies

```bash
# Using Poetry (recommended)
poetry install

# Or using pip
pip install -e ".[dev]"
```

## Step 2: Run Setup Wizard

```bash
# Interactive setup - guides you through Azure AD configuration
poetry run mysa-mail setup

# Or run the setup script directly
python scripts/setup_azure_app.py
```

The setup wizard will:
1. Guide you through Azure AD app registration (if needed)
2. Prompt for your tenant ID and client ID
3. Create the `.env` configuration file
4. Test the connection via browser authentication

## Step 3: Initialize Database

```bash
poetry run mysa-mail db init
```

## Step 4: Test Classification

```bash
# Quick test with 10 emails
poetry run mysa-mail test

# Verbose test with more emails
poetry run mysa-mail test --limit 25 --verbose
```

## Step 5: Use Mysa Mail!

```bash
# Get your daily email brief
poetry run mysa-mail brief

# Classify specific messages
poetry run mysa-mail classify inbox

# Start the API server
poetry run mysa-mail serve

# Interactive triage
poetry run mysa-mail triage
```

---

## Azure AD App Registration (Manual)

If you prefer to set up the Azure AD app manually:

### 1. Create App Registration

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** → **App registrations**
3. Click **+ New registration**
4. Configure:
   - **Name**: `Mysa Mail`
   - **Supported account types**: `Accounts in this organizational directory only`
   - **Redirect URI**: Leave blank
5. Click **Register**

### 2. Copy Application IDs

From the app's **Overview** page, copy:
- **Application (client) ID** → `AZURE_CLIENT_ID`
- **Directory (tenant) ID** → `AZURE_TENANT_ID`

### 3. Configure API Permissions

1. Go to **API permissions** → **Add a permission**
2. Select **Microsoft Graph** → **Delegated permissions**
3. Add these permissions:

| Permission | Purpose |
|------------|--------|
| `Mail.Read` | Read email messages |
| `Mail.ReadWrite` | Organize and categorize emails |
| `User.Read` | Get user profile info |
| `offline_access` | Refresh tokens |

4. Click **Grant admin consent for [Your Org]**

### 4. Enable Public Client

1. Go to **Authentication**
2. Under **Advanced settings**
3. Set **Allow public client flows** to **Yes**
4. Click **Save**

### 5. Create .env File

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
AZURE_CLIENT_ID=your-client-id-here
AZURE_TENANT_ID=your-tenant-id-here
AZURE_CLIENT_SECRET=
GRAPH_SCOPES=Mail.Read,Mail.ReadWrite,User.Read,offline_access
```

---

## Troubleshooting

### Authentication Fails

1. Verify Azure AD app settings:
   - Public client flows enabled
   - Correct permissions granted
   - Admin consent given

2. Clear cached tokens:
   ```bash
   rm -rf ~/.mysa_mail/token_cache.json
   poetry run mysa-mail auth login
   ```

### "Not authenticated" Error

Run:
```bash
poetry run mysa-mail auth login
```

### Module Not Found Errors

Install missing dependencies:
```bash
poetry install
# or
pip install msal httpx fastapi uvicorn sqlalchemy aiosqlite typer rich pydantic pydantic-settings
```

---

## CLI Command Reference

```
mysa-mail
├── setup              # 🔧 Interactive configuration wizard
├── test               # 🧪 Run E2E classification test
├── brief              # 📧 Get daily email brief
├── classify           # 🏷️ Classify messages
├── triage             # 📬 Interactive triage
├── search             # 🔍 Search emails
├── stats              # 📊 Show inbox statistics
├── serve              # 🚀 Start API server
├── version            # 📦 Show version
├── auth
│   ├── login          # 🔐 Authenticate with Microsoft
│   ├── status         # 📋 Check auth status
│   └── logout         # 🚪 Clear tokens
├── db
│   ├── init           # 🗄️ Initialize database
│   └── info           # ℹ️ Show database info
├── rules
│   ├── list           # 📋 List rules
│   └── test           # 🧪 Test rules
└── subs
    ├── list           # 📋 List subscriptions
    ├── review         # 👀 Review pending
    └── stats          # 📊 Subscription stats
```

---

## API Endpoints

Start the server:
```bash
poetry run mysa-mail serve
```

Then visit:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Readiness**: http://localhost:8000/ready

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/brief` | GET | Daily email brief |
| `/api/v1/messages` | GET | List messages |
| `/api/v1/messages/{id}` | GET | Get message details |
| `/api/v1/triage/queue` | GET | Triage queue |
| `/api/v1/rules` | GET/POST | Manage rules |
| `/api/v1/subscriptions` | GET | List subscriptions |
| `/api/v1/search` | GET | Search emails |

---

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the [README.md](README.md) for detailed documentation
3. Check Azure AD app configuration
4. Ensure all dependencies are installed
