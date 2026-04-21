/**
 * Keyboard Store - State management for keyboard shortcuts
 */
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';
import type { ShortcutContext } from '$lib/keyboard/shortcuts';

/** Keyboard state shape */
export interface KeyboardState {
	/** Current page context (affects which shortcuts are active) */
	context: ShortcutContext;
	/** Whether keyboard shortcuts are currently enabled */
	isEnabled: boolean;
	/** Last key(s) pressed (for sequence tracking) */
	lastKeys: string[];
	/** Timestamp of last key press */
	lastKeyTime: number;
	/** Whether shortcuts modal is open */
	shortcutsModalOpen: boolean;
	/** Current pending sequence (e.g., 'g' waiting for second key) */
	pendingSequence: string | null;
}

const initialState: KeyboardState = {
	context: 'global',
	isEnabled: true,
	lastKeys: [],
	lastKeyTime: 0,
	shortcutsModalOpen: false,
	pendingSequence: null
};

/** Sequence timeout in milliseconds */
export const SEQUENCE_TIMEOUT = 1000;

function createKeyboardStore() {
	const { subscribe, set, update } = writable<KeyboardState>(initialState);

	return {
		subscribe,

		/**
		 * Set the current page context
		 * This determines which context-specific shortcuts are active
		 */
		setContext(context: ShortcutContext) {
			update((s) => ({ ...s, context }));
		},

		/**
		 * Enable keyboard shortcuts
		 * Call this when focus leaves input fields
		 */
		enable() {
			update((s) => ({ ...s, isEnabled: true }));
		},

		/**
		 * Disable keyboard shortcuts
		 * Call this when focus enters input fields
		 */
		disable() {
			update((s) => ({ ...s, isEnabled: false }));
		},

		/**
		 * Set enabled state directly
		 */
		setEnabled(enabled: boolean) {
			update((s) => ({ ...s, isEnabled: enabled }));
		},

		/**
		 * Record a key press
		 */
		recordKeyPress(key: string) {
			const now = Date.now();
			update((s) => {
				// Clear old keys if timeout expired
				const keys = now - s.lastKeyTime > SEQUENCE_TIMEOUT ? [key] : [...s.lastKeys, key];

				return {
					...s,
					lastKeys: keys.slice(-3), // Keep last 3 keys max
					lastKeyTime: now
				};
			});
		},

		/**
		 * Set pending sequence (e.g., after pressing 'g')
		 */
		setPendingSequence(key: string | null) {
			update((s) => ({ ...s, pendingSequence: key }));
		},

		/**
		 * Clear pending sequence
		 */
		clearPendingSequence() {
			update((s) => ({ ...s, pendingSequence: null }));
		},

		/**
		 * Clear key history
		 */
		clearKeys() {
			update((s) => ({ ...s, lastKeys: [], pendingSequence: null }));
		},

		/**
		 * Open shortcuts modal
		 */
		openShortcutsModal() {
			update((s) => ({ ...s, shortcutsModalOpen: true }));
		},

		/**
		 * Close shortcuts modal
		 */
		closeShortcutsModal() {
			update((s) => ({ ...s, shortcutsModalOpen: false }));
		},

		/**
		 * Toggle shortcuts modal
		 */
		toggleShortcutsModal() {
			update((s) => ({ ...s, shortcutsModalOpen: !s.shortcutsModalOpen }));
		},

		/**
		 * Reset store to initial state
		 */
		reset() {
			set(initialState);
		},

		/**
		 * Get current state synchronously
		 */
		get() {
			return get({ subscribe });
		}
	};
}

export const keyboardStore = createKeyboardStore();

// Derived stores for convenience
export const keyboardContext = derived(keyboardStore, ($s) => $s.context);
export const keyboardEnabled = derived(keyboardStore, ($s) => $s.isEnabled);
export const shortcutsModalOpen = derived(keyboardStore, ($s) => $s.shortcutsModalOpen);
export const pendingSequence = derived(keyboardStore, ($s) => $s.pendingSequence);
