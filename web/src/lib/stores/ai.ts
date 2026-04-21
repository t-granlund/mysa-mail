// AI Store - Smart Reply suggestions and AI feature state
import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';
import {
	generateReplies,
	summarizeMessage,
	summarizeThread,
	getActionItems,
	analyzeMessage,
	type ReplySuggestion,
	type EmailSummary,
	type ThreadSummary,
	type ActionItem,
	type EmailAnalysis
} from '$lib/api/endpoints/ai';
import { canUseAI } from '$lib/utils/privacy';
import type { AIFeatureStatus } from '$lib/types/privacy';

// =============================================================================
// Types
// =============================================================================

export interface AISuggestionState {
	suggestions: ReplySuggestion[];
	loading: boolean;
	error: string | null;
	selectedSuggestion: ReplySuggestion | null;
}

export interface AIStoreState {
	// Smart reply state per message
	suggestionsByMessage: Map<string, AISuggestionState>;
	// Global AI status
	aiStatus: AIFeatureStatus | null;
	// Currently active message ID
	activeMessageId: string | null;
	// Preferred tone
	preferredTone: 'professional' | 'friendly' | 'brief' | 'formal' | 'casual' | 'detailed';
}

// =============================================================================
// Initial State
// =============================================================================

const initialState: AIStoreState = {
	suggestionsByMessage: new Map(),
	aiStatus: null,
	activeMessageId: null,
	preferredTone: 'professional'
};

// =============================================================================
// Store Creation
// =============================================================================

function createAIStore() {
	const { subscribe, set, update } = writable<AIStoreState>(initialState);

	return {
		subscribe,

		/**
		 * Set the active message for AI operations
		 */
		setActiveMessage(messageId: string) {
			update((state) => ({
				...state,
				activeMessageId: messageId
			}));
		},

		/**
		 * Set preferred tone for smart replies
		 */
		setPreferredTone(tone: AIStoreState['preferredTone']) {
			update((state) => ({
				...state,
				preferredTone: tone
			}));
		},

		/**
		 * Check and update AI feature status (GPC check)
		 */
		checkAIStatus(serverGPC = false) {
			const status = canUseAI(serverGPC);
			update((state) => ({
				...state,
				aiStatus: status
			}));
			return status;
		},

		/**
		 * Fetch smart reply suggestions for a message
		 */
		async fetchSuggestions(
			messageId: string,
			options: {
				userName?: string;
				userTitle?: string;
				includeThreadContext?: boolean;
				numSuggestions?: number;
			} = {}
		): Promise<ReplySuggestion[]> {
			// Set loading state
			update((state) => {
				const newMap = new Map(state.suggestionsByMessage);
				newMap.set(messageId, {
					suggestions: [],
					loading: true,
					error: null,
					selectedSuggestion: null
				});
				return { ...state, suggestionsByMessage: newMap };
			});

			try {
				const state = get({ subscribe });
				const response = await generateReplies({
					messageId,
					preferredTone: state.preferredTone,
					numSuggestions: options.numSuggestions ?? 3,
					includeThreadContext: options.includeThreadContext ?? true,
					userName: options.userName,
					userTitle: options.userTitle
				});

				// Update with suggestions
				update((state) => {
					const newMap = new Map(state.suggestionsByMessage);
					newMap.set(messageId, {
						suggestions: response.suggestions,
						loading: false,
						error: null,
						selectedSuggestion: response.suggestions[0] ?? null
					});
					return { ...state, suggestionsByMessage: newMap };
				});

				return response.suggestions;
			} catch (err) {
				const error = err instanceof Error ? err.message : 'Failed to generate suggestions';
				
				// Update with error
				update((state) => {
					const newMap = new Map(state.suggestionsByMessage);
					newMap.set(messageId, {
						suggestions: [],
						loading: false,
						error,
						selectedSuggestion: null
					});
					return { ...state, suggestionsByMessage: newMap };
				});

				return [];
			}
		},

		/**
		 * Select a specific suggestion
		 */
		selectSuggestion(messageId: string, suggestion: ReplySuggestion) {
			update((state) => {
				const newMap = new Map(state.suggestionsByMessage);
				const current = newMap.get(messageId);
				if (current) {
					newMap.set(messageId, {
						...current,
						selectedSuggestion: suggestion
					});
				}
				return { ...state, suggestionsByMessage: newMap };
			});
		},

		/**
		 * Clear suggestions for a message
		 */
		clearSuggestions(messageId: string) {
			update((state) => {
				const newMap = new Map(state.suggestionsByMessage);
				newMap.delete(messageId);
				return { ...state, suggestionsByMessage: newMap };
			});
		},

		/**
		 * Clear all suggestions (e.g., on logout)
		 */
		clearAll() {
			update((state) => ({
				...state,
				suggestionsByMessage: new Map(),
				activeMessageId: null
			}));
		},

		/**
		 * Reset store to initial state
		 */
		reset() {
			set(initialState);
		}
	};
}

// =============================================================================
// Store Export
// =============================================================================

export const aiStore = createAIStore();

// =============================================================================
// Derived Stores
// =============================================================================

/** Current suggestions for the active message */
export const currentSuggestions = derived(
	aiStore,
	($state) => {
		if (!$state.activeMessageId) return [];
		return $state.suggestionsByMessage.get($state.activeMessageId)?.suggestions ?? [];
	}
);

/** Loading state for current message */
export const suggestionsLoading = derived(
	aiStore,
	($state) => {
		if (!$state.activeMessageId) return false;
		return $state.suggestionsByMessage.get($state.activeMessageId)?.loading ?? false;
	}
);

/** Error for current message suggestions */
export const suggestionsError = derived(
	aiStore,
	($state) => {
		if (!$state.activeMessageId) return null;
		return $state.suggestionsByMessage.get($state.activeMessageId)?.error ?? null;
	}
);

/** Selected suggestion for current message */
export const selectedSuggestion = derived(
	aiStore,
	($state) => {
		if (!$state.activeMessageId) return null;
		return $state.suggestionsByMessage.get($state.activeMessageId)?.selectedSuggestion ?? null;
	}
);

/** Whether AI features are available (not blocked by GPC) */
export const isAIAvailable = derived(
	aiStore,
	($state) => $state.aiStatus?.available ?? true
);

/** Whether AI is blocked by GPC */
export const isAIBlockedByGPC = derived(
	aiStore,
	($state) => $state.aiStatus?.blockedByGPC ?? false
);

/** Current preferred tone */
export const preferredTone = derived(
	aiStore,
	($state) => $state.preferredTone
);

// =============================================================================
// Helper Functions
// =============================================================================

/**
 * Check if a message has "Smart Reply" label or should show smart reply
 */
export function shouldShowSmartReply(
	message: { classification?: { overlayTags?: string[] } | null }
): boolean {
	const tags = message.classification?.overlayTags ?? [];
	return tags.includes('smart_reply') || tags.includes('action_required');
}

/**
 * Get available tones for smart replies
 */
export const availableTones: { value: string; label: string; icon: string }[] = [
	{ value: 'professional', label: 'Professional', icon: '💼' },
	{ value: 'friendly', label: 'Friendly', icon: '😊' },
	{ value: 'brief', label: 'Brief', icon: '⚡' },
	{ value: 'formal', label: 'Formal', icon: '🎩' },
	{ value: 'casual', label: 'Casual', icon: '👋' },
	{ value: 'detailed', label: 'Detailed', icon: '📝' }
];
