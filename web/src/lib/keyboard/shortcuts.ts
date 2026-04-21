/**
 * Shortcuts
 * 
 * Keyboard shortcut definitions.
 */

export type ShortcutContext = 'global' | 'list' | 'message' | 'triage' | 'compose';

export interface Shortcut {
	key: string;
	action: string;
	context: ShortcutContext;
}
