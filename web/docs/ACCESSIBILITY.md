# Mysa Mail Accessibility (a11y) Guide

This document outlines the accessibility features, patterns, and best practices used in Mysa Mail. Our goal is to make the application usable by everyone, regardless of ability.

## 🎯 Core Principles

1. **Perceivable**: Information must be presentable in ways all users can perceive
2. **Operable**: UI components must be operable by all users
3. **Understandable**: Information and UI operation must be understandable
4. **Robust**: Content must be robust enough for diverse user agents

## 🛠️ Accessibility Utilities

### Location: `$lib/utils/a11y.ts`

#### Screen Reader Announcements

```typescript
import { announceToScreenReader } from '$lib/utils/a11y';

// Polite announcement (waits for user to finish current activity)
announceToScreenReader('3 items selected');

// Assertive announcement (interrupts immediately - use sparingly!)
announceToScreenReader('Error: Form submission failed', 'assertive');
```

#### Focus Trapping (for modals/dialogs)

```typescript
import { trapFocus } from '$lib/utils/a11y';

onMount(() => {
	const trap = trapFocus(modalElement, {
		initialFocus: firstInput,
		returnFocusTo: triggerButton,
		escapeDeactivates: true,
		onEscape: closeModal
	});

	return () => trap.deactivate();
});
```

#### Unique ID Generation

```typescript
import { generateId } from '$lib/utils/a11y';

// For ARIA relationships
const labelId = generateId('label'); // "label-1-a3f2b"
const inputId = generateId('input'); // "input-2-b4c5d"
```

#### Reduced Motion Detection

```typescript
import { prefersReducedMotion, watchReducedMotion, safeTransitionDuration } from '$lib/utils/a11y';

// One-time check
if (prefersReducedMotion()) {
	// Skip animations
}

// Reactive subscription
const unsubscribe = watchReducedMotion((prefers) => {
	transitionDuration = prefers ? 0 : 200;
});

// Convenience helper
const duration = safeTransitionDuration(200); // Returns 0 or 200
```

#### Roving Tabindex (for toolbars, menus, etc.)

```typescript
import { createRovingTabindex } from '$lib/utils/a11y';

onMount(() => {
	const roving = createRovingTabindex(toolbarElement, {
		itemSelector: 'button',
		orientation: 'horizontal',
		wrap: true
	});

	return () => roving.destroy();
});
```

## 🧩 Accessibility Components

### ScreenReaderOnly

Visually hidden content that remains accessible to screen readers.

```svelte
<script>
	import { ScreenReaderOnly } from '$lib/components/shared';
</script>

<button>
	<IconTrash />
	<ScreenReaderOnly>Delete item</ScreenReaderOnly>
</button>
```

### LiveRegion

ARIA live region for dynamic announcements.

```svelte
<script>
	import { LiveRegion } from '$lib/components/shared';
	let status = '';
</script>

<LiveRegion message={status} politeness="polite" />
```

### SkipLink

"Skip to main content" link for keyboard users.

```svelte
<script>
	import { SkipLink } from '$lib/components/shared';
</script>

<SkipLink
	href="#main-content"
	text="Skip to main content"
	additionalLinks={[{ href: '#sidebar-nav', text: 'Skip to navigation' }]}
/>
```

## ⌨️ Keyboard Navigation

### Global Shortcuts

| Shortcut       | Action                  |
| -------------- | ----------------------- |
| `Cmd/Ctrl + K` | Open command palette    |
| `[`            | Toggle sidebar          |
| `Escape`       | Close modals/dropdowns  |
| `Cmd/Ctrl + Z` | Undo last action        |
| `?`            | Show keyboard shortcuts |

### List Navigation (Inbox, Triage, etc.)

| Shortcut        | Action                |
| --------------- | --------------------- |
| `j` / `↓`       | Move to next item     |
| `k` / `↑`       | Move to previous item |
| `Enter` / `o`   | Open selected item    |
| `Space` / `x`   | Toggle selection      |
| `Shift + Click` | Range select          |
| `Cmd/Ctrl + A`  | Select all            |

### Triage-Specific

| Shortcut | Action                 |
| -------- | ---------------------- |
| `a`      | Approve classification |
| `r`      | Reclassify             |
| `s`      | Skip/defer             |

### Modal/Dialog

| Shortcut      | Action                   |
| ------------- | ------------------------ |
| `Tab`         | Move to next element     |
| `Shift + Tab` | Move to previous element |
| `Escape`      | Close dialog             |
| `Enter`       | Confirm/submit           |

## 🎨 ARIA Patterns Used

### Dialog/Modal

```html
<div role="dialog" aria-modal="true" aria-labelledby="title-id" aria-describedby="desc-id">
	<h2 id="title-id">Dialog Title</h2>
	<p id="desc-id">Dialog description...</p>
</div>
```

### Listbox (Dropdown)

```html
<button aria-haspopup="listbox" aria-expanded="true" aria-controls="listbox-id">
	Select option
</button>
<ul id="listbox-id" role="listbox" aria-activedescendant="option-2">
	<li id="option-1" role="option" aria-selected="false">Option 1</li>
	<li id="option-2" role="option" aria-selected="true">Option 2</li>
</ul>
```

### Tab Panel

```html
<div role="tablist" aria-label="Settings tabs">
	<button role="tab" id="tab-1" aria-selected="true" aria-controls="panel-1">Tab 1</button>
	<button role="tab" id="tab-2" aria-selected="false" aria-controls="panel-2" tabindex="-1">
		Tab 2
	</button>
</div>
<div role="tabpanel" id="panel-1" aria-labelledby="tab-1">...</div>
```

### Navigation

```html
<nav id="sidebar-nav" aria-label="Main navigation">
	<ul>
		<li><a href="/" aria-current="page">Dashboard</a></li>
		<li><a href="/inbox">Inbox</a></li>
	</ul>
</nav>
```

### Live Regions

```html
<!-- For success/info messages -->
<div role="status" aria-live="polite" aria-atomic="true">3 items moved</div>

<!-- For error messages -->
<div role="alert" aria-live="assertive" aria-atomic="true">Error: Failed to save</div>
```

## ✅ Component Checklist

### Buttons & Interactive Elements

- [ ] All buttons have accessible names (text or `aria-label`)
- [ ] Icon-only buttons have `aria-label`
- [ ] Disabled states use `aria-disabled` in addition to `disabled`
- [ ] Focus indicator visible (use `focus-visible:ring-*`)
- [ ] Touch targets minimum 44x44px

### Forms

- [ ] All inputs have associated `<label>` elements
- [ ] Required fields marked with `aria-required="true"`
- [ ] Error messages linked with `aria-describedby`
- [ ] Form validation announced to screen readers
- [ ] Autocomplete attributes where appropriate

### Modals & Dialogs

- [ ] `role="dialog"` and `aria-modal="true"`
- [ ] `aria-labelledby` pointing to title
- [ ] Focus trapped inside modal
- [ ] Focus returns to trigger on close
- [ ] Escape key closes modal
- [ ] Background scroll locked

### Lists & Navigation

- [ ] Proper list semantics (`ul`/`ol`/`li`)
- [ ] Navigation landmarks (`<nav>` with `aria-label`)
- [ ] Active item indicated with `aria-current="page"`
- [ ] Badge counts announced (e.g., "Inbox, 5 unread")

### Images & Icons

- [ ] Meaningful images have descriptive `alt` text
- [ ] Decorative images/icons have `alt=""` or `aria-hidden="true"`
- [ ] Icon buttons have text alternative

### Color & Contrast

- [ ] Minimum 4.5:1 contrast ratio for normal text
- [ ] Minimum 3:1 contrast ratio for large text
- [ ] Don't rely on color alone for meaning
- [ ] Focus indicators visible in both light/dark modes

## 🔧 Testing

### Manual Testing Checklist

1. **Keyboard Navigation**
   - [ ] Can reach all interactive elements with Tab
   - [ ] Tab order is logical
   - [ ] No keyboard traps
   - [ ] Focus indicator always visible
   - [ ] All functionality available via keyboard

2. **Screen Reader Testing**
   - [ ] Headings create logical outline
   - [ ] Links/buttons have descriptive labels
   - [ ] Form fields announced correctly
   - [ ] Dynamic content changes announced
   - [ ] Error messages announced

3. **Zoom & Magnification**
   - [ ] Usable at 200% zoom
   - [ ] No horizontal scrolling at 320px viewport
   - [ ] Text remains readable when enlarged

4. **Motion & Animation**
   - [ ] Animations respect `prefers-reduced-motion`
   - [ ] No flashing content
   - [ ] Auto-playing content can be paused

### Recommended Tools

- **axe DevTools** - Browser extension for automated testing
- **WAVE** - Web accessibility evaluation tool
- **VoiceOver** (macOS) - Built-in screen reader
- **NVDA** (Windows) - Free screen reader
- **Lighthouse** - Chrome DevTools accessibility audit

### Screen Reader Shortcuts (VoiceOver)

| Shortcut     | Action                   |
| ------------ | ------------------------ |
| `VO + →`     | Move to next element     |
| `VO + ←`     | Move to previous element |
| `VO + U`     | Open rotor               |
| `VO + Space` | Activate element         |
| `VO + A`     | Read all                 |

(VO = Control + Option)

## 🌈 Reduced Motion Support

We respect the user's motion preferences via the `prefers-reduced-motion` media query.

```css
@media (prefers-reduced-motion: reduce) {
	*,
	*::before,
	*::after {
		animation-duration: 0.01ms !important;
		animation-iteration-count: 1 !important;
		transition-duration: 0.01ms !important;
		scroll-behavior: auto !important;
	}
}
```

In JavaScript:

```typescript
import { prefersReducedMotion } from '$lib/utils/a11y';

const duration = prefersReducedMotion() ? 0 : 200;
```

## 📚 Resources

- [WCAG 2.1 Guidelines](https://www.w3.org/WAI/WCAG21/quickref/)
- [WAI-ARIA Authoring Practices](https://www.w3.org/WAI/ARIA/apg/)
- [The A11Y Project](https://www.a11yproject.com/)
- [Inclusive Components](https://inclusive-components.design/)
- [Deque University](https://dequeuniversity.com/)

## 🐛 Reporting Accessibility Issues

If you encounter an accessibility barrier, please:

1. Open an issue with the `accessibility` label
2. Describe the barrier and how it affects you
3. Include the browser/screen reader you're using
4. Provide steps to reproduce

We take accessibility seriously and will prioritize fixes. 🐶
