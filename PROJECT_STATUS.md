# 📊 Mysa Mail - Project Status Dashboard

> **Last Updated:** 2026-04-30  
> **Current Version:** v1.2.0 (Multi-Provider & AI)  
> **Branch:** `dbos-migration/phase-1` (Phases 2, 3, 4-partial, 5-partial landed)  
> **Status:** ✅ Production Ready · 🟡 DBOS migration in flight

---

## 1. 🧠 Project Overview

**Mysa Mail** is a full-stack intelligent email operations agent for Microsoft 365. Find your calm in the chaos. It provides:

- **Smart Classification** - Multi-signal classification with 5 specialized detectors
- **Action Buckets** - Organize emails by urgency (ACTION_REQUIRED, URGENT, FYI, etc.)
- **Storage Buckets** - Route to domains, subscriptions, receipts, automations
- **Daily Briefs** - AI-powered email summaries
- **Rule Engine** - Custom routing with change sets and approval workflows
- **Modern Web UI** - SvelteKit frontend with demo mode, dark mode, and accessibility
- **🆕 Multi-Provider Support** - Microsoft 365, Google Gmail, Apple iCloud
- **🆕 AI-Powered Replies** - Smart reply suggestions with Claude integration
- **🆕 Calendar Integration** - Microsoft Graph & Apple CalDAV

---

## 2. 🏗️ Architecture Summary

### Backend: Python/FastAPI

```
mysa_mail/
├── api/routes/        # FastAPI endpoints (11 route files)
├── ai/                # 🆕 AI reply service, summarization
├── classifiers/       # Orchestrator + 5 signal detectors
├── models/            # Pydantic models (6 model files)
├── providers/         # 🆕 Multi-provider abstraction (MS, Google, Apple)
├── rules/             # Rules engine + change sets
├── security/          # 🆕 Headers, sanitization, audit, rate limits
├── services/          # Graph client, auth, email, brief, calendar, CalDAV
├── storage/           # SQLite database + inbox index
├── workflows/         # Approval, automation, subscription
├── cli/               # Typer CLI commands
├── config.py          # Environment configuration
└── main.py            # FastAPI app entry point
```

### Frontend: SvelteKit

```
web/src/
├── lib/
│   ├── api/           # API client, demo data, endpoints
│   ├── auth/          # MSAL authentication
│   ├── components/    # 150+ Svelte components (15 directories)
│   ├── stores/        # Svelte stores (15 store files)
│   ├── keyboard/      # Shortcut system
│   ├── undo/          # Undo manager + action handlers
│   ├── utils/         # Utilities (a11y, cache, debounce, etc.)
│   └── types/         # TypeScript types
├── routes/(app)/      # 16 SvelteKit pages
├── DESIGN_SYSTEM.md   # Design system documentation
└── app.css            # Global styles + Tailwind
```

### Database: SQLite

- **Location:** `mysa_mail.db` (local file)
- **ORM:** SQLAlchemy with aiosqlite
- **Tables:** Messages, Rules, Subscriptions, Groups, Classifications

---

## 3. ✅ Feature Completeness Matrix

### Backend API Endpoints

| Endpoint | Status | Description |
|----------|--------|-------------|
| `/api/v1/brief` | ✅ Complete | Daily email brief |
| `/api/v1/triage/queue` | ✅ Complete | Triage queue with classification |
| `/api/v1/triage/process` | ✅ Complete | Process triage decisions |
| `/api/v1/messages` | ✅ Complete | List, get, update messages |
| `/api/v1/rules` | ✅ Complete | CRUD for routing rules |
| `/api/v1/subscriptions` | ✅ Complete | Subscription management |
| `/api/v1/groups` | ✅ Complete | Microsoft 365 Groups |
| `/api/v1/search` | ✅ Complete | Full-text search |
| `/api/v1/ai` | ✅ Complete | Smart replies, summarization, action items |
| `/api/v1/accounts` | ✅ Complete | Multi-account management |

### Frontend Pages (16 Total)

| Page | Route | Status | Key Features |
|------|-------|--------|---------------|
| Dashboard | `/` | ✅ Complete | Widgets, stats, urgent items |
| Triage | `/triage` | ✅ Complete | Bulk actions, keyboard nav, undo |
| Message Detail | `/messages/[id]` | ✅ Complete | Thread view, reply, attachments |
| Automations | `/automations` | ✅ Complete | Tabs, stats, quick actions |
| Receipts | `/receipts` | ✅ Complete | Merchant detection, filtering |
| Subscriptions | `/subscriptions` | ✅ Complete | Keep/unsubscribe, bulk actions |
| Rules | `/rules` | ✅ Complete | Create, edit, toggle, delete |
| Search | `/search` | ✅ Complete | Filters, real-time results |
| Groups | `/groups` | ✅ Complete | Group list with filters |
| Group Detail | `/groups/[id]` | ✅ Complete | Conversation timeline |
| Buckets | `/buckets` | ✅ Complete | Bucket cards overview |
| Bucket Detail | `/buckets/[bucket]` | ✅ Complete | Filtered email list |
| Changelog | `/changelog` | ✅ Complete | Change history, undo center |
| Inbox | `/inbox` | ✅ Complete | All emails view |
| Login | `/login` | ✅ Complete | MSAL auth flow |
| Components | `/components` | ✅ Complete | Dev showcase page |

### Core Systems

| System | Status | Notes |
|--------|--------|-------|
| Classification Orchestrator | ✅ Complete | 5 signal detectors |
| Domain Signal | ✅ Complete | Business domain routing |
| Automation Signal | ✅ Complete | Bot/noreply detection |
| Subscription Signal | ✅ Complete | Newsletter detection |
| Actionability Signal | ✅ Complete | Action-required detection |
| Receipt Signal | ✅ Complete | 45+ merchant domains |
| Rules Engine | ✅ Complete | Change sets, priorities |
| Approval Workflow | ✅ Complete | Human-in-the-loop |
| Demo Mode | ✅ Complete | ~50 messages per category |
| Dark Mode | ✅ Complete | Zinc-toned palette, persists |
| Keyboard Shortcuts | ✅ Complete | Vim-style, command palette |
| Undo System | ✅ Complete | Multi-action, toast notifications |
| Accessibility | ✅ Complete | WCAG 2.1 AA, 44px targets |
| Mobile Support | ✅ Complete | 320px-1024px+ responsive |
| Multi-Provider | ✅ Complete | Microsoft, Google, Apple support |
| AI Replies | ✅ Complete | Claude-powered suggestions |
| Calendar Integration | ✅ Complete | MS Graph + CalDAV |
| Security Headers | ✅ Complete | CSP, HSTS, audit logging |

---

## 4. 🚀 Quick Start Commands

### Backend (Python/Poetry)

```bash
# Install dependencies
poetry install

# Initialize database
poetry run mysa-mail db init

# Authenticate with Microsoft
poetry run mysa-mail auth login

# Start API server
poetry run mysa-mail serve

# Start with hot reload (dev)
poetry run mysa-mail serve --reload

# Run tests
poetry run pytest
```

### Frontend (npm)

```bash
cd web

# Install dependencies
npm install

# Start dev server (http://localhost:5173)
npm run dev

# Build for production
npm run build

# Type check
npm run check

# Lint
npm run lint
```

### Run Both Together

```bash
# Terminal 1: Backend
poetry run mysa-mail serve --reload

# Terminal 2: Frontend
cd web && npm run dev

# Or use the start script
./scripts/start_all.sh
```

---

## 5. 📁 Key Files Reference

### Configuration

| File | Purpose |
|------|--------|
| `mysa_mail/config.py` | Backend environment config |
| `web/.env.local` | Frontend environment variables |
| `pyproject.toml` | Python dependencies & scripts |
| `web/package.json` | Frontend dependencies & scripts |
| `web/tailwind.config.js` | Tailwind CSS configuration |
| `web/svelte.config.js` | SvelteKit configuration |

### Design System

| File | Purpose |
|------|--------|
| `web/src/DESIGN_SYSTEM.md` | Complete design system docs |
| `web/src/app.css` | Global styles + CSS variables |
| `web/tailwind.config.js` | Theme tokens |
| `web/src/lib/components/ui/` | Base UI components |

### Types & Stores

| File | Purpose |
|------|--------|
| `web/src/lib/types/api.ts` | API response types |
| `web/src/lib/types/index.ts` | Re-exports + app types |
| `web/src/lib/stores/index.ts` | Store barrel exports |
| `web/src/lib/stores/triage.ts` | Triage state management |
| `web/src/lib/stores/messages.ts` | Message state |
| `web/src/lib/stores/rules.ts` | Rules state |
| `web/src/lib/stores/theme.ts` | Dark mode toggle |
| `web/src/lib/stores/keyboard.ts` | Shortcut state |

### API Layer

| File | Purpose |
|------|--------|
| `web/src/lib/api/client.ts` | Base HTTP client |
| `web/src/lib/api/cachedApi.ts` | Caching layer |
| `web/src/lib/api/demoData.ts` | Demo mode fallback data |
| `web/src/lib/api/endpoints/` | Feature-specific endpoints |

### Backend Models

| File | Purpose |
|------|--------|
| `mysa_mail/models/email.py` | Email message model |
| `mysa_mail/models/classification.py` | Classification result |
| `mysa_mail/models/bucket.py` | Bucket enums |
| `mysa_mail/models/rule.py` | Routing rule model |
| `mysa_mail/models/subscription.py` | Subscription card |

---

## 6. 🆕 Recent Changes (v1.1.0 Highlights)

### New Pages
- **Automations** (`/automations`) - Manage automated emails with tabs & stats
- **Receipts** (`/receipts`) - Track receipts with merchant detection (45+ domains)

### Premium Modals
- Block Sender & Delete Message now use custom modals (not browser `confirm()`)
- Danger styling with previews and proper accessibility

### Demo Mode System
- Centralized demo data (~50 realistic messages per category)
- DemoModeBanner shows when API unavailable
- Works across Dashboard, Triage, Messages, Automations, Receipts

### Accessibility
- 44px minimum touch targets everywhere
- ARIA labels on all icon-only buttons
- Proper focus management in modals
- Full keyboard navigation

### QA Tooling
- `scripts/qa-checklist.ts` - Automated verification
- `QA_CHECKLIST.md` - Manual UAT procedures

---

## 7. ⚠️ Known Limitations

| Area | Limitation | Workaround |
|------|------------|------------|
| **Graph API** | Rate limiting on large mailboxes | Batch operations, exponential backoff |
| **Thread View** | May be slow with 50+ messages | Pagination planned |
| **Offline Mode** | Demo mode only, no full offline | PWA planned for future |
| **Mobile** | Complex modals may be cramped | Simplified mobile modals planned |
| **Search** | Client-side filtering on demo mode | Full-text search works with API |
| **Real-time** | No WebSocket updates | Polling with stale-while-revalidate |

---

## 8. 🗺️ Next Steps / Roadmap

### Near Term (v1.2.1)
- [ ] PWA support with offline caching
- [ ] WebSocket real-time updates
- [ ] Batch email operations API
- [x] ~~Calendar integration~~ ✅ Done
- [x] ~~AI-powered reply suggestions~~ ✅ Done
- [x] ~~Multi-account support~~ ✅ Done
- [ ] Frontend account switcher UI
- [ ] Frontend AI reply components

### DBOS Durable Workflows Migration (`DBOS_MIGRATION_PLAN.md`)
- [x] **Phase 1** — Drop-in DBOS integration (`DBOS(fastapi=app)` + lifespan launch)
- [x] **Phase 2** — `ApprovalWorkflow` rewritten as DB-backed; durable expiry watcher via `@DBOS.workflow` + `DBOS.sleep`; +11 tests
- [x] **Phase 3** — `SubscriptionManager` rewritten as DB-backed (`payload` JSON column added); +9 tests
- [x] **Phase 4 (partial)** — All 5 signal detectors decorated `@DBOS.step`; classifier-as-workflow + triage-as-workflow deferred (would require launching DBOS in every test fixture)
- [x] **Phase 5 (partial)** — `@DBOS.scheduled` engagement-rescore wired up & tested; daily-brief stub awaits service-principal auth refactor; +5 tests
- [x] **News-Household absorption advanced** — Python-native `mysa_mail/briefing/` contracts, Weather/RSS/Calendar/Reminders/Email-intel seams, Graph email adapter, CalDAV calendar adapter, static HTML renderer/exporter, CLI (`mysa-mail briefing ...`), API (`/api/v1/briefing/today`, `/latest`), persisted `briefing_runs`, DBOS 3× daily hooks, Svelte `/today` page, golden-master parity helper; +55 focused backend tests
- [ ] Conductor dashboard hookup + production deploy

### Medium Term (v1.3.0)
- [ ] Custom bucket creation
- [ ] Advanced analytics dashboard
- [ ] Export/import rules
- [ ] CardDAV contacts integration

### Long Term
- [ ] Mobile native app (React Native)
- [ ] Browser extension
- [ ] Slack/Teams integration
- [ ] Shared team rules

---

## 9. 📚 Documentation Index

| Document | Location | Description |
|----------|----------|-------------|
| **README** | [`README.md`](./README.md) | Main project documentation |
| **Changelog** | [`CHANGELOG.md`](./CHANGELOG.md) | Version history & release notes |
| **Quick Start** | [`QUICKSTART.md`](./QUICKSTART.md) | Getting started guide |
| **Requirements** | [`requirements.md`](./requirements.md) | System requirements spec |
| **Brand Guide** | [`web/docs/BRAND_GUIDE.md`](./web/docs/BRAND_GUIDE.md) | Official colors, typography & visual identity |
| **Frontend README** | [`web/README.md`](./web/README.md) | SvelteKit frontend docs |
| **Design System** | [`web/src/DESIGN_SYSTEM.md`](./web/src/DESIGN_SYSTEM.md) | Visual design system |
| **QA Checklist** | [`web/QA_CHECKLIST.md`](./web/QA_CHECKLIST.md) | Manual testing procedures |
| **Accessibility** | [`web/docs/ACCESSIBILITY.md`](./web/docs/ACCESSIBILITY.md) | WCAG compliance guide |
| **Deployment Guide** | [`DEPLOYMENT_GUIDE.md`](./DEPLOYMENT_GUIDE.md) | Full deployment instructions |
| **Frontend Deployment** | [`web/DEPLOYMENT.md`](./web/DEPLOYMENT.md) | Vercel-specific deployment |

---

## 10. 🔢 Project Stats

| Metric | Count |
|--------|-------|
| **Total Files** | 350+ |
| **Python Files** | ~75 |
| **Svelte Components** | 150+ |
| **TypeScript Files** | ~50 |
| **Frontend Pages** | 16 |
| **API Endpoints** | 11 routes (81 total endpoints) |
| **Signal Detectors** | 5 |
| **Email Providers** | 3 (Microsoft, Google, Apple) |
| **Svelte Stores** | 15 |
| **Test Files** | 15+ (DBOS migration + News-Household briefing absorption tests added) |
| **Documentation Files** | 13 |

---

*This document serves as a quick reference snapshot. For detailed information, see the linked documentation.*
