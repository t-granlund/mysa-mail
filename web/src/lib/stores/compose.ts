/**
 * Compose Store
 * 
 * Global state management for email composition.
 * Allows any component to open the compose modal with specific modes.
 */

import { writable, derived } from 'svelte/store';
import type { ClassifiedMessage } from '$lib/types/api';
import type { DraftType, Draft } from '$lib/api/endpoints/drafts';

// Types
export interface ComposeState {
	isOpen: boolean;
	mode: DraftType;
	replyToMessage: ClassifiedMessage | null;
	existingDraft: Draft | null;
	initialContent: string | null;
}

// Initial state
const initialState: ComposeState = {
	isOpen: false,
	mode: 'new',
	replyToMessage: null,
	existingDraft: null,
	initialContent: null,
};

// Create the store
function createComposeStore() {
	const { subscribe, set, update } = writable<ComposeState>(initialState);

	return {
		subscribe,

		/** Open compose modal for a new message */
		newMessage() {
			set({
				isOpen: true,
				mode: 'new',
				replyToMessage: null,
				existingDraft: null,
				initialContent: null,
			});
		},

		/** Open compose modal to reply to a message */
		reply(message: ClassifiedMessage) {
			set({
				isOpen: true,
				mode: 'reply',
				replyToMessage: message,
				existingDraft: null,
				initialContent: null,
			});
		},

		/** Open compose modal to reply with pre-filled content (from AI) */
		replyWithContent(message: ClassifiedMessage, content: string) {
			set({
				isOpen: true,
				mode: 'reply',
				replyToMessage: message,
				existingDraft: null,
				initialContent: content,
			});
		},

		/** Open compose modal to reply all */
		replyAll(message: ClassifiedMessage) {
			set({
				isOpen: true,
				mode: 'reply_all',
				replyToMessage: message,
				existingDraft: null,
				initialContent: null,
			});
		},

		/** Open compose modal to forward a message */
		forward(message: ClassifiedMessage) {
			set({
				isOpen: true,
				mode: 'forward',
				replyToMessage: message,
				existingDraft: null,
				initialContent: null,
			});
		},

		/** Open compose modal to edit an existing draft */
		editDraft(draft: Draft) {
			set({
				isOpen: true,
				mode: draft.draftType,
				replyToMessage: null, // TODO: Could fetch original message if needed
				existingDraft: draft,
				initialContent: null,
			});
		},

		/** Close the compose modal */
		close() {
			update(state => ({ ...state, isOpen: false }));
		},

		/** Reset to initial state */
		reset() {
			set(initialState);
		},
	};
}

// Export the store instance
export const composeStore = createComposeStore();

// Derived stores for convenience
export const isComposeOpen = derived(composeStore, $state => $state.isOpen);
export const composeMode = derived(composeStore, $state => $state.mode);
