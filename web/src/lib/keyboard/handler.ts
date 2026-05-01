/**
 * Keyboard Event Handler
 * Global keyboard event handler with sequence detection and context awareness
 */
import { get } from 'svelte/store';
import { keyboardStore, SEQUENCE_TIMEOUT } from '$lib/stores/keyboard';
import {
	shortcuts,
	parseKeyString,
	isKeySequence,
	type ShortcutDefinition,
	type ShortcutContext
} from './shortcuts';

/** Callback function type for shortcut handlers */
export type ShortcutCallback = (action: string, event: KeyboardEvent) => void;

/** Registered handlers for shortcut actions */
const handlers: Map<string, Set<ShortcutCallback>> = new Map();

/** Global handlers that receive all shortcut events */
const globalHandlers: Set<ShortcutCallback> = new Set();

/** Pending sequence state */
let pendingKey: string | null = null;
let pendingTimeout: ReturnType<typeof setTimeout> | null = null;

/**
 * Check if an element is an input field
 */
function isInputField(element: Element | null): boolean {
	if (!element) return false;

	const tagName = element.tagName.toLowerCase();
	if (tagName === 'input' || tagName === 'textarea' || tagName === 'select') {
		return true;
	}

	// Check for contenteditable
	if (element.getAttribute('contenteditable') === 'true') {
		return true;
	}

	// Check for role="textbox"
	if (element.getAttribute('role') === 'textbox') {
		return true;
	}

	return false;
}

/**
 * Build a key string from a keyboard event
 */
function buildKeyString(event: KeyboardEvent): string {
	const parts: string[] = [];

	if (event.ctrlKey) parts.push('Ctrl');
	if (event.metaKey) parts.push('Meta');
	if (event.altKey) parts.push('Alt');
	// Only add Shift for non-character keys or when it changes the character
	if (event.shiftKey && event.key.length > 1) parts.push('Shift');

	// Use the actual key value
	let key = event.key;

	// Handle shift+letter for shortcuts like Shift+a
	if (event.shiftKey && key.length === 1 && key.match(/[A-Z]/)) {
		parts.push('Shift');
		key = key.toLowerCase();
	}

	parts.push(key);

	return parts.join('+');
}

/**
 * Check if a shortcut is active in the current context
 */
function isShortcutActiveInContext(
	def: ShortcutDefinition,
	currentContext: ShortcutContext
): boolean {
	// No context restriction - always active
	if (!def.context) return true;

	// Array of contexts
	if (Array.isArray(def.context)) {
		return def.context.includes(currentContext);
	}

	// Single context
	return def.context === currentContext;
}

/**
 * Clear pending sequence
 */
function clearPending() {
	if (pendingTimeout) {
		clearTimeout(pendingTimeout);
		pendingTimeout = null;
	}
	pendingKey = null;
	keyboardStore.clearPendingSequence();
}

/**
 * Fire a shortcut action
 */
function fireAction(action: string, event: KeyboardEvent, _def: ShortcutDefinition) {
	// Prevent default for all handled shortcuts
	event.preventDefault();

	// Fire specific handlers
	const actionHandlers = handlers.get(action);
	if (actionHandlers) {
		for (const handler of actionHandlers) {
			handler(action, event);
		}
	}

	// Fire global handlers
	for (const handler of globalHandlers) {
		handler(action, event);
	}
}

/**
 * Main keyboard event handler
 */
export function handleKeyboardEvent(event: KeyboardEvent): boolean {
	// Skip if focus is on an input
	if (isInputField(document.activeElement)) {
		keyboardStore.setEnabled(false);
		return false;
	}

	keyboardStore.setEnabled(true);

	// Get current state
	const state = keyboardStore.get();
	if (!state.isEnabled) return false;

	const currentContext = state.context;
	const keyString = buildKeyString(event);

	// Record key press
	keyboardStore.recordKeyPress(keyString);

	// Check for sequence completion
	if (pendingKey) {
		const fullSequence = `${pendingKey} ${keyString}`;
		const def = shortcuts.find((s) => s.key === fullSequence);

		if (def && isShortcutActiveInContext(def, currentContext)) {
			clearPending();
			fireAction(def.action, event, def);
			return true;
		}

		// Invalid sequence, clear and try as new key
		clearPending();
	}

	// Check for direct shortcut match
	const directDef = shortcuts.find((s) => s.key === keyString);
	if (directDef && isShortcutActiveInContext(directDef, currentContext)) {
		fireAction(directDef.action, event, directDef);
		return true;
	}

	// Check if this could be the start of a sequence
	const couldBeSequence = Object.keys(shortcuts).some(
		(key) => isKeySequence(key) && key.startsWith(keyString + ' ')
	);

	if (couldBeSequence) {
		pendingKey = keyString;
		keyboardStore.setPendingSequence(keyString);

		// Set timeout to clear pending
		pendingTimeout = setTimeout(() => {
			clearPending();
		}, SEQUENCE_TIMEOUT);

		// Prevent default to avoid typing
		event.preventDefault();
		return true;
	}

	return false;
}

/**
 * Register a handler for a specific action
 */
export function onKeyboardShortcut(action: string, callback: ShortcutCallback): () => void {
	if (!handlers.has(action)) {
		handlers.set(action, new Set());
	}
	handlers.get(action)!.add(callback);

	// Return unsubscribe function
	return () => {
		const actionHandlers = handlers.get(action);
		if (actionHandlers) {
			actionHandlers.delete(callback);
			if (actionHandlers.size === 0) {
				handlers.delete(action);
			}
		}
	};
}

/**
 * Register a global handler that receives all shortcut events
 */
export function onAnyKeyboardShortcut(callback: ShortcutCallback): () => void {
	globalHandlers.add(callback);

	return () => {
		globalHandlers.delete(callback);
	};
}

/**
 * Register multiple handlers at once
 */
export function registerShortcutHandlers(handlerMap: Record<string, ShortcutCallback>): () => void {
	const unsubscribers: Array<() => void> = [];

	for (const [action, callback] of Object.entries(handlerMap)) {
		unsubscribers.push(onKeyboardShortcut(action, callback));
	}

	return () => {
		for (const unsub of unsubscribers) {
			unsub();
		}
	};
}

/**
 * Remove all handlers (useful for testing)
 */
export function clearAllHandlers() {
	handlers.clear();
	globalHandlers.clear();
	clearPending();
}
