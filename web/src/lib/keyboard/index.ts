/**
 * Keyboard Navigation Module
 * Global keyboard shortcut system for the Mysa Mail app
 */

// Core types and definitions
export {
	type ShortcutContext,
	type ShortcutCategory,
	type ShortcutDefinition,
	type ShortcutMap,
	shortcuts,
	getShortcutsForContext,
	getShortcutsByCategory,
	isKeySequence,
	parseKeyString,
	formatKeyForDisplay,
	categoryNames
} from './shortcuts';

// Event handling
export {
	type ShortcutCallback,
	handleKeyboardEvent,
	onKeyboardShortcut,
	onAnyKeyboardShortcut,
	registerShortcutHandlers,
	clearAllHandlers
} from './handler';

// Components
export { default as KeyboardProvider } from './KeyboardProvider.svelte';

// Svelte actions
export {
	shortcut,
	multiShortcut,
	createShortcutHandler,
	type ShortcutOptions,
	type MultiShortcutOptions
} from './useKeyboardShortcut';
