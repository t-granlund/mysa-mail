/**
 * Shortcuts
 *
 * Keyboard shortcut definitions, parser, and matching utilities.
 */

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export type ShortcutContext = 'global' | 'list' | 'message' | 'triage' | 'compose';

export interface Shortcut {
	key: string;
	action: string;
	context: ShortcutContext;
	description?: string;
}

/** Full definition as consumed by the keyboard handler. */
export interface ShortcutDefinition extends Shortcut {
	/** Optional condition — if it returns false the shortcut is skipped. */
	when?: () => boolean;
}

// ---------------------------------------------------------------------------
// Built-in shortcuts (global only — per-context shortcuts are added by pages)
// ---------------------------------------------------------------------------

export const shortcuts: ShortcutDefinition[] = [
	{ key: '?', action: 'show-help', context: 'global', description: 'Show keyboard shortcuts' },
	{ key: 'Escape', action: 'close-modal', context: 'global', description: 'Close modal / dialog' },
	{ key: 'j', action: 'next-item', context: 'list', description: 'Next item' },
	{ key: 'k', action: 'prev-item', context: 'list', description: 'Previous item' },
	{ key: 'Enter', action: 'open-item', context: 'list', description: 'Open selected item' },
	{ key: 'x', action: 'toggle-select', context: 'list', description: 'Toggle selection' },
	{ key: 'e', action: 'archive', context: 'list', description: 'Archive' },
	{ key: '#', action: 'delete', context: 'list', description: 'Delete' },
	{ key: 's', action: 'star', context: 'list', description: 'Star / unstar' },
	{ key: 'r', action: 'reply', context: 'message', description: 'Reply' },
	{ key: 'a', action: 'accept', context: 'triage', description: 'Accept suggestion' },
	{ key: 'd', action: 'defer', context: 'triage', description: 'Defer item' },
];

// ---------------------------------------------------------------------------
// Parsing & matching
// ---------------------------------------------------------------------------

/**
 * Parse a key string like "Ctrl+k" or "g i" (sequence) into parts.
 *
 * Single keys: returned as [key] (e.g. ["Ctrl+k"]).
 * Sequences: returned as ["g", "i"].
 */
export function parseKeyString(keyString: string): string[] {
	return keyString.trim().split(/\s+/);
}

/** Check whether a key string represents a multi-key sequence (e.g. "g i"). */
export function isKeySequence(keyString: string): boolean {
	return parseKeyString(keyString).length > 1;
}
