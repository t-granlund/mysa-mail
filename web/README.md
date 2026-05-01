# Mysa Mail Web Interface

Modern SvelteKit frontend for Mysa Mail - find your calm in the chaos. An intelligent Microsoft 365 email operations agent.

---

## Tech Stack

| Layer         | Technology    | Version    |
| ------------- | ------------- | ---------- |
| **Framework** | SvelteKit     | 2.x        |
| **Language**  | TypeScript    | 5.x        |
| **Styling**   | Tailwind CSS  | 3.x        |
| **Icons**     | Lucide Svelte | 100+ icons |
| **State**     | Svelte Stores | Built-in   |
| **Auth**      | MSAL.js       | 3.x        |

---

## Pages

| Route               | Description             | Features                              |
| ------------------- | ----------------------- | ------------------------------------- |
| `/`                 | Dashboard               | Widgets, stats, quick actions         |
| `/triage`           | Triage Queue            | Bulk actions, keyboard nav, undo      |
| `/messages/[id]`    | Message Detail          | Thread view, reply, attachments       |
| `/automations`      | Automated Emails        | Tabs, filters, quick actions          |
| `/receipts`         | Receipts & Invoices     | Merchant detection, amount extraction |
| `/subscriptions`    | Subscription Management | Keep/unsubscribe, bulk actions        |
| `/rules`            | Email Routing Rules     | Create, edit, toggle, delete          |
| `/search`           | Full-text Search        | Filters, real-time results            |
| `/groups`           | Microsoft 365 Groups    | Conversation timeline                 |
| `/groups/[id]`      | Group Detail            | Participants, messages                |
| `/buckets`          | Bucket Overview         | All bucket cards                      |
| `/buckets/[bucket]` | Bucket Detail           | Filtered email list                   |
| `/changelog`        | Change History          | Undo center, filters                  |
| `/inbox`            | Inbox View              | All emails                            |
| `/login`            | Authentication          | MSAL login flow                       |
| `/components`       | Component Showcase      | Dev tool                              |

---

## Key Features

### 🎭 Demo Mode

Automatically activates when the API is unavailable:

- Centralized demo data in `src/lib/api/demoData.ts`
- ~50 realistic demo messages per category
- DemoModeBanner component shows status
- Consistent across Dashboard, Triage, Messages, Automations, Receipts

### 🌙 Dark Mode

Full dark mode support with design system tokens:

- Toggle in header (sun/moon icon)
- Persists to localStorage
- Respects system preference when set to "system"
- Zinc-toned dark palette for OLED-friendly display

### ⌨️ Keyboard Navigation

| Category       | Shortcuts                                                |
| -------------- | -------------------------------------------------------- |
| **Navigation** | `g d` (dashboard), `g t` (triage), `g r` (rules), etc.   |
| **Lists**      | `j`/`k` (up/down), `x` (select), `Enter` (open)          |
| **Triage**     | `a` (accept), `s` (skip), `c` (reclassify), `u` (undo)   |
| **Message**    | `r` (reply), `f` (forward), `e` (archive), `#` (delete)  |
| **Global**     | `?` (shortcuts), `/` (search), `Cmd+K` (command palette) |

Press `?` on any page to see all shortcuts.

### ♿ Accessibility

WCAG 2.1 AA compliant:

- 44px minimum touch targets
- ARIA labels on all icon-only buttons
- Focus management in modals
- Skip links on all pages
- Screen reader live regions
- Respects `prefers-reduced-motion`

### 📱 Mobile Responsive

- Responsive breakpoints (320px to 1024px+)
- Mobile navigation with hamburger menu
- Touch-friendly interactions
- Collapsible filters on small screens

---

## Development

### Getting Started

```bash
# Navigate to web directory
cd web

# Install dependencies
npm install

# Start development server
npm run dev
```

The app will be available at [http://localhost:5173](http://localhost:5173)

### Available Scripts

| Command           | Description                            |
| ----------------- | -------------------------------------- |
| `npm run dev`     | Start development server with HMR      |
| `npm run build`   | Build for production                   |
| `npm run preview` | Preview production build locally       |
| `npm run check`   | Run SvelteKit sync + TypeScript checks |
| `npm run lint`    | Run ESLint                             |
| `npm run format`  | Format code with Prettier              |

### TypeScript

```bash
# Type check the entire project
npm run check

# Watch mode
npm run check -- --watch
```

---

## QA Testing

### Automated Checks

```bash
# Run automated QA verification
npx ts-node scripts/qa-checklist.ts
```

Checks for:

- Route accessibility
- Component existence
- TypeScript compilation
- Build success

### Manual Testing

See `QA_CHECKLIST.md` for comprehensive manual testing procedures including:

- Page-by-page testing
- Keyboard shortcut verification
- Dark mode testing
- Mobile breakpoint testing
- Accessibility spot checks

---

## Project Structure

```
web/
├── src/
│   ├── lib/
│   │   ├── api/              # API client and endpoints
│   │   │   ├── client.ts     # Base HTTP client
│   │   │   ├── cachedApi.ts  # Cached API layer
│   │   │   ├── demoData.ts   # Demo mode data
│   │   │   └── endpoints/    # Feature-specific endpoints
│   │   ├── auth/             # MSAL authentication
│   │   ├── components/       # Svelte components
│   │   │   ├── ui/           # Base UI components
│   │   │   ├── layout/       # App shell, sidebar, etc.
│   │   │   ├── message/      # Message-related components
│   │   │   ├── triage/       # Triage queue components
│   │   │   ├── rules/        # Rules management
│   │   │   ├── search/       # Search components
│   │   │   ├── error/        # Error handling components
│   │   │   └── shared/       # Shared/utility components
│   │   ├── stores/           # Svelte stores
│   │   ├── keyboard/         # Keyboard shortcut system
│   │   ├── undo/             # Undo system
│   │   ├── utils/            # Utility functions
│   │   └── types/            # TypeScript types
│   ├── routes/               # SvelteKit routes
│   │   └── (app)/            # App routes (with layout)
│   ├── DESIGN_SYSTEM.md      # Design system documentation
│   ├── app.css               # Global styles
│   └── app.html              # HTML template
├── docs/
│   └── ACCESSIBILITY.md      # Accessibility guidelines
├── scripts/
│   └── qa-checklist.ts       # Automated QA script
├── static/                   # Static assets
├── QA_CHECKLIST.md           # Manual QA checklist
├── DEPLOYMENT.md             # Deployment guide
└── package.json
```

---

## Design System

See `src/DESIGN_SYSTEM.md` for the complete design system including:

- **Color Palette**: Background, text, accent, semantic, bucket colors
- **Typography Scale**: Display, title, headline, body, caption, overline
- **Spacing System**: 4px base unit scale
- **Border Radius**: None, sm, md, lg, full
- **Shadows**: xs through xl scale
- **Icon System**: Lucide icons at 1.5px stroke
- **Component Patterns**: Cards, buttons, inputs, lists, modals, badges
- **Animation Principles**: Duration and easing tokens
- **Iconography Mapping**: Emoji to Lucide icon reference

### Quick Reference

```
Colors:     Accent #2563EB, Success #059669, Warning #D97706, Danger #DC2626
Typography: Display 36px, Title 24px, Headline 18px, Body 15px, Caption 13px
Spacing:    4, 8, 12, 16, 24, 32, 48, 64, 96
Radius:     0, 4, 6, 8, 9999px
Icons:      Lucide @ 20px, 1.5px stroke
```

---

## Component Architecture

### UI Components (`lib/components/ui/`)

Base primitives used throughout the app:

- `Button.svelte` - Primary, secondary, ghost, destructive variants
- `Badge.svelte` - Tags and status indicators
- `Card.svelte` - Container component
- `Modal.svelte` - Dialog component with focus trap
- `Toast.svelte` - Notification system
- `Icon.svelte` - Lucide icon wrapper with `IconName` type export
- `Tabs.svelte` - Tab navigation
- `Dropdown.svelte` - Select/menu component

### Feature Components

Domain-specific components organized by feature:

- `triage/` - TriageRow, TriageList, BucketPickerModal
- `message/` - MessageHeader, ThreadView, AttachmentList
- `rules/` - RuleCard, RuleModal, RuleCriteriaBuilder
- `search/` - SearchInput, SearchResults, SearchFilters
- `error/` - ErrorDisplay, DemoModeBanner, NetworkError

### Store Pattern

Svelte stores for state management:

```typescript
// Example: triage store
import { writable, derived } from 'svelte/store';

export const triageItems = writable<TriageItem[]>([]);
export const selectedIds = writable<Set<string>>(new Set());
export const triageStats = derived(triageItems, ($items) => ({
	total: $items.length,
	pending: $items.filter((i) => !i.processed).length
}));
```

---

## Environment Variables

```env
# .env.local
PUBLIC_API_URL=http://localhost:8000/api/v1
PUBLIC_MSAL_CLIENT_ID=your-azure-app-client-id
PUBLIC_MSAL_AUTHORITY=https://login.microsoftonline.com/your-tenant-id
PUBLIC_MSAL_REDIRECT_URI=http://localhost:5173
```

---

## Deployment

See `DEPLOYMENT.md` for full deployment guide including:

- Docker setup
- Vercel deployment
- Environment configuration
- Health checks

```bash
# Build and run with Docker
docker build -t mysa-mail-web .
docker run -p 3000:3000 mysa-mail-web
```

---

## License

Private - All rights reserved.
