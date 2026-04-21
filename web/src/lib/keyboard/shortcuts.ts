/**
 * Keyboard Shortcuts Definitions
 * All keyboard shortcuts for the Mysa Mail app
 */

/** Context where a shortcut is active */
export type ShortcutContext = 'global' | 'list' | 'triage' | 'message' | 'thread' | 'modal';

/** Category for grouping shortcuts in the help modal */
export type ShortcutCategory = 'navigation' | 'list' | 'actions' | 'thread' | 'global';

/** Individual shortcut definition */
export interface ShortcutDefinition {
	/** Action identifier that handlers will receive */
	action: string;
	/** Human-readable description */
	description: string;
	/** Context(s) where this shortcut is active. If undefined, active everywhere */
	context?: ShortcutContext | ShortcutContext[];
	/** Category for grouping in help modal */
	category: ShortcutCategory;
	/** Whether to prevent default browser behavior */
	preventDefault?: boolean;
}

/** Map of key sequences to shortcut definitions */
export type ShortcutMap = Record<string, ShortcutDefinition>;

/**
 * All keyboard shortcuts for the app
 * Key format:
 * - Single key: 'j', 'k', '?', 'Escape'
 * - Key sequence: 'g d', 'g t' (press g, then d within timeout)
 * - Modifier keys: 'Ctrl+k', 'Meta+/', 'Shift+?'
 *
 * Note: Thread-specific shortcuts (n, p, e, c, E, C) are handled locally
 * in ThreadView.svelte and ThreadNav.svelte to avoid conflicts with
 * other contexts.
 */
export const shortcuts: ShortcutMap = {
	// ============================================
	// Navigation - "g" prefix for "go to"
	// ============================================
	'g d': {
		action: 'goto-dashboard',
		description: 'Go to Dashboard',
		category: 'navigation',
		preventDefault: true
	},
	'g t': {
		action: 'goto-triage',
		description: 'Go to Triage',
		category: 'navigation',
		preventDefault: true
	},
	'g i': {
		action: 'goto-inbox',
		description: 'Go to Inbox',
		category: 'navigation',
		preventDefault: true
	},
	'g r': {
		action: 'goto-rules',
		description: 'Go to Rules',
		category: 'navigation',
		preventDefault: true
	},
	'g s': {
		action: 'goto-subscriptions',
		description: 'Go to Subscriptions',
		category: 'navigation',
		preventDefault: true
	},
	'g a': {
		action: 'goto-automations',
		description: 'Go to Automations',
		category: 'navigation',
		preventDefault: true
	},
	'g c': {
		action: 'goto-changelog',
		description: 'Go to Changelog',
		category: 'navigation',
		preventDefault: true
	},

	// ============================================
	// List Navigation - Vim-style
	// ============================================
	j: {
		action: 'next-item',
		description: 'Next item',
		context: 'list',
		category: 'list'
	},
	k: {
		action: 'prev-item',
		description: 'Previous item',
		context: 'list',
		category: 'list'
	},
	x: {
		action: 'toggle-select',
		description: 'Toggle selection',
		context: 'list',
		category: 'list'
	},
	'Ctrl+a': {
		action: 'select-all',
		description: 'Select all',
		context: 'list',
		category: 'list',
		preventDefault: true
	},
	'Meta+a': {
		action: 'select-all',
		description: 'Select all',
		context: 'list',
		category: 'list',
		preventDefault: true
	},
	Enter: {
		action: 'open-item',
		description: 'Open selected item',
		context: 'list',
		category: 'list',
		preventDefault: true
	},

	// ============================================
	// Triage Actions
	// ============================================
	a: {
		action: 'accept',
		description: 'Accept classification',
		context: 'triage',
		category: 'actions'
	},
	s: {
		action: 'skip',
		description: 'Skip item',
		context: 'triage',
		category: 'actions'
	},
	c: {
		action: 'reclassify',
		description: 'Reclassify',
		context: 'triage',
		category: 'actions'
	},
	u: {
		action: 'undo',
		description: 'Undo last action',
		context: 'triage',
		category: 'actions'
	},

	// ============================================
	// Message Actions
	// ============================================
	r: {
		action: 'reply',
		description: 'Reply to message',
		context: 'message',
		category: 'actions'
	},
	'Shift+r': {
		action: 'reply-all',
		description: 'Reply all',
		context: 'message',
		category: 'actions'
	},
	f: {
		action: 'forward',
		description: 'Forward message',
		context: 'message',
		category: 'actions'
	},
	e: {
		action: 'archive',
		description: 'Archive message',
		context: 'message',
		category: 'actions'
	},
	'#': {
		action: 'delete',
		description: 'Delete message',
		context: 'message',
		category: 'actions'
	},
	'!': {
		action: 'mark-spam',
		description: 'Mark as spam',
		context: 'message',
		category: 'actions'
	},
	'Shift+u': {
		action: 'mark-unread',
		description: 'Mark as unread',
		context: 'message',
		category: 'actions'
	},

	// ============================================
	// Global Shortcuts
	// ============================================
	'Ctrl+z': {
		action: 'undo',
		description: 'Undo last action',
		category: 'global',
		preventDefault: true
	},
	'Meta+z': {
		action: 'undo',
		description: 'Undo last action',
		category: 'global',
		preventDefault: true
	},
	'Ctrl+Shift+z': {
		action: 'redo',
		description: 'Redo last undone action',
		category: 'global',
		preventDefault: true
	},
	'Meta+Shift+z': {
		action: 'redo',
		description: 'Redo last undone action',
		category: 'global',
		preventDefault: true
	},
	'Ctrl+y': {
		action: 'redo',
		description: 'Redo last undone action',
		category: 'global',
		preventDefault: true
	},
	'?': {
		action: 'show-shortcuts',
		description: 'Show keyboard shortcuts',
		category: 'global',
		preventDefault: true
	},
	'/': {
		action: 'focus-search',
		description: 'Focus search',
		category: 'global',
		preventDefault: true
	},
	Escape: {
		action: 'close-modal',
		description: 'Close modal/panel',
		category: 'global'
	},
	'[': {
		action: 'toggle-sidebar',
		description: 'Toggle sidebar',
		category: 'global'
	},
	'Ctrl+k': {
		action: 'open-command-palette',
		description: 'Open command palette',
		category: 'global',
		preventDefault: true
	},
	'Meta+k': {
		action: 'open-command-palette',
		description: 'Open command palette',
		category: 'global',
		preventDefault: true
	},
	'Ctrl+/': {
		action: 'show-shortcuts',
		description: 'Show keyboard shortcuts',
		category: 'global',
		preventDefault: true
	},
	n: {
		action: 'compose-new',
		description: 'Compose new message',
		category: 'global'
	}
};

/**
 * Thread-specific shortcuts (handled locally in ThreadView/ThreadNav components)
 * These are documented here for the shortcuts modal but handled locally
 * to avoid conflicts with triage/message context shortcuts.
 */
export const threadShortcuts: Array<{ key: string; description: string }> = [
	{ key: 'n', description: 'Next message in thread' },
	{ key: 'p', description: 'Previous message in thread' },
	{ key: 'e', description: 'Expand current message' },
	{ key: 'c', description: 'Collapse current message' },
	{ key: 'Shift+e', description: 'Expand all messages' },
	{ key: 'Shift+c', description: 'Collapse all messages' }
];

/**
 * Get shortcuts filtered by context
 */
export function getShortcutsForContext(context: ShortcutContext): ShortcutMap {
	const result: ShortcutMap = {};

	for (const [key, def] of Object.entries(shortcuts)) {
		// Include if no context specified (global) or context matches
		if (!def.context) {
			result[key] = def;
		} else if (Array.isArray(def.context)) {
			if (def.context.includes(context)) {
				result[key] = def;
			}
		} else if (def.context === context) {
			result[key] = def;
		}
	}

	return result;
}

/**
 * Get shortcuts grouped by category
 */
export function getShortcutsByCategory(): Record<ShortcutCategory, Array<{ key: string; def: ShortcutDefinition }>> {
	const result: Record<ShortcutCategory, Array<{ key: string; def: ShortcutDefinition }>> = {
		navigation: [],
		list: [],
		actions: [],
		thread: [],
		global: []
	};

	for (const [key, def] of Object.entries(shortcuts)) {
		result[def.category].push({ key, def });
	}

	// Add thread shortcuts
	for (const shortcut of threadShortcuts) {
		result.thread.push({
			key: shortcut.key,
			def: {
				action: `thread-${shortcut.key.toLowerCase().replace('shift+', '')}`,
				description: shortcut.description,
				context: 'thread',
				category: 'thread'
			}
		});
	}

	return result;
}

/**
 * Check if a key string represents a sequence (multiple keys)
 */
export function isKeySequence(key: string): boolean {
	return key.includes(' ') && !key.includes('+');
}

/**
 * Parse a key string into parts
 * Examples:
 * - 'g d' -> { sequence: ['g', 'd'], modifiers: [] }
 * - 'Ctrl+k' -> { sequence: ['k'], modifiers: ['Ctrl'] }
 * - 'Shift+?' -> { sequence: ['?'], modifiers: ['Shift'] }
 */
export function parseKeyString(keyString: string): {
	sequence: string[];
	modifiers: string[];
} {
	// Handle modifier keys
	if (keyString.includes('+')) {
		const parts = keyString.split('+');
		const key = parts.pop()!;
		return {
			sequence: [key],
			modifiers: parts
		};
	}

	// Handle key sequences
	if (keyString.includes(' ')) {
		return {
			sequence: keyString.split(' '),
			modifiers: []
		};
	}

	// Single key
	return {
		sequence: [keyString],
		modifiers: []
	};
}

/**
 * Format a key for display (e.g., for the shortcuts modal)
 */
export function formatKeyForDisplay(key: string): string {
	return key
		.replace('Meta', '⌘')
		.replace('Ctrl', '⌃')
		.replace('Alt', '⌥')
		.replace('Shift', '⇧')
		.replace('Escape', 'Esc')
		.replace('Enter', '↵')
		.replace(' ', ' then ');
}

/**
 * Category display names
 */
export const categoryNames: Record<ShortcutCategory, string> = {
	navigation: 'Navigation',
	list: 'List Navigation',
	actions: 'Actions',
	thread: 'Thread Navigation',
	global: 'Global'
};
