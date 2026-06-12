# Mysa Mail Design System

> "Design is not just what it looks like and feels like. Design is how it works." — Steve Jobs

This document defines the visual language for Mysa Mail. It's the source of truth for maintaining consistency across the entire application.

---

## Table of Contents

1. [Design Philosophy](#1-design-philosophy)
2. [Color Palette](#2-color-palette)
3. [Typography Scale](#3-typography-scale)
4. [Spacing System](#4-spacing-system)
5. [Border Radius](#5-border-radius)
6. [Shadows](#6-shadows)
7. [Icon System](#7-icon-system)
8. [Component Patterns](#8-component-patterns)
9. [Animation Principles](#9-animation-principles)
10. [Iconography Mapping](#10-iconography-mapping)
11. [Implementation Guide](#11-implementation-guide)

---

## 1. Design Philosophy

### Core Principles

#### 1.1 Invisible Design

The best interface is one you don't notice. UI should recede into the background, letting content take center stage. When users accomplish tasks effortlessly without thinking about the interface, we've succeeded.

**In practice:**

- Reduce visual noise to near zero
- Let whitespace do the heavy lifting
- Eliminate unnecessary borders, shadows, and decorative elements
- Use subtle visual cues instead of heavy-handed indicators

#### 1.2 Content-First, Chrome-Minimal

Every pixel devoted to interface chrome is a pixel taken away from content. Mysa Mail exists to help users manage their inbox—the emails themselves should dominate the visual hierarchy.

**In practice:**

- Navigation and controls should feel like whispers, not shouts
- Headers and toolbars should be compact and unobtrusive
- Prioritize information density without sacrificing readability
- Embrace negative space as a design element

#### 1.3 Anticipatory, Not Reactive

Great design anticipates user needs before they arise. Interfaces should guide users toward their goals with gentle nudges rather than demanding attention through alerts and notifications.

**In practice:**

- Progressive disclosure over information overload
- Smart defaults that work for most cases
- Contextual actions that appear when relevant
- Predictive interactions that feel natural

#### 1.4 Every Element Earns Its Place

Question the existence of every element. If it doesn't serve a clear purpose, remove it. If two elements serve similar purposes, consolidate them. Simplicity is the ultimate sophistication.

**In practice:**

- No decorative elements without function
- Consolidate similar actions and indicators
- Prefer fewer, more powerful components over many specialized ones
- Regularly audit and remove unused elements

### Design Mantras

```
"When in doubt, leave it out."
"Make the important things obvious, the rest invisible."
"Complexity is the enemy of execution."
"Perfection is achieved not when there is nothing more to add, but when there is nothing left to take away."
```

---

## 2. Color Palette

Our palette is calm, spa-like, and purposeful. Colors communicate meaning—they're never decorative.
Based on the **Official Mysa Mail Brand Guide**.

### 2.1 Brand Colors (Official)

| Color Name      | Hex       | Usage                                       |
| --------------- | --------- | ------------------------------------------- |
| **Nordic Sage** | `#8FA89B` | Primary brand color, buttons, active states |
| **Spruce Deep** | `#1A3A32` | Wordmark, headings, primary text            |
| **Paper Cream** | `#F7F5EF` | Background, canvas, page base               |
| **Ember Coral** | `#E68A73` | Accent, high-priority (USE SPARINGLY)       |

### 2.2 Background Colors

| Token          | Light Mode                  | Dark Mode                   | Usage                            |
| -------------- | --------------------------- | --------------------------- | -------------------------------- |
| `bg-primary`   | `#FFFFFF`                   | `#141f1b` (Spruce Deep 950) | Main content background          |
| `bg-secondary` | `#F7F5EF` (Paper Cream)     | `#1A3A32` (Spruce Deep 900) | Subtle contrast areas, sidebars  |
| `bg-tertiary`  | `#ede9dd` (Paper Cream 200) | `#2d443d` (Spruce Deep 800) | Input backgrounds, hover states  |
| `bg-elevated`  | `#FFFFFF`                   | `#1A3A32` (Spruce Deep 900) | Cards, modals, elevated surfaces |

#### Dark Mode Philosophy

Our dark mode uses deep Spruce Deep tones—calming forest greens rather than harsh blacks. This creates a spa-like, nature-inspired experience that's easy on the eyes.

### 2.3 Text Colors

| Token            | Light Mode                  | Dark Mode                   | Usage                            |
| ---------------- | --------------------------- | --------------------------- | -------------------------------- |
| `text-primary`   | `#1A3A32` (Spruce Deep)     | `#F7F5EF` (Paper Cream)     | Headlines, important content     |
| `text-secondary` | `#35534a` (Spruce Deep 700) | `#9bbcb0` (Spruce Deep 300) | Body text, descriptions          |
| `text-tertiary`  | `#6f9b8c` (Spruce Deep 400) | `#507f70` (Spruce Deep 500) | Muted text, timestamps, metadata |
| `text-disabled`  | `#cfc4ab` (Paper Cream 400) | `#3f655a` (Spruce Deep 600) | Disabled states                  |

### 2.4 Accent Color (Nordic Sage)

| Token            | Value                       | Usage                              |
| ---------------- | --------------------------- | ---------------------------------- |
| `accent-primary` | `#8FA89B` (Nordic Sage)     | Primary CTAs, active states, links |
| `accent-hover`   | `#6a8a79` (Nordic Sage 500) | Hover state for primary accent     |
| `accent-subtle`  | `#e6ebe8` (Nordic Sage 100) | Selected backgrounds, highlights   |

**Usage Rules:**

- Nordic Sage is calming—use it confidently for primary actions
- Maintain the spa-like aesthetic with muted tones
- Accent guides attention without demanding it

### 2.5 Semantic Colors

| Token            | Light Mode                  | Dark Mode                   | Usage                                     |
| ---------------- | --------------------------- | --------------------------- | ----------------------------------------- |
| `success`        | `#6a8a79` (Nordic Sage 500) | `#8FA89B` (Nordic Sage)     | Success states, confirmations             |
| `success-subtle` | `#e6ebe8` (Nordic Sage 100) | `#323f39` (Nordic Sage 900) | Success backgrounds                       |
| `warning`        | `#E68A73` (Ember Coral)     | `#f6b5a6` (Ember Coral 300) | Warnings, pending states ⚠️ USE SPARINGLY |
| `warning-subtle` | `#fce8e3` (Ember Coral 100) | `#703226` (Ember Coral 900) | Warning backgrounds                       |
| `danger`         | `#c14d35` (Ember Coral 600) | `#E68A73` (Ember Coral)     | Errors, destructive actions               |
| `danger-subtle`  | `#fbd4cb` (Ember Coral 200) | `#863627` (Ember Coral 800) | Error backgrounds                         |

### 2.6 Bucket Colors (Muted, Professional)

These colors identify email buckets/categories. They're deliberately muted to avoid visual noise.

| Bucket               | Light Mode    | Dark Mode     | Hex       |
| -------------------- | ------------- | ------------- | --------- |
| `bucket-primary`     | Muted Blue    | Muted Blue    | `#3B82F6` |
| `bucket-workPrimary`   | Muted Indigo  | Muted Indigo  | `#6366F1` |
| `bucket-work_brand_a`   | Muted Violet  | Muted Violet  | `#8B5CF6` |
| `bucket-workBrandB`  | Muted Pink    | Muted Pink    | `#EC4899` |
| `bucket-work_brand_c`     | Muted Amber   | Muted Amber   | `#D97706` |
| `bucket-automations` | Muted Cyan    | Muted Cyan    | `#06B6D4` |
| `bucket-receipts`    | Muted Emerald | Muted Emerald | `#10B981` |
| `bucket-newsletters` | Muted Slate   | Muted Slate   | `#64748B` |
| `bucket-social`      | Muted Rose    | Muted Rose    | `#F43F5E` |
| `bucket-personal`    | Muted Teal    | Muted Teal    | `#14B8A6` |
| `bucket-urgent`      | Muted Red     | Muted Red     | `#EF4444` |
| `bucket-action`      | Muted Orange  | Muted Orange  | `#F97316` |

**Bucket Color Usage:**

- Use at 10% opacity for backgrounds
- Full color only for small indicators (dots, thin borders)
- Never use full saturation bucket colors for large areas

### 2.7 Border Colors

| Token              | Light Mode                  | Dark Mode                   | Usage           |
| ------------------ | --------------------------- | --------------------------- | --------------- |
| `border-primary`   | `#cfc4ab` (Paper Cream 400) | `#3f655a` (Spruce Deep 600) | Primary borders |
| `border-secondary` | `#e0d9c8` (Paper Cream 300) | `#35534a` (Spruce Deep 700) | Subtle dividers |
| `border-focus`     | `#8FA89B` (Nordic Sage)     | `#8FA89B` (Nordic Sage)     | Focus rings     |

---

## 3. Typography Scale

### Font Stack

```css
/* Display / Wordmark (serif) */
font-family: 'DM Serif Display', Georgia, 'Times New Roman', serif;

/* Primary UI (sans-serif) */
font-family:
	'Inter',
	ui-sans-serif,
	system-ui,
	-apple-system,
	sans-serif;

/* Fallback (for Apple devices) */
font-family:
	'SF Pro Display',
	'SF Pro Text',
	-apple-system,
	BlinkMacSystemFont,
	sans-serif;

/* Monospace (code) */
font-family: 'JetBrains Mono', 'SF Mono', 'Fira Code', ui-monospace, monospace;
```

**Typography Usage:**

- **DM Serif Display**: Use for the Mysa Mail wordmark/logo and large display headings
- **Inter**: Use for all UI text, body copy, buttons, labels, etc.

### Type Scale

| Token      | Size | Line Height | Letter Spacing | Weight         | Usage                                |
| ---------- | ---- | ----------- | -------------- | -------------- | ------------------------------------ |
| `display`  | 36px | 44px (1.22) | -0.025em       | 600 (semibold) | Hero headings, empty states          |
| `title`    | 24px | 32px (1.33) | -0.02em        | 600 (semibold) | Page titles, modal headers           |
| `headline` | 18px | 28px (1.55) | -0.015em       | 500 (medium)   | Section headers, card titles         |
| `body`     | 15px | 24px (1.6)  | normal         | 400 (regular)  | Primary body text                    |
| `body-sm`  | 14px | 22px (1.57) | normal         | 400 (regular)  | Secondary body text                  |
| `caption`  | 13px | 20px (1.54) | 0.01em         | 400 (regular)  | Timestamps, metadata, help text      |
| `overline` | 11px | 16px (1.45) | 0.05em         | 500 (medium)   | Labels, category markers (UPPERCASE) |

### CSS Implementation

```css
/* Typography tokens */
.text-display {
	font-size: 36px;
	line-height: 44px;
	letter-spacing: -0.025em;
	font-weight: 600;
}

.text-title {
	font-size: 24px;
	line-height: 32px;
	letter-spacing: -0.02em;
	font-weight: 600;
}

.text-headline {
	font-size: 18px;
	line-height: 28px;
	letter-spacing: -0.015em;
	font-weight: 500;
}

.text-body {
	font-size: 15px;
	line-height: 24px;
	letter-spacing: normal;
	font-weight: 400;
}

.text-body-sm {
	font-size: 14px;
	line-height: 22px;
	letter-spacing: normal;
	font-weight: 400;
}

.text-caption {
	font-size: 13px;
	line-height: 20px;
	letter-spacing: 0.01em;
	font-weight: 400;
}

.text-overline {
	font-size: 11px;
	line-height: 16px;
	letter-spacing: 0.05em;
	font-weight: 500;
	text-transform: uppercase;
}
```

### Typography Rules

1. **Never use more than 2 weights on a single screen** (400 + 500, or 400 + 600)
2. **Limit font sizes to the scale** — no arbitrary sizes
3. **Use negative letter-spacing for headlines** — tighter tracking looks more refined
4. **Positive letter-spacing for small caps/overlines** — improves legibility at small sizes

---

## 4. Spacing System

Our spacing system uses a 4px base unit for precise control and mathematical harmony.

### Spacing Scale

| Token      | Value | Usage                                    |
| ---------- | ----- | ---------------------------------------- |
| `space-0`  | 0px   | Reset                                    |
| `space-1`  | 4px   | Tight: icon padding, inline spacing      |
| `space-2`  | 8px   | Compact: button padding, list gaps       |
| `space-3`  | 12px  | Default: input padding, card content gap |
| `space-4`  | 16px  | Standard: section gaps, card padding     |
| `space-5`  | 20px  | -                                        |
| `space-6`  | 24px  | Comfortable: larger gaps                 |
| `space-8`  | 32px  | Generous: section separations            |
| `space-10` | 40px  | -                                        |
| `space-12` | 48px  | Spacious: major sections                 |
| `space-16` | 64px  | Page-level spacing                       |
| `space-24` | 96px  | Hero sections, large empty states        |

### Spacing Principles

1. **Use larger spacing liberally** — whitespace is not wasted space
2. **Group related items closely** — spacing communicates relationships
3. **Be consistent** — same spacing for same relationship types
4. **Prefer multiples of 8** — for major layout decisions (8, 16, 24, 32, 48, 64)

### Common Spacing Applications

```
Card padding:           space-4 (16px) to space-6 (24px)
Button padding:         space-2 (8px) vertical, space-4 (16px) horizontal
Input padding:          space-3 (12px)
List item gap:          space-2 (8px) to space-3 (12px)
Section gap:            space-8 (32px) to space-12 (48px)
Page margin:            space-6 (24px) to space-8 (32px)
Icon-to-text gap:       space-2 (8px)
```

---

## 5. Border Radius

Our approach to roundness follows the **Official Mysa Mail Brand Guide**: softer, spa-like corners that feel warm and inviting.

### Radius Scale (Per Brand Guide)

| Token            | Value  | Usage                                     |
| ---------------- | ------ | ----------------------------------------- |
| `radius-none`    | 0px    | Sharp edges where intentional             |
| `radius-sm`      | 10px   | Small UI elements: badges, tags, tooltips |
| `radius-DEFAULT` | 12px   | Standard UI: inputs, buttons, dropdowns   |
| `radius-lg`      | 16px   | Cards, containers                         |
| `radius-xl`      | 20px   | Large cards, modals                       |
| `radius-2xl`     | 24px   | Hero sections (rare)                      |
| `radius-full`    | 9999px | Avatars, circular buttons                 |

### Radius Rules

1. **Default to 12px** — our standard radius for most components
2. **10-12px for small UI** — inputs, buttons, badges per brand guide
3. **16-20px for cards** — softer, warmer containers per brand guide
4. **Full radius only for circles** — avatars, round icon buttons

### Component Radius Reference

```
Small UI (10-12px):
  Badges/Tags:            radius-sm (10px)
  Inputs:                 radius-DEFAULT (12px)
  Buttons:                radius-DEFAULT (12px)
  Dropdowns:              radius-DEFAULT (12px)
  Tooltips:               radius-sm (10px)

Cards (16-20px):
  Cards:                  radius-lg (16px)
  Modals:                 radius-xl (20px)
  Large containers:       radius-lg (16px) to radius-xl (20px)

Circular:
  Avatars:                radius-full
```

---

## 6. Shadows

Our shadows are almost imperceptible — they suggest depth without drawing attention.

### Shadow Scale

| Token         | Value                                                                 | Usage                             |
| ------------- | --------------------------------------------------------------------- | --------------------------------- |
| `shadow-none` | none                                                                  | Flat elements, dark mode defaults |
| `shadow-xs`   | `0 1px 2px rgba(0,0,0,0.04)`                                          | Subtle lift                       |
| `shadow-sm`   | `0 1px 3px rgba(0,0,0,0.05), 0 1px 2px rgba(0,0,0,0.03)`              | Cards, buttons                    |
| `shadow-md`   | `0 4px 6px -1px rgba(0,0,0,0.05), 0 2px 4px -2px rgba(0,0,0,0.03)`    | Dropdowns, elevated cards         |
| `shadow-lg`   | `0 10px 15px -3px rgba(0,0,0,0.05), 0 4px 6px -4px rgba(0,0,0,0.03)`  | Modals, popovers                  |
| `shadow-xl`   | `0 20px 25px -5px rgba(0,0,0,0.05), 0 8px 10px -6px rgba(0,0,0,0.03)` | Floating elements                 |

### Dark Mode Shadows

In dark mode, shadows are even more subtle or replaced with borders:

```css
/* Dark mode shadow adjustments */
.dark {
	--shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.2), 0 1px 2px rgba(0, 0, 0, 0.15);
	--shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.25), 0 2px 4px -2px rgba(0, 0, 0, 0.2);
	--shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -4px rgba(0, 0, 0, 0.25);
}
```

### Shadow Rules

1. **When in doubt, no shadow** — rely on spacing and subtle borders
2. **Lower opacity in light mode** (0.03-0.05) — shadows should be barely visible
3. **Prefer borders in dark mode** — shadows are less effective on dark backgrounds
4. **Only use shadow-lg and above for overlays** — modals, popovers, dropdowns

---

## 7. Icon System

### Icon Library

We use **Lucide Icons** exclusively. Lucide is the community fork of Feather Icons with a broader icon set.

```bash
npm install lucide-svelte
```

### Icon Styling

| Property     | Value                          |
| ------------ | ------------------------------ |
| Stroke Width | 1.5px (thinner = more elegant) |
| Default Size | 20px                           |
| Size Scale   | 16px, 20px, 24px               |

### Icon Sizes

| Token     | Size | Usage                                     |
| --------- | ---- | ----------------------------------------- |
| `icon-sm` | 16px | Inline icons, badges, compact UI          |
| `icon-md` | 20px | Default, buttons, navigation              |
| `icon-lg` | 24px | Headers, empty states, feature highlights |

### Icon Usage Rules

1. **Use 1.5px stroke width** — the default 2px is too heavy for our aesthetic
2. **Always pair icons with text** for clarity (except for well-known icons like search, close)
3. **Maintain consistent visual weight** across icon sets
4. **Use icon-md (20px) by default** — scale up or down only when necessary

### Icon Implementation (Svelte)

```svelte
<script>
	import { Home, Inbox, Zap, Search } from 'lucide-svelte';
</script>

<!-- Standard usage -->
<Home size={20} strokeWidth={1.5} />

<!-- With custom class -->
<Inbox size={20} strokeWidth={1.5} class="text-text-secondary" />
```

---

## 8. Component Patterns

### 8.1 Cards

Cards use minimal chrome, relying on spacing and subtle borders.

```svelte
<!-- Clean Card -->
<div class="bg-bg-elevated border border-border-primary rounded-md p-4">
	<!-- Content -->
</div>

<!-- Borderless Card (relies on background contrast) -->
<div class="bg-bg-secondary rounded-md p-4">
	<!-- Content -->
</div>
```

**Card Rules:**

- Prefer subtle border over shadow
- Use consistent padding (16px or 24px)
- No hover effects unless interactive
- Group related cards with consistent spacing (12-16px gap)

### 8.2 Buttons

#### Button Hierarchy

| Type            | Usage                 | Style                   |
| --------------- | --------------------- | ----------------------- |
| **Primary**     | Main CTA (1 per view) | Accent bg, white text   |
| **Secondary**   | Secondary actions     | Subtle bg, primary text |
| **Ghost**       | Tertiary actions      | Transparent, text only  |
| **Destructive** | Dangerous actions     | Danger color            |

#### Button Specifications

```css
/* Base button */
.btn {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	gap: 8px;
	padding: 8px 16px;
	font-size: 14px;
	font-weight: 500;
	line-height: 20px;
	border-radius: 8px;
	transition: all 150ms ease;
}

/* Primary */
.btn-primary {
	background: #2563eb;
	color: white;
}
.btn-primary:hover {
	background: #1d4ed8;
}

/* Secondary */
.btn-secondary {
	background: var(--bg-tertiary);
	color: var(--text-primary);
}
.btn-secondary:hover {
	background: var(--bg-secondary);
}

/* Ghost */
.btn-ghost {
	background: transparent;
	color: var(--text-secondary);
}
.btn-ghost:hover {
	background: var(--bg-tertiary);
	color: var(--text-primary);
}

/* Destructive */
.btn-destructive {
	background: var(--danger);
	color: white;
}
```

#### Button Sizes

| Size | Padding   | Font Size | Height |
| ---- | --------- | --------- | ------ |
| `sm` | 6px 12px  | 13px      | 32px   |
| `md` | 8px 16px  | 14px      | 36px   |
| `lg` | 10px 20px | 15px      | 40px   |

### 8.3 Inputs

```css
.input {
	width: 100%;
	padding: 10px 12px;
	font-size: 15px;
	line-height: 24px;
	background: var(--bg-tertiary);
	border: 1px solid var(--border-primary);
	border-radius: 6px;
	color: var(--text-primary);
	transition:
		border-color 150ms ease,
		box-shadow 150ms ease;
}

.input:focus {
	outline: none;
	border-color: var(--accent-primary);
	box-shadow: 0 0 0 3px var(--accent-subtle);
}

.input::placeholder {
	color: var(--text-tertiary);
}
```

**Input Rules:**

- Thin borders (1px)
- Generous padding for easy touch targets
- Clear focus states with subtle ring
- Labels above inputs, not inside

### 8.4 Lists

Lists rely on spacing to create separation, with minimal or no dividers.

```svelte
<!-- No-divider list -->
<ul class="space-y-2">
	<li class="p-3 rounded-md hover:bg-bg-secondary transition-colors">Item content</li>
</ul>

<!-- Subtle divider list -->
<ul class="divide-y divide-border-secondary">
	<li class="py-3">Item content</li>
</ul>
```

**List Rules:**

- Prefer spacing over dividers
- If using dividers, use `border-secondary` (barely visible)
- Interactive lists get subtle hover states
- Consistent padding within list items

### 8.5 Modals

```svelte
<!-- Modal overlay -->
<div class="fixed inset-0 bg-black/40 backdrop-blur-sm z-50">
	<!-- Modal container -->
	<div
		class="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2
              w-full max-w-md bg-bg-elevated rounded-lg shadow-lg
              border border-border-primary p-6"
	>
		<!-- Header -->
		<div class="flex items-center justify-between mb-4">
			<h2 class="text-title">Modal Title</h2>
			<button class="btn-ghost p-2 -m-2">
				<X size={20} strokeWidth={1.5} />
			</button>
		</div>

		<!-- Content -->
		<div class="text-body text-text-secondary mb-6">Modal content goes here.</div>

		<!-- Actions -->
		<div class="flex justify-end gap-3">
			<button class="btn-ghost">Cancel</button>
			<button class="btn-primary">Confirm</button>
		</div>
	</div>
</div>
```

**Modal Rules:**

- Subtle backdrop blur (not heavy)
- Clean, minimal header with close button
- Actions right-aligned, primary action last
- Max width constraints (sm: 400px, md: 500px, lg: 600px)

### 8.6 Badges & Tags

```css
.badge {
	display: inline-flex;
	align-items: center;
	padding: 2px 8px;
	font-size: 12px;
	font-weight: 500;
	line-height: 18px;
	border-radius: 8px;
	background: var(--bg-tertiary);
	color: var(--text-secondary);
}

/* Colored badge (bucket) */
.badge-bucket {
	background: var(--bucket-color-subtle); /* 10% opacity */
	color: var(--bucket-color);
}
```

### 8.7 Empty States

```svelte
<div class="flex flex-col items-center justify-center py-16 px-6 text-center">
	<div class="w-12 h-12 rounded-full bg-bg-tertiary flex items-center justify-center mb-4">
		<Inbox size={24} strokeWidth={1.5} class="text-text-tertiary" />
	</div>
	<h3 class="text-headline text-text-primary mb-2">No emails yet</h3>
	<p class="text-body text-text-secondary max-w-sm">
		When you receive emails, they'll appear here.
	</p>
</div>
```

---

## 9. Animation Principles

### Core Values

1. **Purposeful** — animations communicate state changes, not decoration
2. **Swift** — users shouldn't wait for animations to complete
3. **Subtle** — barely noticeable, almost subliminal
4. **Consistent** — same animations for same interaction types

### Duration Scale

| Token               | Duration | Usage                       |
| ------------------- | -------- | --------------------------- |
| `duration-instant`  | 0ms      | Immediate state changes     |
| `duration-fast`     | 100ms    | Micro-interactions, ripples |
| `duration-normal`   | 150ms    | Hovers, focus states        |
| `duration-moderate` | 200ms    | Reveals, small transitions  |
| `duration-slow`     | 250ms    | Complex transitions, modals |
| `duration-slower`   | 300ms    | Page transitions (rare)     |

### Easing Functions

| Token          | Value                          | Usage                     |
| -------------- | ------------------------------ | ------------------------- |
| `ease-default` | `cubic-bezier(0.4, 0, 0.2, 1)` | Default, most transitions |
| `ease-in`      | `cubic-bezier(0.4, 0, 1, 1)`   | Elements exiting          |
| `ease-out`     | `cubic-bezier(0, 0, 0.2, 1)`   | Elements entering         |
| `ease-in-out`  | `cubic-bezier(0.4, 0, 0.2, 1)` | Elements moving           |

### Common Animations

```css
/* Fade in */
@keyframes fadeIn {
	from {
		opacity: 0;
	}
	to {
		opacity: 1;
	}
}

/* Slide up (for toasts, modals) */
@keyframes slideUp {
	from {
		opacity: 0;
		transform: translateY(8px);
	}
	to {
		opacity: 1;
		transform: translateY(0);
	}
}

/* Scale in (for modals, popovers) */
@keyframes scaleIn {
	from {
		opacity: 0;
		transform: scale(0.95);
	}
	to {
		opacity: 1;
		transform: scale(1);
	}
}

/* Subtle hover lift */
.hover-lift {
	transition: transform 150ms ease;
}
.hover-lift:hover {
	transform: translateY(-1px);
}
```

### Animation Rules

1. **No bounce or overshoot** — feels unprofessional
2. **No spinning or pulsing logos** — distracting
3. **Respect reduced motion preferences** — always check `prefers-reduced-motion`
4. **Stagger multi-element animations** — 30-50ms delay between items

### Reduced Motion Support

```css
@media (prefers-reduced-motion: reduce) {
	*,
	*::before,
	*::after {
		animation-duration: 0.01ms !important;
		animation-iteration-count: 1 !important;
		transition-duration: 0.01ms !important;
	}
}
```

---

## 10. Iconography Mapping

Replace emojis with Lucide icons for a professional, consistent look.

### Navigation & System

| Emoji | Lucide Icon | Import Name | Notes                     |
| ----- | ----------- | ----------- | ------------------------- |
| 🏠    | Home        | `Home`      | Home/Dashboard            |
| 📥    | Inbox       | `Inbox`     | Inbox view                |
| ⚡    | Zap         | `Zap`       | Quick actions, automation |
| 🔍    | Search      | `Search`    | Search functionality      |
| ⚙️    | Settings    | `Settings`  | Settings/preferences      |
| 📊    | BarChart3   | `BarChart3` | Analytics/stats           |
| 🔔    | Bell        | `Bell`      | Notifications             |
| 👤    | User        | `User`      | Profile/account           |
| 🚪    | LogOut      | `LogOut`    | Sign out                  |
| ☀️    | Sun         | `Sun`       | Light mode                |
| 🌙    | Moon        | `Moon`      | Dark mode                 |

### Email & Communication

| Emoji | Lucide Icon | Import Name | Notes            |
| ----- | ----------- | ----------- | ---------------- |
| 📬    | Mail        | `Mail`      | Generic email    |
| ✉️    | MailOpen    | `MailOpen`  | Read email       |
| 📧    | Send        | `Send`      | Send/compose     |
| ↩️    | Reply       | `Reply`     | Reply            |
| ↪️    | Forward     | `Forward`   | Forward          |
| 📎    | Paperclip   | `Paperclip` | Attachments      |
| ⭐    | Star        | `Star`      | Starred/favorite |
| 🗑️    | Trash2      | `Trash2`    | Delete           |
| 📁    | Folder      | `Folder`    | Folders          |
| 🏷️    | Tag         | `Tag`       | Labels/tags      |

### Business & Categories

| Emoji | Lucide Icon  | Import Name    | Notes                          |
| ----- | ------------ | -------------- | ------------------------------ |
| 🏢    | Building2    | `Building2`    | Business/company               |
| 🐕    | Building     | `Building`     | Generic business (no dog icon) |
| 📋    | FileText     | `FileText`     | Documents                      |
| 📰    | Newspaper    | `Newspaper`    | Newsletters                    |
| 🤖    | Bot          | `Bot`          | Automation/AI                  |
| 🧾    | Receipt      | `Receipt`      | Receipts/invoices              |
| 👥    | Users        | `Users`        | Team/people                    |
| 📜    | ScrollText   | `ScrollText`   | Legal/terms                    |
| 💼    | Briefcase    | `Briefcase`    | Work/professional              |
| 🛒    | ShoppingCart | `ShoppingCart` | Commerce/orders                |

### Status & Priority

| Emoji | Lucide Icon   | Import Name     | Notes            |
| ----- | ------------- | --------------- | ---------------- |
| 🔥    | AlertTriangle | `AlertTriangle` | Urgent/important |
| 🎯    | Target        | `Target`        | Focus/priority   |
| ✨    | CheckCircle2  | `CheckCircle2`  | Success/done     |
| ⏰    | Clock         | `Clock`         | Time-sensitive   |
| ⚠️    | AlertCircle   | `AlertCircle`   | Warning          |
| ❌    | XCircle       | `XCircle`       | Error/failed     |
| ℹ️    | Info          | `Info`          | Information      |
| 🔒    | Lock          | `Lock`          | Security/private |
| 🔓    | Unlock        | `Unlock`        | Unlocked/public  |

### Actions & UI

| Emoji | Lucide Icon    | Import Name      | Notes                   |
| ----- | -------------- | ---------------- | ----------------------- |
| ➕    | Plus           | `Plus`           | Add/create              |
| ✏️    | Pencil         | `Pencil`         | Edit                    |
| 👁️    | Eye            | `Eye`            | View/preview            |
| 👁️‍🗨️    | EyeOff         | `EyeOff`         | Hide                    |
| 📋    | Copy           | `Copy`           | Copy to clipboard       |
| ✓     | Check          | `Check`          | Confirm/select          |
| ✗     | X              | `X`              | Close/cancel            |
| ⋯     | MoreHorizontal | `MoreHorizontal` | More options            |
| ⋮     | MoreVertical   | `MoreVertical`   | More options (vertical) |
| ↗️    | ExternalLink   | `ExternalLink`   | Open external           |
| 🔄    | RefreshCw      | `RefreshCw`      | Refresh/sync            |
| ⬇️    | Download       | `Download`       | Download                |
| ⬆️    | Upload         | `Upload`         | Upload                  |
| ◀     | ChevronLeft    | `ChevronLeft`    | Back/previous           |
| ▶     | ChevronRight   | `ChevronRight`   | Next                    |
| ▲     | ChevronUp      | `ChevronUp`      | Expand up               |
| ▼     | ChevronDown    | `ChevronDown`    | Collapse/dropdown       |
| ↑     | ArrowUp        | `ArrowUp`        | Sort ascending          |
| ↓     | ArrowDown      | `ArrowDown`      | Sort descending         |

### Usage Example (Svelte)

```svelte
<script>
	import { Home, Inbox, Mail, Settings, Search, Plus, Check, X, ChevronDown } from 'lucide-svelte';
</script>

<!-- Navigation item -->
<a
	href="/inbox"
	class="flex items-center gap-2 px-3 py-2 text-text-secondary hover:text-text-primary"
>
	<Inbox size={20} strokeWidth={1.5} />
	<span>Inbox</span>
</a>

<!-- Button with icon -->
<button class="btn-primary">
	<Plus size={20} strokeWidth={1.5} />
	Compose
</button>

<!-- Icon-only button -->
<button class="btn-ghost p-2" aria-label="Close">
	<X size={20} strokeWidth={1.5} />
</button>
```

---

## 11. Implementation Guide

### Tailwind Config Updates

Add these tokens to your `tailwind.config.js`:

```javascript
// tailwind.config.js
export default {
	theme: {
		extend: {
			colors: {
				bg: {
					primary: 'var(--bg-primary)',
					secondary: 'var(--bg-secondary)',
					tertiary: 'var(--bg-tertiary)',
					elevated: 'var(--bg-elevated)'
				},
				text: {
					primary: 'var(--text-primary)',
					secondary: 'var(--text-secondary)',
					tertiary: 'var(--text-tertiary)',
					disabled: 'var(--text-disabled)'
				},
				accent: {
					primary: '#2563EB',
					hover: '#1D4ED8',
					subtle: 'rgba(37, 99, 235, 0.1)'
				},
				border: {
					primary: 'var(--border-primary)',
					secondary: 'var(--border-secondary)',
					focus: '#2563EB'
				},
				success: {
					DEFAULT: '#059669',
					subtle: 'rgba(5, 150, 105, 0.1)'
				},
				warning: {
					DEFAULT: '#D97706',
					subtle: 'rgba(217, 119, 6, 0.1)'
				},
				danger: {
					DEFAULT: '#DC2626',
					subtle: 'rgba(220, 38, 38, 0.1)'
				},
				// Bucket colors
				bucket: {
					primary: '#3B82F6',
					workPrimary: '#6366F1',
					work_brand_a: '#8B5CF6',
					workBrandB: '#EC4899',
					work_brand_c: '#D97706',
					automations: '#06B6D4',
					receipts: '#10B981',
					newsletters: '#64748B',
					social: '#F43F5E',
					personal: '#14B8A6',
					urgent: '#EF4444',
					action: '#F97316'
				}
			},
			fontFamily: {
				sans: ['Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'sans-serif'],
				mono: ['JetBrains Mono', 'SF Mono', 'Fira Code', 'ui-monospace', 'monospace']
			},
			fontSize: {
				display: ['36px', { lineHeight: '44px', letterSpacing: '-0.025em', fontWeight: '600' }],
				title: ['24px', { lineHeight: '32px', letterSpacing: '-0.02em', fontWeight: '600' }],
				headline: ['18px', { lineHeight: '28px', letterSpacing: '-0.015em', fontWeight: '500' }],
				body: ['15px', { lineHeight: '24px', fontWeight: '400' }],
				'body-sm': ['14px', { lineHeight: '22px', fontWeight: '400' }],
				caption: ['13px', { lineHeight: '20px', letterSpacing: '0.01em', fontWeight: '400' }],
				overline: ['11px', { lineHeight: '16px', letterSpacing: '0.05em', fontWeight: '500' }]
			},
			spacing: {
				0: '0px',
				1: '4px',
				2: '8px',
				3: '12px',
				4: '16px',
				5: '20px',
				6: '24px',
				8: '32px',
				10: '40px',
				12: '48px',
				16: '64px',
				24: '96px'
			},
			borderRadius: {
				none: '0px',
				sm: '10px', // Small UI elements (brand guide: 10-12px)
				DEFAULT: '12px', // Standard UI
				md: '12px',
				lg: '16px', // Cards (brand guide: 16-20px)
				xl: '20px', // Large cards, modals
				'2xl': '24px',
				full: '9999px'
			},
			boxShadow: {
				xs: '0 1px 2px rgba(0,0,0,0.04)',
				sm: '0 1px 3px rgba(0,0,0,0.05), 0 1px 2px rgba(0,0,0,0.03)',
				DEFAULT: '0 1px 3px rgba(0,0,0,0.05), 0 1px 2px rgba(0,0,0,0.03)',
				md: '0 4px 6px -1px rgba(0,0,0,0.05), 0 2px 4px -2px rgba(0,0,0,0.03)',
				lg: '0 10px 15px -3px rgba(0,0,0,0.05), 0 4px 6px -4px rgba(0,0,0,0.03)',
				xl: '0 20px 25px -5px rgba(0,0,0,0.05), 0 8px 10px -6px rgba(0,0,0,0.03)'
			},
			transitionDuration: {
				instant: '0ms',
				fast: '100ms',
				normal: '150ms',
				moderate: '200ms',
				slow: '250ms',
				slower: '300ms'
			},
			transitionTimingFunction: {
				DEFAULT: 'cubic-bezier(0.4, 0, 0.2, 1)',
				in: 'cubic-bezier(0.4, 0, 1, 1)',
				out: 'cubic-bezier(0, 0, 0.2, 1)',
				'in-out': 'cubic-bezier(0.4, 0, 0.2, 1)'
			}
		}
	}
};
```

### CSS Variables (app.css)

```css
:root {
	/* Backgrounds */
	--bg-primary: #ffffff;
	--bg-secondary: #fafbfc;
	--bg-tertiary: #f4f5f7;
	--bg-elevated: #ffffff;

	/* Text */
	--text-primary: #111827;
	--text-secondary: #6b7280;
	--text-tertiary: #9ca3af;
	--text-disabled: #d1d5db;

	/* Borders */
	--border-primary: #e5e7eb;
	--border-secondary: #f3f4f6;
}

.dark {
	/* Backgrounds */
	--bg-primary: #09090b;
	--bg-secondary: #18181b;
	--bg-tertiary: #27272a;
	--bg-elevated: #1f1f23;

	/* Text */
	--text-primary: #f9fafb;
	--text-secondary: #9ca3af;
	--text-tertiary: #6b7280;
	--text-disabled: #4b5563;

	/* Borders */
	--border-primary: #27272a;
	--border-secondary: #1f1f23;
}
```

---

## Quick Reference Card

```
┌─────────────────────────────────────────────────────────────┐
│                    EMAIL BRAIN DESIGN SYSTEM                │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  COLORS                     TYPOGRAPHY                      │
│  ───────                    ──────────                      │
│  Accent: #2563EB           Display: 36/44 -0.025em 600     │
│  Success: #059669          Title: 24/32 -0.02em 600        │
│  Warning: #D97706          Headline: 18/28 -0.015em 500    │
│  Danger: #DC2626           Body: 15/24 normal 400          │
│                            Caption: 13/20 0.01em 400       │
│                            Overline: 11/16 0.05em 500 UC   │
│                                                             │
│  SPACING                    RADIUS (Brand Guide)            │
│  ───────                    ──────────────────              │
│  4, 8, 12, 16, 24,         Small UI: 10-12px               │
│  32, 48, 64, 96            Cards: 16-20px                  │
│  Base unit: 4px            sm: 10px, DEFAULT: 12px         │
│                            lg: 16px, xl: 20px              │
│                            Full: 9999px                     │
│                                                             │
│  ANIMATIONS                 ICONS                           │
│  ──────────                 ─────                           │
│  Fast: 100ms               Library: Lucide                 │
│  Normal: 150ms             Stroke: 1.5px                   │
│  Moderate: 200ms           Sizes: 16, 20, 24px             │
│  Slow: 250ms               Default: 20px                   │
│  Easing: cubic-bezier                                       │
│  (0.4, 0, 0.2, 1)                                           │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Changelog

| Version | Date | Changes                        |
| ------- | ---- | ------------------------------ |
| 1.0.0   | 2024 | Initial design system document |

---

_This document is the source of truth for Mysa Mail's visual design. When in doubt, refer back here. When proposing changes, update this document first._
