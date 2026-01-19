# Mysa Mail 🧘‍♀️📧

> Find your calm in the chaos

Mysa Mail is a full-stack application combining a FastAPI Python backend with a modern SvelteKit frontend. It provides peaceful email triage, classification, and automation for Microsoft 365 mailboxes using signal-based classification to organize your inbox into calming, actionable buckets.

---

## 🆕 What's New in v1.1.0

### UI Modernization Release

**New Pages:**
- 📋 **Automations** (`/automations`) - Manage automated emails with tabs, stats, and quick actions
- 🧾 **Receipts** (`/receipts`) - Track receipts with merchant detection from 45+ domains

**Premium Modals:**
- Block Sender and Delete Message now use custom modals (not browser `confirm()`)
- Danger styling, previews, and proper accessibility

**Demo Mode:**
- Centralized demo data with ~50 realistic messages per category
- DemoModeBanner shows when API is unavailable
- Works across Dashboard, Triage, Messages, Automations, and Receipts

**Accessibility:**
- 44px minimum touch targets everywhere
- ARIA labels on all icon-only buttons
- Proper focus management in modals
- Full keyboard navigation support

**QA Tooling:**
- `scripts/qa-checklist.ts` - Automated verification
- `QA_CHECKLIST.md` - Manual UAT procedures

See [CHANGELOG.md](./CHANGELOG.md) for full release notes.

---

## Features

### Backend (Python/FastAPI)

- **Smart Classification**: Multi-signal classification system with 5 specialized detectors
- **Action Buckets**: Organize emails by urgency (ACTION_REQUIRED, URGENT, FYI, etc.)
- **Storage Buckets**: Route to appropriate locations (brands, subscriptions, receipts)
- **Subscription Management**: Track and manage subscriptions with approval workflows
- **Rule Engine**: Custom rules for domain-based routing and pattern matching
- **Daily Brief**: AI-powered summary of important emails
- **Approval Workflow**: Human-in-the-loop for destructive actions

### Frontend (SvelteKit)

- **12+ Pages**: Dashboard, Triage, Messages, Automations, Receipts, Subscriptions, Rules, Search, Groups, Buckets, Changelog
- **Demo Mode**: Automatic fallback with realistic data when API unavailable
- **Dark Mode**: Full support with premium zinc-toned dark palette
- **Keyboard Shortcuts**: Vim-style navigation, command palette (`Cmd+K`)
- **Undo System**: Multi-action undo with toast notifications
- **Accessibility**: WCAG 2.1 AA compliant with proper ARIA support
- **Mobile Responsive**: Works from 320px to 1024px+ screens

## Installation

### Prerequisites

- Python 3.11+
- Poetry (recommended) or pip
- Azure AD App Registration with Microsoft Graph permissions

### Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/mysa-mail.git
cd mysa-mail

# Install dependencies with Poetry
poetry install

# Copy environment template and configure
cp .env.example .env
# Edit .env with your Azure AD credentials

# Initialize the database
poetry run mysa-mail db init

# Authenticate with Microsoft Graph
poetry run mysa-mail auth login

# Start the API server
poetry run mysa-mail serve
```

### Azure AD Setup

1. Go to [Azure Portal](https://portal.azure.com) > Azure Active Directory > App Registrations
2. Create a new registration with the following settings:
   - Name: Mysa Mail
   - Supported account types: Single tenant (or multi-tenant if needed)
   - Redirect URI: `http://localhost:8000/auth/callback` (for web) or leave empty for device code
3. Note the Application (client) ID and Directory (tenant) ID
4. Under API Permissions, add Microsoft Graph delegated permissions:
   - `Mail.Read`
   - `Mail.ReadWrite`
   - `Mail.Send`
   - `User.Read`
5. (Optional) For app-only access, create a client secret and add application permissions

## Usage

### CLI Commands

```bash
# Authentication
mysa-mail auth login          # Interactive login with device code
mysa-mail auth status         # Check authentication status
mysa-mail auth logout         # Clear cached tokens

# Email Operations
mysa-mail triage              # Run triage on inbox
mysa-mail brief               # Generate daily brief
mysa-mail search "query"      # Search emails

# Rule Management
mysa-mail rules list          # List all rules
mysa-mail rules add           # Add a new rule (interactive)
mysa-mail rules test          # Test rules against sample emails

# Subscription Management
mysa-mail subs list           # List tracked subscriptions
mysa-mail subs review         # Review pending subscriptions

# Database
mysa-mail db init             # Initialize database
mysa-mail db migrate          # Run migrations

# Server
mysa-mail serve               # Start FastAPI server
mysa-mail serve --reload      # Start with auto-reload (dev)
```

### API Endpoints

Once the server is running, visit `http://localhost:8000/docs` for interactive API documentation.

#### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/brief` | Get daily email brief |
| GET | `/api/v1/triage/queue` | Get triage queue |
| POST | `/api/v1/triage/process` | Process triage decisions |
| GET | `/api/v1/rules` | List classification rules |
| POST | `/api/v1/rules` | Create a new rule |
| GET | `/api/v1/subscriptions` | List subscription cards |
| POST | `/api/v1/subscriptions/{id}/keep` | Keep a subscription |
| POST | `/api/v1/subscriptions/{id}/unsubscribe` | Unsubscribe |
| GET | `/api/v1/search` | Search emails |

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              MYSA MAIL                                        │
├────────────────────────────────┬─────────────────────────────────────────────┤
│          FRONTEND              │                BACKEND                       │
│        (SvelteKit)             │              (FastAPI)                       │
├────────────────────────────────┼─────────────────────────────────────────────┤
│  ┌──────────────────────────┐  │  ┌─────────────────────────────────────┐    │
│  │ 🏠 Dashboard             │  │  │          CLI (Typer)                │    │
│  │ ⚡ Triage Queue          │  │  ├─────────────────────────────────────┤    │
│  │ ✉️  Message Detail        │  │  │          API (FastAPI)              │    │
│  │ 🤖 Automations           │  │  │   /brief /triage /rules /search     │    │
│  │ 🧾 Receipts              │  │  │   /subscriptions /groups /messages  │    │
│  │ 📬 Subscriptions         │  │  └─────────────────────────────────────┘    │
│  │ 📏 Rules                 │  │                    │                        │
│  │ 🔍 Search                │  │  ┌─────────────────▼─────────────────┐      │
│  │ 👥 Groups                │  │  │    Classification Orchestrator    │      │
│  │ 📁 Buckets               │  │  │  ┌───────┐┌───────┐┌───────┐     │      │
│  │ 📜 Changelog             │  │  │  │Domain ││Automat││Subscr.│     │      │
│  └──────────────────────────┘  │  │  │Signal ││Signal ││Signal │     │      │
│              │                 │  │  └───────┘└───────┘└───────┘     │      │
│              │                 │  │  ┌───────┐┌───────┐              │      │
│  ┌───────────▼──────────────┐  │  │  │Action ││Receipt│              │      │
│  │     Svelte Stores        │  │  │  │Signal ││Signal │              │      │
│  │  • Auth  • Triage        │  │  │  └───────┘└───────┘              │      │
│  │  • Rules • Messages      │  │  └──────────────────────────────────┘      │
│  │  • Theme • Keyboard      │  │                    │                        │
│  └──────────────────────────┘  │  ┌─────────────────▼─────────────────┐      │
│              │                 │  │          Rules Engine             │      │
│  ┌───────────▼──────────────┐  │  └───────────────────────────────────┘      │
│  │      API Client          │◄─┼──►              │                           │
│  │  • Cached API Layer      │  │  ┌──────────────┴───────────────────┐      │
│  │  • Demo Mode Fallback    │  │  │ ┌─────────┐┌─────────┐┌────────┐│      │
│  │  • Retry Logic           │  │  │ │ Graph   ││Database ││ Token  ││      │
│  └──────────────────────────┘  │  │ │ Client  ││(SQLite) ││ Cache  ││      │
│                                │  │ │(MS 365) ││         ││(MSAL)  ││      │
│                                │  │ └─────────┘└─────────┘└────────┘│      │
└────────────────────────────────┴──┴──────────────────────────────────┴──────┘
```

### Frontend Pages

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | `/` | Stats widgets, urgent items, quick actions |
| Triage | `/triage` | Email classification queue with bulk actions |
| Messages | `/messages/[id]` | Message detail with thread view |
| Automations | `/automations` | Automated emails management |
| Receipts | `/receipts` | Receipt tracking with merchant detection |
| Subscriptions | `/subscriptions` | Subscription management |
| Rules | `/rules` | Custom routing rules |
| Search | `/search` | Full-text search with filters |
| Groups | `/groups` | Microsoft 365 group conversations |
| Buckets | `/buckets/[bucket]` | Bucket-specific email views |
| Changelog | `/changelog` | Change history with undo center |

## Bucket System

### Action Buckets (Overlay Tags)

These are applied as tags/labels to indicate required actions:

| Bucket | Description |
|--------|-------------|
| `ACTION_REQUIRED` | Needs explicit response or action |
| `URGENT` | Time-sensitive, needs immediate attention |
| `WAITING_ON` | Waiting for external response |
| `DELEGATE` | Should be delegated to someone else |
| `READ_LATER` | Not urgent, read when time permits |
| `FYI` | Informational, no action needed |

### Storage Buckets

These determine where emails are filed:

| Bucket | Description |
|--------|-------------|
| `HTT_BRANDS` | HTT Brands related emails |
| `FRENCHIES` | Frenchies business emails |
| `THE_LASH_LOUNGE` | The Lash Lounge business emails |
| `BISHOPS` | Bishops business emails |
| `SUBSCRIPTIONS_REVIEW` | Subscriptions pending review |
| `SUBSCRIPTIONS_KEPT` | Approved subscriptions |
| `AUTOMATIONS_LOW_PRIORITY` | Low-priority automated emails |
| `AUTOMATIONS_NEEDS_REVIEW` | Automated emails needing review |
| `RECEIPTS_INVOICES` | Receipts and invoices |
| `REFERENCE` | Reference materials |
| `ARCHIVE` | General archive |

## Classification Reason Codes

Every classification includes a reason code explaining why:

| Code | Description |
|------|-------------|
| `DOMAIN_BUCKET` | Matched domain-based routing rule |
| `DIRECT_REQUEST` | Contains direct request/ask |
| `APPROVAL_REQUIRED` | Needs human approval |
| `TIME_SENSITIVE` | Contains time-sensitive indicators |
| `AUTOMATION_SIGNAL` | Detected as automated email |
| `SUBSCRIPTION_SIGNAL` | Detected as subscription/newsletter |
| `RECEIPT_SIGNAL` | Detected as receipt/invoice |
| `THREAD_STATE` | Based on thread/conversation state |
| `REFERENCE_SIGNAL` | Detected as reference material |

## Development

### Running Tests

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=mysa_mail --cov-report=html

# Run specific test categories
poetry run pytest -m unit
poetry run pytest -m integration
```

### Code Quality

```bash
# Format code
poetry run black .
poetry run ruff check --fix .

# Type checking
poetry run mypy .

# All checks
poetry run pre-commit run --all-files
```

### Project Structure

```
mysa-mail/
├── mysa_mail/              # Python Backend
│   ├── models/               # Pydantic models and enums
│   ├── services/             # External service integrations
│   ├── classifiers/          # Classification logic and signals
│   ├── rules/                # Rule engine and change sets
│   ├── workflows/            # Business workflows
│   ├── storage/              # Database and repositories
│   ├── api/                  # FastAPI routes
│   └── cli/                  # Typer CLI commands
│
├── web/                      # SvelteKit Frontend
│   ├── src/
│   │   ├── lib/
│   │   │   ├── api/          # API client, demo data
│   │   │   ├── auth/         # MSAL authentication
│   │   │   ├── components/   # 150+ Svelte components
│   │   │   ├── stores/       # Svelte stores
│   │   │   ├── keyboard/     # Shortcut system
│   │   │   └── undo/         # Undo system
│   │   ├── routes/           # SvelteKit routes (12+ pages)
│   │   └── DESIGN_SYSTEM.md  # Design documentation
│   ├── QA_CHECKLIST.md       # Manual testing guide
│   └── DEPLOYMENT.md         # Deployment guide
│
├── scripts/                  # Utility scripts
├── tests/                    # Python tests
├── CHANGELOG.md              # Release notes
└── README.md                 # This file
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes with tests
4. Run the quality checks (`poetry run pre-commit run --all-files`)
5. Commit your changes (`git commit -m 'Add amazing feature'`)
6. Push to the branch (`git push origin feature/amazing-feature`)
7. Open a Pull Request

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `g d` | Go to Dashboard |
| `g t` | Go to Triage |
| `g r` | Go to Rules |
| `j` / `k` | Navigate down/up in lists |
| `a` | Accept classification (triage) |
| `s` | Skip item (triage) |
| `u` | Undo last action |
| `?` | Show shortcuts help |
| `Cmd/Ctrl + K` | Command palette |

See [web/README.md](./web/README.md) for full shortcut reference.

## Brand Identity

Mysa Mail has a peaceful, Nordic-inspired visual identity:

| Color | Hex | Usage |
|-------|-----|-------|
| 🌿 **Nordic Sage** | `#8FA89B` | Primary brand color, buttons, links |
| 🌲 **Spruce Deep** | `#1A3A32` | Text, dark mode backgrounds |
| 📜 **Paper Cream** | `#F7F5EF` | Light backgrounds, cards |
| 🔥 **Ember Coral** | `#E68A73` | Accents, warnings (used sparingly) |

**Typography:** DM Serif Display for wordmark/display, Inter for body text.

See the full [Brand Guide](./web/docs/BRAND_GUIDE.md) for detailed specifications.

## Documentation

| Document | Description |
|----------|-------------|
| [CHANGELOG.md](./CHANGELOG.md) | Release notes and version history |
| [QUICKSTART.md](./QUICKSTART.md) | Getting started guide |
| [Brand Guide](./web/docs/BRAND_GUIDE.md) | Official brand colors and typography |
| [web/README.md](./web/README.md) | Frontend documentation |
| [web/DESIGN_SYSTEM.md](./web/src/DESIGN_SYSTEM.md) | Visual design system |
| [web/QA_CHECKLIST.md](./web/QA_CHECKLIST.md) | Manual QA procedures |
| [web/DEPLOYMENT.md](./web/DEPLOYMENT.md) | Deployment guide |
| [web/docs/ACCESSIBILITY.md](./web/docs/ACCESSIBILITY.md) | Accessibility guidelines |

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Microsoft Graph API](https://docs.microsoft.com/en-us/graph/) for email access
- [FastAPI](https://fastapi.tiangolo.com/) for the blazing fast API framework
- [MSAL](https://github.com/AzureAD/microsoft-authentication-library-for-python) for authentication
- [SvelteKit](https://kit.svelte.dev/) for the modern frontend framework
- [Tailwind CSS](https://tailwindcss.com/) for utility-first styling
- [Lucide Icons](https://lucide.dev/) for beautiful icons
