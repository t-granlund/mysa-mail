# Changelog

All notable changes to Mysa Mail will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.1.0] - 2025-01-XX - UI Modernization Release

### 🎉 Highlights

This release brings major improvements to the frontend experience, including two new full-featured pages (Automations & Receipts), premium confirmation modals, a comprehensive demo mode system, and accessibility enhancements across the board.

---

### Added

#### New Pages

- **Automations Page** (`/automations`) - Full-featured automation management:
  - "Needs Review" and "Low Priority" tabs for categorizing automated emails
  - Stats cards (total automated, routed today, time saved)
  - Alert keyword detection for flagged content
  - Quick actions (view, archive, create rule from pattern)
  - Full demo mode support with realistic sample data

- **Receipts Page** (`/receipts`) - Comprehensive receipt tracking:
  - Merchant detection from 45+ known domains (Amazon, Uber, Apple, etc.)
  - Amount extraction from email subjects using regex patterns
  - Date range filtering (week, month, 3 months, all time)
  - Search by merchant name or subject line
  - Stats cards (total receipts, this month count, total amount)
  - Full demo mode support with realistic sample data

#### Premium Modals

- **Block Sender Modal** - Replaces native `confirm()` dialog:
  - Danger styling with red accent
  - Preview of sender being blocked
  - Clear action buttons with proper UX
  - Accessible with keyboard navigation

- **Delete Message Modal** - Replaces native `confirm()` dialog:
  - Danger styling with red accent
  - Preview of message being deleted
  - Undo hint in confirmation
  - Accessible with keyboard navigation

#### Demo Mode System

- **Centralized Demo Data** (`demoData.ts`):
  - ~50 realistic demo messages for each category
  - Consistent data structure across all pages
  - Realistic timestamps, senders, and content
  - Business-appropriate sample content

- **DemoModeBanner Component**:
  - Amber/gold styling for visibility
  - Shows when API is unavailable
  - Non-intrusive placement
  - Dark mode compatible

- **Demo Mode Integration**:
  - Dashboard: Shows demo widgets and stats
  - Triage: Shows demo queue items
  - Messages: Shows demo message detail
  - Automations: Shows demo automated emails
  - Receipts: Shows demo receipts with mock merchants

#### Accessibility Improvements

- **Touch Targets**: 44px minimum on all interactive elements
- **ARIA Labels**: Added to all icon-only buttons across all pages
- **Focus Management**: Proper focus trapping in modals
- **Keyboard Navigation**: Full support throughout application
- **Skip Links**: Skip to main content link on all pages
- **Screen Reader**: Live regions for dynamic content

#### Design System Compliance

- **IconName Type Export**: Exported from `Icon.svelte` with 100+ Lucide icons
- **Dark Mode Tokens**: Applied to all error components and banners
- **Empty States**: Unified pattern with icon, title, and description
- **Typography Scale**: Consistently applied across all pages

#### QA Tooling

- **Automated QA Script** (`scripts/qa-checklist.ts`):
  - Route accessibility verification
  - Component existence checks
  - TypeScript compilation validation
  - Automated reporting

- **Manual QA Checklist** (`QA_CHECKLIST.md`):
  - Page-by-page testing procedures
  - Keyboard shortcut testing
  - Dark mode verification
  - Mobile testing breakpoints
  - Accessibility quick checks

---

### Changed

- **Dashboard**: Now uses centralized demo data when API unavailable
- **Triage Page**: Now uses centralized demo data when API unavailable
- **Message Detail**: Now uses centralized demo data when API unavailable
- **Sidebar Navigation**: Items now properly typed with `IconName` type
- **Rule Creation Flow**: From Subscriptions now navigates to Rules page with pre-filled data
- **CommandPalette**: Email search results polished with staggered animations
- **URL Paths**: Standardized `/messages/[id]` format (previously `/message/[id]`)

---

### Fixed

- **Block Sender**: Used native `confirm()` - now uses premium Modal component
- **Delete Message**: Used native `confirm()` - now uses premium Modal component
- **URL Path Typo**: `/message/` corrected to `/messages/` for consistency
- **Memory Leak**: Bucket filter subscription pattern changed to `get()` to prevent leak
- **Missing ARIA Labels**: Added to Automations page quick action buttons
- **Missing ARIA Labels**: Added to Receipts page action buttons
- **Null Safety**: Added defensive null coalescing in receipts data loader
- **Icon Type Safety**: `NavItem` interfaces now use proper `IconName` typing

---

### Technical

- Exported `IconName` type from `Icon.svelte` for type-safe icon usage
- `NavItem` interfaces updated with proper `IconName` typing
- Defensive null coalescing (`??`) added to all data loaders
- Proper `onDestroy` cleanup for all event listeners
- Consistent error boundary patterns across pages

---

### Documentation

- `DESIGN_SYSTEM.md`: Comprehensive design system documentation
- `ACCESSIBILITY.md`: Full accessibility guidelines
- `QA_CHECKLIST.md`: Manual UAT procedures
- `DEPLOYMENT.md`: Deployment guide for the web app

---

## [1.0.0] - 2025-01-XX - Initial Release

### Added

#### Backend (Python/FastAPI)

- **Microsoft Graph Integration**:
  - OAuth 2.0 authentication via MSAL
  - Device code flow for CLI authentication
  - Full mailbox read/write access
  - Token caching and refresh

- **Classification System**:
  - Multi-signal orchestrator for email classification
  - 5 specialized signal detectors:
    - Domain Signal: Business domain routing
    - Automation Signal: Bot/automated email detection
    - Subscription Signal: Newsletter/subscription detection
    - Actionability Signal: Action-required detection
    - Receipt Signal: Invoice/receipt detection
  - Confidence scoring with explanation codes
  - Bucket assignment (Action, Storage, Overlay tags)

- **Rules Engine**:
  - Domain-based routing rules
  - Pattern matching rules
  - Priority ordering
  - Change set generation for batch operations

- **Services**:
  - Daily Brief generation with AI summaries
  - Email service for CRUD operations
  - Output formatter for CLI and API responses

- **Storage**:
  - SQLite database for local persistence
  - Inbox indexing for fast lookups
  - Rule and subscription storage

- **CLI Interface**:
  - Typer-based CLI with rich output
  - Authentication commands (login, logout, status)
  - Triage command for inbox processing
  - Brief command for daily summaries
  - Rules management (list, add, test)
  - Subscription review workflow

- **API Endpoints**:
  - RESTful FastAPI server
  - OpenAPI documentation at `/docs`
  - Brief, Triage, Rules, Subscriptions, Search, Groups endpoints
  - Proper error handling and validation

#### Frontend (SvelteKit)

- **Core Pages**:
  - Dashboard with widgets
  - Triage queue with bulk actions
  - Message detail with thread view
  - Rules management with modal
  - Subscriptions management
  - Search with filters
  - Groups/conversations view
  - Changelog with undo center
  - Bucket views

- **Component Library**:
  - UI primitives (Button, Badge, Card, Modal, etc.)
  - Layout components (AppShell, Sidebar, TopBar)
  - Feature components (EmailRow, RuleCard, etc.)
  - Error handling components
  - Loading states and skeletons

- **State Management**:
  - Svelte stores for all features
  - API client with retry logic
  - Cached API layer
  - Selection management

- **Authentication**:
  - MSAL.js integration
  - Auth guard for protected routes
  - Token refresh handling

- **Keyboard Shortcuts**:
  - Vim-style navigation (j/k)
  - Global navigation (`g` + key)
  - Action shortcuts
  - Command palette (`Cmd/Ctrl + K`)

- **Undo System**:
  - Multi-action undo support
  - Toast notifications for undo
  - Undo manager with timeout

---

### Bucket System

**Action Buckets (Overlay Tags)**:
- `ACTION_REQUIRED` - Needs explicit response
- `URGENT` - Time-sensitive, immediate attention
- `WAITING_ON` - Awaiting external response
- `DELEGATE` - Should be delegated
- `READ_LATER` - Non-urgent reading
- `FYI` - Informational only

**Storage Buckets**:
- `HTT_BRANDS` - HTT Brands emails
- `FRENCHIES` - Frenchies business
- `THE_LASH_LOUNGE` - Lash Lounge business
- `BISHOPS` - Bishops business
- `SUBSCRIPTIONS_REVIEW` - Pending subscription review
- `SUBSCRIPTIONS_KEPT` - Approved subscriptions
- `AUTOMATIONS_LOW_PRIORITY` - Low-priority automated
- `AUTOMATIONS_NEEDS_REVIEW` - Automated needing review
- `RECEIPTS_INVOICES` - Receipts and invoices
- `REFERENCE` - Reference materials
- `ARCHIVE` - General archive

---

### Known Issues

- Graph API rate limiting can affect large mailbox sync
- Thread view may be slow for very long conversations (50+ messages)

---

[1.1.0]: https://github.com/yourusername/mysa-mail/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/yourusername/mysa-mail/releases/tag/v1.0.0
