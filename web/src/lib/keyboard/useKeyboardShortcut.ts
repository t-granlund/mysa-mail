/**
 * Svelte Action for Component-Level Keyboard Shortcuts
 *
 * Usage:
 * <div use:shortcut={{ key: 'Enter', action: handleSubmit }}>
 * <button use:shortcut={{ key: 'Escape', action: handleCancel, stopPropagation: true }}>
 *
 * Can also use with modifier keys:
 * <div use:shortcut={{ key: 'Ctrl+s', action: handleSave }}>
 */
import type { Action } from 'svelte/action';

export interface ShortcutOptions {
	/** Key or key combination (e.g., 'Enter', 'Escape', 'Ctrl+s') */
	key: string;
	/** Callback to execute when shortcut is triggered */
	action: (event: KeyboardEvent) => void;
	/** Whether to prevent default browser behavior */
	preventDefault?: boolean;
	/** Whether to stop event propagation */
	stopPropagation?: boolean;
	/** Whether the shortcut is enabled */
	enabled?: boolean;
	/** Whether to only trigger when the element has focus */
	onlyWhenFocused?: boolean;
}

/**
 * Parse a key string into its components
 */
function parseKey(keyString: string): {
	ctrl: boolean;
	meta: boolean;
	alt: boolean;
	shift: boolean;
	key: string;
} {
	const parts = keyString.split('+');
	const key = parts.pop()!;

	return {
		ctrl: parts.includes('Ctrl'),
		meta: parts.includes('Meta') || parts.includes('Cmd'),
		alt: parts.includes('Alt'),
		shift: parts.includes('Shift'),
		key: key.toLowerCase()
	};
}

/**
 * Check if a keyboard event matches the expected key combination
 */
function matchesKey(event: KeyboardEvent, expected: ReturnType<typeof parseKey>): boolean {
	const eventKey = event.key.toLowerCase();

	return (
		eventKey === expected.key &&
		event.ctrlKey === expected.ctrl &&
		event.metaKey === expected.meta &&
		event.altKey === expected.alt &&
		event.shiftKey === expected.shift
	);
}

/**
 * Svelte action for handling keyboard shortcuts on elements
 */
export const shortcut: Action<HTMLElement, ShortcutOptions> = (node, options) => {
	let currentOptions = options;

	function handleKeydown(event: KeyboardEvent) {
		if (currentOptions.enabled === false) return;

		// If onlyWhenFocused, check if the node or a child has focus
		if (currentOptions.onlyWhenFocused) {
			const activeElement = document.activeElement;
			if (!activeElement || !node.contains(activeElement)) {
				return;
			}
		}

		const expected = parseKey(currentOptions.key);

		if (matchesKey(event, expected)) {
			if (currentOptions.preventDefault) {
				event.preventDefault();
			}
			if (currentOptions.stopPropagation) {
				event.stopPropagation();
			}
			currentOptions.action(event);
		}
	}

	// Add listener to the element for focused shortcuts, otherwise window
	const target = currentOptions.onlyWhenFocused ? node : window;
	target.addEventListener('keydown', handleKeydown as EventListener);

	return {
		update(newOptions: ShortcutOptions) {
			currentOptions = newOptions;
		},
		destroy() {
			target.removeEventListener('keydown', handleKeydown as EventListener);
		}
	};
};

/**
 * Svelte action for handling multiple shortcuts on an element
 */
export interface MultiShortcutOptions {
	shortcuts: Array<{
		key: string;
		action: (event: KeyboardEvent) => void;
		preventDefault?: boolean;
		stopPropagation?: boolean;
	}>;
	enabled?: boolean;
	onlyWhenFocused?: boolean;
}

export const multiShortcut: Action<HTMLElement, MultiShortcutOptions> = (node, options) => {
	let currentOptions = options;

	function handleKeydown(event: KeyboardEvent) {
		if (currentOptions.enabled === false) return;

		if (currentOptions.onlyWhenFocused) {
			const activeElement = document.activeElement;
			if (!activeElement || !node.contains(activeElement)) {
				return;
			}
		}

		for (const shortcutConfig of currentOptions.shortcuts) {
			const expected = parseKey(shortcutConfig.key);

			if (matchesKey(event, expected)) {
				if (shortcutConfig.preventDefault) {
					event.preventDefault();
				}
				if (shortcutConfig.stopPropagation) {
					event.stopPropagation();
				}
				shortcutConfig.action(event);
				return; // Only trigger the first matching shortcut
			}
		}
	}

	const target = currentOptions.onlyWhenFocused ? node : window;
	target.addEventListener('keydown', handleKeydown as EventListener);

	return {
		update(newOptions: MultiShortcutOptions) {
			currentOptions = newOptions;
		},
		destroy() {
			target.removeEventListener('keydown', handleKeydown as EventListener);
		}
	};
};

/**
 * Helper to create a keyboard event handler for use in on:keydown
 * Useful when you can't use actions
 */
export function createShortcutHandler(
	shortcuts: Record<string, (event: KeyboardEvent) => void>
): (event: KeyboardEvent) => void {
	const parsedShortcuts = Object.entries(shortcuts).map(([key, action]) => ({
		expected: parseKey(key),
		action
	}));

	return (event: KeyboardEvent) => {
		for (const { expected, action } of parsedShortcuts) {
			if (matchesKey(event, expected)) {
				action(event);
				return;
			}
		}
	};
}
