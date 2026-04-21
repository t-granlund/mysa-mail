// Messages Store - Reactive state for email messages
import { writable, derived, get } from 'svelte/store';
import * as messagesApi from '$lib/api/endpoints/messages';
import { getDemoMessages } from '$lib/api/demoData';
import type { ClassifiedMessage, StorageBucket, OverlayTag, PaginatedResponse } from '$lib/types/api';

/** Messages state shape */
export interface MessagesState {
	messages: ClassifiedMessage[];
	selectedIds: Set<string>;
	currentMessage: ClassifiedMessage | null;
	total: number;
	page: number;
	pageSize: number;
	hasMore: boolean;
	isLoading: boolean;
	error: string | null;
	filters: {
		bucket?: StorageBucket;
		tags?: OverlayTag[];
		isRead?: boolean;
	};
}

const initialState: MessagesState = {
	messages: [],
	selectedIds: new Set(),
	currentMessage: null,
	total: 0,
	page: 1,
	pageSize: 50,
	hasMore: false,
	isLoading: false,
	error: null,
	filters: {}
};

function createMessagesStore() {
	const { subscribe, set, update } = writable<MessagesState>(initialState);

	return {
		subscribe,

		/** Load messages with current filters */
		async load() {
			update((s) => ({ ...s, isLoading: true, error: null }));

			try {
				const state = get({ subscribe });
				
				// Add a timeout - if API doesn't respond in 5 seconds, use demo data
				const timeoutPromise = new Promise<never>((_, reject) => {
					setTimeout(() => reject(new Error('Request timeout')), 5000);
				});
				
				const response = await Promise.race([
					messagesApi.getMessages({
						...state.filters,
						page: 1,
						pageSize: state.pageSize
					}),
					timeoutPromise
				]);

				// CRITICAL: Fall back to demo if API returns empty
				if (!response.items || response.items.length === 0) {
					console.info('[Messages] API returned empty, using demo data for bucket:', state.filters.bucket);
					const demoResponse = getDemoMessages(state.filters.bucket, 1, state.pageSize);
					update((s) => ({
						...s,
						messages: demoResponse.items,
						total: demoResponse.total,
						page: 1,
						hasMore: demoResponse.hasMore,
						isLoading: false
					}));
					return;
				}

				update((s) => ({
					...s,
					messages: response.items,
					total: response.total,
					page: 1,
					hasMore: response.hasMore,
					isLoading: false
				}));
			} catch (error) {
				// This now catches timeouts AND other errors
				console.warn('[Messages] API failed or timed out, using demo data:', error);
				const state = get({ subscribe });
				const demoResponse = getDemoMessages(state.filters.bucket, 1, state.pageSize);
				
				update((s) => ({
					...s,
					messages: demoResponse.items,
					total: demoResponse.total,
					page: 1,
					hasMore: demoResponse.hasMore,
					isLoading: false,
					error: null // Clear error since we have demo data
				}));
			}
		},

		/** Load next page */
		async loadMore() {
			const state = get({ subscribe });
			if (!state.hasMore || state.isLoading) return;

			update((s) => ({ ...s, isLoading: true }));

			try {
				const response = await messagesApi.getMessages({
					...state.filters,
					page: state.page + 1,
					pageSize: state.pageSize
				});

				update((s) => ({
					...s,
					messages: [...s.messages, ...response.items],
					page: s.page + 1,
					hasMore: response.hasMore,
					isLoading: false
				}));
			} catch (error) {
				// Fall back to demo data for pagination too
				console.warn('Messages loadMore API failed, using demo data:', error);
				const demoResponse = getDemoMessages(state.filters.bucket, state.page + 1, state.pageSize);
				
				update((s) => ({
					...s,
					messages: [...s.messages, ...demoResponse.items],
					page: s.page + 1,
					hasMore: demoResponse.hasMore,
					isLoading: false,
					error: null
				}));
			}
		},

		/** Set bucket filter */
		setBucket(bucket: StorageBucket | undefined) {
			update((s) => ({ ...s, filters: { ...s.filters, bucket } }));
			this.load();
		},

		/** Set tags filter */
		setTags(tags: OverlayTag[] | undefined) {
			update((s) => ({ ...s, filters: { ...s.filters, tags } }));
			this.load();
		},

		/** Set read filter */
		setReadFilter(isRead: boolean | undefined) {
			update((s) => ({ ...s, filters: { ...s.filters, isRead } }));
			this.load();
		},

		/** Clear all filters */
		clearFilters() {
			update((s) => ({ ...s, filters: {} }));
			this.load();
		},

		/** Select a message */
		select(messageId: string) {
			update((s) => {
				const newSelected = new Set(s.selectedIds);
				newSelected.add(messageId);
				return { ...s, selectedIds: newSelected };
			});
		},

		/** Deselect a message */
		deselect(messageId: string) {
			update((s) => {
				const newSelected = new Set(s.selectedIds);
				newSelected.delete(messageId);
				return { ...s, selectedIds: newSelected };
			});
		},

		/** Toggle selection */
		toggleSelect(messageId: string) {
			update((s) => {
				const newSelected = new Set(s.selectedIds);
				if (newSelected.has(messageId)) {
					newSelected.delete(messageId);
				} else {
					newSelected.add(messageId);
				}
				return { ...s, selectedIds: newSelected };
			});
		},

		/** Select all */
		selectAll() {
			update((s) => ({
				...s,
				selectedIds: new Set(s.messages.map((m) => m.id))
			}));
		},

		/** Clear selection */
		clearSelection() {
			update((s) => ({ ...s, selectedIds: new Set() }));
		},

		/** Set current message for detail view */
		setCurrentMessage(message: ClassifiedMessage | null) {
			update((s) => ({ ...s, currentMessage: message }));
		},

		/** Mark message as read (optimistic update) */
		async markAsRead(messageId: string) {
			// Optimistic update
			update((s) => ({
				...s,
				messages: s.messages.map((m) =>
					m.id === messageId ? { ...m, isRead: true } : m
				),
				currentMessage:
					s.currentMessage?.id === messageId
						? { ...s.currentMessage, isRead: true }
						: s.currentMessage
			}));

			try {
				await messagesApi.markAsRead(messageId);
			} catch (error) {
				// Rollback on failure
				update((s) => ({
					...s,
					messages: s.messages.map((m) =>
						m.id === messageId ? { ...m, isRead: false } : m
					),
					error: 'Failed to mark as read'
				}));
			}
		},

		/** Mark message as unread (optimistic update) */
		async markAsUnread(messageId: string) {
			// Optimistic update
			update((s) => ({
				...s,
				messages: s.messages.map((m) =>
					m.id === messageId ? { ...m, isRead: false } : m
				),
				currentMessage:
					s.currentMessage?.id === messageId
						? { ...s.currentMessage, isRead: false }
						: s.currentMessage
			}));

			try {
				await messagesApi.markAsUnread(messageId);
			} catch (error) {
				// Rollback on failure
				update((s) => ({
					...s,
					messages: s.messages.map((m) =>
						m.id === messageId ? { ...m, isRead: true } : m
					),
					error: 'Failed to mark as unread'
				}));
			}
		},

		/** Move message to bucket (optimistic update) */
		async moveMessage(messageId: string, bucket: StorageBucket) {
			const state = get({ subscribe });
			const originalMessage = state.messages.find((m) => m.id === messageId);

			// Optimistic: remove from current view if different bucket
			if (state.filters.bucket && state.filters.bucket !== bucket) {
				update((s) => ({
					...s,
					messages: s.messages.filter((m) => m.id !== messageId)
				}));
			}

			try {
				await messagesApi.moveMessage(messageId, bucket);
			} catch (error) {
				// Rollback on failure
				if (originalMessage) {
					update((s) => ({
						...s,
						messages: [...s.messages, originalMessage].sort(
							(a, b) => new Date(b.receivedDateTime).getTime() - new Date(a.receivedDateTime).getTime()
						),
						error: 'Failed to move message'
					}));
				}
			}
		},

		/** Archive message */
		async archiveMessage(messageId: string) {
			return this.moveMessage(messageId, 'archive');
		},

		/** Reset store */
		reset() {
			set(initialState);
		}
	};
}

export const messagesStore = createMessagesStore();

// Derived stores for convenience
export const messages = derived(messagesStore, ($s) => $s.messages);
export const selectedMessageIds = derived(messagesStore, ($s) => $s.selectedIds);
export const currentMessage = derived(messagesStore, ($s) => $s.currentMessage);
export const messagesLoading = derived(messagesStore, ($s) => $s.isLoading);
export const messagesError = derived(messagesStore, ($s) => $s.error);
export const hasMoreMessages = derived(messagesStore, ($s) => $s.hasMore);
