# 🐶 Mysa Mail QA Checklist

Manual testing checklist for User Acceptance Testing (UAT).

> **Quick Start:** Run automated checks first:
>
> ```bash
> npx ts-node scripts/qa-checklist.ts
> ```

---

## 📋 Page-by-Page Testing

### Dashboard (`/`)

- [ ] Page loads without errors
- [ ] Stats cards display data (or demo data)
- [ ] "Urgent" and "Waiting On" widgets render
- [ ] Quick actions are clickable
- [ ] Demo mode banner appears if API is unavailable
- [ ] Click through to message detail works

### Triage Queue (`/triage`)

- [ ] Page loads with email list
- [ ] Individual items can be selected
- [ ] Bulk selection works (checkboxes)
- [ ] "Accept" action works (toast appears)
- [ ] "Skip" action works
- [ ] "Reclassify" dropdown opens
- [ ] Undo action works after accept/skip
- [ ] Keyboard shortcuts work (see below)
- [ ] Empty state displays when queue is clear

### Message Detail (`/messages/[id]`)

- [ ] Message loads and displays
- [ ] Thread view expands/collapses messages
- [ ] Reply/Forward buttons work
- [ ] Attachments list displays (if present)
- [ ] Explainability sidebar shows classification info
- [ ] Back button returns to previous page
- [ ] Keyboard navigation in thread works

### Rules (`/rules`)

- [ ] Rules list loads
- [ ] "Create Rule" button opens modal
- [ ] Rule modal form is usable
- [ ] Edit existing rule works
- [ ] Delete rule shows confirmation modal (NOT browser confirm)
- [ ] Rule toggle (enable/disable) works

### Subscriptions (`/subscriptions`)

- [ ] Subscription list loads
- [ ] Tabs switch between categories
- [ ] "Unsubscribe" shows confirmation modal
- [ ] Bulk actions work for multi-select
- [ ] Stats display correctly

### Automations (`/automations`)

- [ ] Page loads with automation list
- [ ] Filter/search works
- [ ] Detail view opens on click

### Receipts (`/receipts`)

- [ ] Receipt list loads
- [ ] Filter by date/vendor works
- [ ] Receipt detail modal opens

### Groups (`/groups`)

- [ ] Conversation groups load
- [ ] Click into group shows conversation timeline
- [ ] Messages display in correct order
- [ ] Participant list shows

### Search (`/search`)

- [ ] Search input focuses on page load
- [ ] Real-time search works
- [ ] Filters panel expands/collapses
- [ ] Results display with correct info
- [ ] Click through to message works
- [ ] "No results" state displays appropriately

### Changelog (`/changelog`)

- [ ] Change log entries display
- [ ] Filter by type works
- [ ] Undo center (if present) works

### Buckets (`/buckets` and `/buckets/[bucket]`)

- [ ] Bucket list page shows all buckets
- [ ] Individual bucket pages load
- [ ] Email list in bucket displays
- [ ] Bucket header shows correct info

---

## ⌨️ Keyboard Shortcuts to Test

> Press `?` to open the shortcuts modal on any page.

### Global Navigation (`g` + key)

| Shortcut | Action              | Test |
| -------- | ------------------- | ---- |
| `g d`    | Go to Dashboard     | [ ]  |
| `g t`    | Go to Triage        | [ ]  |
| `g i`    | Go to Inbox         | [ ]  |
| `g r`    | Go to Rules         | [ ]  |
| `g s`    | Go to Subscriptions | [ ]  |
| `g a`    | Go to Automations   | [ ]  |
| `g c`    | Go to Changelog     | [ ]  |

### List Navigation

| Shortcut     | Action           | Test |
| ------------ | ---------------- | ---- |
| `j`          | Move down        | [ ]  |
| `k`          | Move up          | [ ]  |
| `x`          | Toggle selection | [ ]  |
| `Enter`      | Open selected    | [ ]  |
| `Ctrl/⌘ + a` | Select all       | [ ]  |

### Triage Actions (on `/triage`)

| Shortcut | Action                | Test |
| -------- | --------------------- | ---- |
| `a`      | Accept classification | [ ]  |
| `s`      | Skip item             | [ ]  |
| `c`      | Open reclassify       | [ ]  |
| `u`      | Undo last action      | [ ]  |

### Message Actions (on `/messages/[id]`)

| Shortcut    | Action    | Test |
| ----------- | --------- | ---- |
| `r`         | Reply     | [ ]  |
| `Shift + r` | Reply all | [ ]  |
| `f`         | Forward   | [ ]  |
| `e`         | Archive   | [ ]  |
| `#`         | Delete    | [ ]  |

### Thread Navigation (in thread view)

| Shortcut    | Action           | Test |
| ----------- | ---------------- | ---- |
| `n`         | Next message     | [ ]  |
| `p`         | Previous message | [ ]  |
| `e`         | Expand message   | [ ]  |
| `c`         | Collapse message | [ ]  |
| `Shift + e` | Expand all       | [ ]  |
| `Shift + c` | Collapse all     | [ ]  |

### Global Shortcuts

| Shortcut     | Action               | Test |
| ------------ | -------------------- | ---- |
| `?`          | Show shortcuts modal | [ ]  |
| `/`          | Focus search         | [ ]  |
| `Ctrl/⌘ + k` | Command palette      | [ ]  |
| `Ctrl/⌘ + z` | Undo                 | [ ]  |
| `Escape`     | Close modal/panel    | [ ]  |
| `[`          | Toggle sidebar       | [ ]  |

---

## 🌙 Dark Mode Testing

### Toggle Verification

- [ ] Theme toggle button visible in header/sidebar
- [ ] Click toggles between light/dark/system
- [ ] Theme persists across page refresh
- [ ] System preference respected when set to "system"

### Visual Verification (Dark Mode)

- [ ] **Background:** Dark backgrounds (slate-900/slate-800)
- [ ] **Text:** Light text readable (white/gray-100)
- [ ] **Borders:** Visible but not harsh
- [ ] **Buttons:** Proper contrast and hover states
- [ ] **Inputs:** Dark inputs with visible focus rings
- [ ] **Modals:** Proper dark backdrop and content
- [ ] **Toasts:** Readable in dark mode
- [ ] **Charts/Icons:** Visible and properly colored
- [ ] **Demo Banner:** Proper dark amber colors
- [ ] **Offline Banner:** Visible in dark mode

### Pages to Check in Dark Mode

- [ ] Dashboard
- [ ] Triage queue
- [ ] Message detail
- [ ] Rules (especially modals)
- [ ] Search (filters panel)
- [ ] Shortcuts modal (`?`)
- [ ] Command palette (`Ctrl/⌘ + k`)

---

## 📱 Mobile Testing

> Test on actual device or Chrome DevTools device mode.

### Responsive Breakpoints

| Width  | Device      | Test |
| ------ | ----------- | ---- |
| 320px  | Small phone | [ ]  |
| 375px  | iPhone SE   | [ ]  |
| 414px  | iPhone 14   | [ ]  |
| 768px  | iPad        | [ ]  |
| 1024px | iPad Pro    | [ ]  |

### Mobile Navigation

- [ ] Hamburger menu visible on small screens
- [ ] Mobile nav slides in/out properly
- [ ] All nav items accessible
- [ ] Nav closes on item selection
- [ ] Current page highlighted in nav

### Touch Interactions

- [ ] Buttons have adequate tap targets (44px min)
- [ ] Swipe gestures work (if implemented)
- [ ] Scroll works smoothly
- [ ] Pull-to-refresh works (if implemented)
- [ ] Modals close on backdrop tap

### Mobile Layouts

- [ ] Dashboard widgets stack vertically
- [ ] Triage list is scrollable
- [ ] Message detail readable on small screens
- [ ] Search input full-width
- [ ] Filters collapse into expandable panel
- [ ] Tables scroll horizontally if needed

### Mobile Forms

- [ ] Keyboard doesn't cover inputs
- [ ] Form submissions work
- [ ] Dropdowns are usable
- [ ] Date pickers work

---

## 🔧 Error Handling

### Network Errors

- [ ] Offline banner appears when disconnected
- [ ] Demo mode activates on API failure
- [ ] "Try Reconnect" button works
- [ ] Error boundaries catch component errors
- [ ] Friendly error messages display

### Form Validation

- [ ] Required field errors display
- [ ] Email format validation works
- [ ] Error messages are helpful
- [ ] Focus moves to first error

---

## ♿ Accessibility (Quick Check)

- [ ] Skip link visible on focus
- [ ] Tab order is logical
- [ ] Focus indicators visible
- [ ] Screen reader announcements work (test with VoiceOver/NVDA)
- [ ] Color contrast adequate (use DevTools audit)
- [ ] No keyboard traps
- [ ] Modals trap focus correctly
- [ ] ARIA labels on icon buttons

---

## 🚀 Performance (Quick Check)

- [ ] Initial page load < 3 seconds
- [ ] Route transitions < 500ms
- [ ] No visible layout shifts
- [ ] Images lazy load
- [ ] Large lists virtualized (no scroll jank)

---

## ✅ Final Sign-Off

| Category           | Status | Tester | Date |
| ------------------ | ------ | ------ | ---- |
| Dashboard          | ⬜     |        |      |
| Triage             | ⬜     |        |      |
| Messages           | ⬜     |        |      |
| Rules              | ⬜     |        |      |
| Subscriptions      | ⬜     |        |      |
| Keyboard Shortcuts | ⬜     |        |      |
| Dark Mode          | ⬜     |        |      |
| Mobile             | ⬜     |        |      |
| Accessibility      | ⬜     |        |      |

**UAT Approved:** ⬜ Yes / ⬜ No

**Notes:**

```

```

---

_Generated by code-puppy 🐶 for Mysa Mail_
