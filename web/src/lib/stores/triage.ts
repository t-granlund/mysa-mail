// Triage Store - Reactive state for triage queue with full keyboard flow
import { writable, derived, get } from 'svelte/store';

/** Maximum number of actions to keep in history for undo */
const MAX_ACTION_HISTORY = 10;
import * as triageApi from '$lib/api/endpoints/triage';
import type { TriageItem, TriageDecision, StorageBucket, OverlayTag } from '$lib/types/api';
import { changelogStore } from './changelog';

/** Action history entry for undo */
export interface TriageAction {
	type: 'accept' | 'reclassify' | 'defer' | 'skip';
	item: TriageItem;
	index: number;
	timestamp: Date;
	newBucket?: StorageBucket;
}

/** Triage state shape */
export interface TriageState {
	queue: TriageItem[];
	currentIndex: number;
	selectedIndex: number;
	checkedIds: Set<string>;
	isLoading: boolean;
	isSubmitting: boolean;
	error: string | null;
	actionHistory: TriageAction[];
	stats: {
		totalProcessed: number;
		accepted: number;
		reclassified: number;
		deferred: number;
	};
}

const initialState: TriageState = {
	queue: [],
	currentIndex: 0,
	selectedIndex: -1,
	checkedIds: new Set(),
	isLoading: false,
	isSubmitting: false,
	error: null,
	actionHistory: [],
	stats: {
		totalProcessed: 0,
		accepted: 0,
		reclassified: 0,
		deferred: 0
	}
};

function createTriageStore() {
	const { subscribe, set, update } = writable<TriageState>(initialState);

	// Helper to get current state
	const getState = () => get({ subscribe });

	return {
		subscribe,

		/** Load triage queue */
		async load(limit = 20) {
			update((s) => ({ ...s, isLoading: true, error: null }));

			try {
				const queue = await triageApi.getTriageQueue({ limit });
				update((s) => ({
					...s,
					queue,
					currentIndex: 0,
					selectedIndex: queue.length > 0 ? 0 : -1,
					isLoading: false
				}));
			} catch (error) {
				update((s) => ({
					...s,
					isLoading: false,
					error: error instanceof Error ? error.message : 'Failed to load triage queue'
				}));
			}
		},

		/** Select specific item by index */
		selectItem(index: number) {
			update((s) => ({
				...s,
				selectedIndex: Math.max(-1, Math.min(index, s.queue.length - 1))
			}));
		},

		/** Select next item */
		selectNext() {
			update((s) => ({
				...s,
				selectedIndex: Math.min(s.selectedIndex + 1, s.queue.length - 1)
			}));
		},

		/** Select previous item */
		selectPrev() {
			update((s) => ({
				...s,
				selectedIndex: Math.max(s.selectedIndex - 1, 0)
			}));
		},

		/** Toggle item check */
		toggleCheck(id: string) {
			update((s) => {
				const newChecked = new Set(s.checkedIds);
				if (newChecked.has(id)) {
					newChecked.delete(id);
				} else {
					newChecked.add(id);
				}
				return { ...s, checkedIds: newChecked };
			});
		},

		/** Check all items */
		checkAll() {
			update((s) => ({
				...s,
				checkedIds: new Set(s.queue.map((item) => item.message.id))
			}));
		},

		/** Uncheck all items */
		uncheckAll() {
			update((s) => ({ ...s, checkedIds: new Set() }));
		},

		/** Accept current suggestion */
		async accept() {
			const state = getState();
			const currentItem = state.queue[state.currentIndex];
			if (!currentItem) return { success: false, item: null };

			update((s) => ({ ...s, isSubmitting: true }));

			try {
				await triageApi.acceptSuggestion(currentItem.message.id);

				// Log to changelog for undo
				changelogStore.addEntry({
					action: 'triage_accept',
					entityType: 'message',
					entityId: currentItem.message.id,
					entityName: currentItem.message.subject,
					canUndo: true
				});

				// Add to action history for undo
				update((s) => {
					const newQueue = s.queue.filter((_, i) => i !== s.currentIndex);
					return {
						...s,
						queue: newQueue,
						currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
						selectedIndex: Math.min(s.selectedIndex, newQueue.length - 1),
						isSubmitting: false,
						actionHistory: [
							{ type: 'accept', item: currentItem, index: s.currentIndex, timestamp: new Date() },
							...s.actionHistory.slice(0, MAX_ACTION_HISTORY - 1)
						],
						stats: {
							...s.stats,
							totalProcessed: s.stats.totalProcessed + 1,
							accepted: s.stats.accepted + 1
						}
					};
				});

				return { success: true, item: currentItem };
			} catch (error) {
				update((s) => ({
					...s,
					isSubmitting: false,
					error: error instanceof Error ? error.message : 'Failed to accept'
				}));
				return { success: false, item: null };
			}
		},

		/** Accept currently selected item and auto-advance to next */
		async acceptCurrent() {
			const state = getState();
			const selectedItem = state.queue[state.selectedIndex];
			if (!selectedItem) return { success: false, item: null };

			update((s) => ({ ...s, isSubmitting: true }));

			try {
				await triageApi.acceptSuggestion(selectedItem.message.id);

				changelogStore.addEntry({
					action: 'triage_accept',
					entityType: 'message',
					entityId: selectedItem.message.id,
					entityName: selectedItem.message.subject,
					canUndo: true
				});

				update((s) => {
					const newQueue = s.queue.filter((_, i) => i !== s.selectedIndex);
					const newSelectedIndex = Math.min(s.selectedIndex, newQueue.length - 1);
					return {
						...s,
						queue: newQueue,
						currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
						selectedIndex: newSelectedIndex,
						isSubmitting: false,
						actionHistory: [
							{ type: 'accept', item: selectedItem, index: s.selectedIndex, timestamp: new Date() },
							...s.actionHistory.slice(0, MAX_ACTION_HISTORY - 1)
						],
						stats: {
							...s.stats,
							totalProcessed: s.stats.totalProcessed + 1,
							accepted: s.stats.accepted + 1
						}
					};
				});

				return { success: true, item: selectedItem };
			} catch (error) {
				update((s) => ({
					...s,
					isSubmitting: false,
					error: error instanceof Error ? error.message : 'Failed to accept'
				}));
				return { success: false, item: null };
			}
		},

		/** Skip current item and advance */
		skipCurrent() {
			const state = getState();
			const selectedItem = state.queue[state.selectedIndex];
			if (!selectedItem) return { success: false, item: null };

			// Just advance to next item, don't remove from queue
			update((s) => ({
				...s,
				selectedIndex: Math.min(s.selectedIndex + 1, s.queue.length - 1),
				actionHistory: [
					{ type: 'skip', item: selectedItem, index: s.selectedIndex, timestamp: new Date() },
					...s.actionHistory.slice(0, MAX_ACTION_HISTORY - 1)
				]
			}));

			return { success: true, item: selectedItem };
		},

		/** Reclassify to different bucket */
		async reclassify(newBucket: StorageBucket, newTags?: OverlayTag[]) {
			const state = getState();
			const currentItem = state.queue[state.selectedIndex] ?? state.queue[state.currentIndex];
			if (!currentItem) return { success: false, item: null };

			const itemIndex = state.selectedIndex >= 0 ? state.selectedIndex : state.currentIndex;

			update((s) => ({ ...s, isSubmitting: true }));

			try {
				await triageApi.reclassify(currentItem.message.id, newBucket, newTags);

				changelogStore.addEntry({
					action: 'triage_reclassify',
					entityType: 'message',
					entityId: currentItem.message.id,
					entityName: currentItem.message.subject,
					canUndo: true
				});

				update((s) => {
					const newQueue = s.queue.filter((_, i) => i !== itemIndex);
					return {
						...s,
						queue: newQueue,
						currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
						selectedIndex: Math.min(s.selectedIndex, newQueue.length - 1),
						isSubmitting: false,
						actionHistory: [
							{
								type: 'reclassify',
								item: currentItem,
								index: itemIndex,
								newBucket,
								timestamp: new Date()
							},
							...s.actionHistory.slice(0, MAX_ACTION_HISTORY - 1)
						],
						stats: {
							...s.stats,
							totalProcessed: s.stats.totalProcessed + 1,
							reclassified: s.stats.reclassified + 1
						}
					};
				});

				return { success: true, item: currentItem };
			} catch (error) {
				update((s) => ({
					...s,
					isSubmitting: false,
					error: error instanceof Error ? error.message : 'Failed to reclassify'
				}));
				return { success: false, item: null };
			}
		},

		/** Defer for later */
		async defer(notes?: string) {
			const state = getState();
			const currentItem = state.queue[state.selectedIndex] ?? state.queue[state.currentIndex];
			if (!currentItem) return { success: false, item: null };

			const itemIndex = state.selectedIndex >= 0 ? state.selectedIndex : state.currentIndex;

			update((s) => ({ ...s, isSubmitting: true }));

			try {
				await triageApi.deferMessage(currentItem.message.id, notes);

				update((s) => {
					const newQueue = s.queue.filter((_, i) => i !== itemIndex);
					return {
						...s,
						queue: newQueue,
						currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
						selectedIndex: Math.min(s.selectedIndex, newQueue.length - 1),
						isSubmitting: false,
						actionHistory: [
							{ type: 'defer', item: currentItem, index: itemIndex, timestamp: new Date() },
							...s.actionHistory.slice(0, MAX_ACTION_HISTORY - 1)
						],
						stats: {
							...s.stats,
							totalProcessed: s.stats.totalProcessed + 1,
							deferred: s.stats.deferred + 1
						}
					};
				});

				return { success: true, item: currentItem };
			} catch (error) {
				update((s) => ({
					...s,
					isSubmitting: false,
					error: error instanceof Error ? error.message : 'Failed to defer'
				}));
				return { success: false, item: null };
			}
		},

		/** Skip current item */
		skip() {
			update((s) => ({
				...s,
				currentIndex: Math.min(s.currentIndex + 1, s.queue.length - 1)
			}));
		},

		/** Go to previous item */
		previous() {
			update((s) => ({
				...s,
				currentIndex: Math.max(s.currentIndex - 1, 0)
			}));
		},

		/** Go to specific item */
		goTo(index: number) {
			update((s) => ({
				...s,
				currentIndex: Math.max(0, Math.min(index, s.queue.length - 1))
			}));
		},

		/** Undo last action */
		async undoLast() {
			const state = getState();
			const lastAction = state.actionHistory[0];

			if (!lastAction) return { success: false, action: null };

			try {
				await triageApi.undoLastDecision();

				update((s) => {
					// Re-insert the item at its original position
					const newQueue = [...s.queue];
					newQueue.splice(lastAction.index, 0, lastAction.item);

					return {
						...s,
						queue: newQueue,
						selectedIndex: lastAction.index,
						actionHistory: s.actionHistory.slice(1),
						stats: {
							...s.stats,
							totalProcessed: Math.max(0, s.stats.totalProcessed - 1),
							accepted:
								lastAction.type === 'accept' ? Math.max(0, s.stats.accepted - 1) : s.stats.accepted,
							reclassified:
								lastAction.type === 'reclassify'
									? Math.max(0, s.stats.reclassified - 1)
									: s.stats.reclassified,
							deferred:
								lastAction.type === 'defer' ? Math.max(0, s.stats.deferred - 1) : s.stats.deferred
						}
					};
				});

				return { success: true, action: lastAction };
			} catch (error) {
				update((s) => ({
					...s,
					error: error instanceof Error ? error.message : 'Failed to undo'
				}));
				return { success: false, action: null };
			}
		},

		/** Bulk accept all checked items */
		async bulkAccept() {
			const state = getState();
			const checkedItems = state.queue.filter((item) => state.checkedIds.has(item.message.id));

			if (checkedItems.length === 0) return { success: false, count: 0, failed: 0 };

			update((s) => ({ ...s, isSubmitting: true }));

			// Use Promise.allSettled to handle partial failures gracefully
			const results = await Promise.allSettled(
				checkedItems.map((item) => triageApi.acceptSuggestion(item.message.id))
			);

			// Track which items succeeded vs failed
			const succeededIds = new Set<string>();
			let failedCount = 0;

			results.forEach((result, index) => {
				if (result.status === 'fulfilled') {
					succeededIds.add(checkedItems[index].message.id);
				} else {
					failedCount++;
				}
			});

			const succeededCount = succeededIds.size;

			update((s) => {
				// Only remove items that actually succeeded
				const newQueue = s.queue.filter((item) => !succeededIds.has(item.message.id));
				// Keep failed items checked so user knows which failed
				const newCheckedIds = new Set(
					Array.from(s.checkedIds).filter((id) => !succeededIds.has(id))
				);
				return {
					...s,
					queue: newQueue,
					currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
					selectedIndex: Math.min(s.selectedIndex, newQueue.length - 1),
					checkedIds: newCheckedIds,
					isSubmitting: false,
					error: failedCount > 0 ? `Failed to accept ${failedCount} item(s)` : null,
					stats: {
						...s.stats,
						totalProcessed: s.stats.totalProcessed + succeededCount,
						accepted: s.stats.accepted + succeededCount
					}
				};
			});

			return { success: succeededCount > 0, count: succeededCount, failed: failedCount };
		},

		/** Bulk move all checked items to a specific bucket */
		async bulkMove(targetBucket: StorageBucket) {
			const state = getState();
			const checkedItems = state.queue.filter((item) => state.checkedIds.has(item.message.id));

			if (checkedItems.length === 0) return { success: false, count: 0, failed: 0 };

			update((s) => ({ ...s, isSubmitting: true }));

			// Use Promise.allSettled to handle partial failures gracefully
			const results = await Promise.allSettled(
				checkedItems.map((item) => triageApi.reclassify(item.message.id, targetBucket))
			);

			// Track which items succeeded vs failed
			const succeededIds = new Set<string>();
			let failedCount = 0;

			results.forEach((result, index) => {
				if (result.status === 'fulfilled') {
					succeededIds.add(checkedItems[index].message.id);
				} else {
					failedCount++;
				}
			});

			const succeededCount = succeededIds.size;

			update((s) => {
				// Only remove items that actually succeeded
				const newQueue = s.queue.filter((item) => !succeededIds.has(item.message.id));
				// Keep failed items checked so user knows which failed
				const newCheckedIds = new Set(
					Array.from(s.checkedIds).filter((id) => !succeededIds.has(id))
				);
				return {
					...s,
					queue: newQueue,
					currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
					selectedIndex: Math.min(s.selectedIndex, newQueue.length - 1),
					checkedIds: newCheckedIds,
					isSubmitting: false,
					error: failedCount > 0 ? `Failed to move ${failedCount} item(s)` : null,
					stats: {
						...s.stats,
						totalProcessed: s.stats.totalProcessed + succeededCount,
						reclassified: s.stats.reclassified + succeededCount
					}
				};
			});

			return {
				success: succeededCount > 0,
				count: succeededCount,
				failed: failedCount,
				bucket: targetBucket
			};
		},

		/** Bulk archive all checked items */
		async bulkArchive() {
			const state = getState();
			const checkedItems = state.queue.filter((item) => state.checkedIds.has(item.message.id));

			if (checkedItems.length === 0) return { success: false, count: 0, failed: 0 };

			update((s) => ({ ...s, isSubmitting: true }));

			// Use Promise.allSettled to handle partial failures gracefully
			const results = await Promise.allSettled(
				checkedItems.map((item) => triageApi.reclassify(item.message.id, 'archive'))
			);

			// Track which items succeeded vs failed
			const succeededIds = new Set<string>();
			let failedCount = 0;

			results.forEach((result, index) => {
				if (result.status === 'fulfilled') {
					succeededIds.add(checkedItems[index].message.id);
				} else {
					failedCount++;
				}
			});

			const succeededCount = succeededIds.size;

			update((s) => {
				// Only remove items that actually succeeded
				const newQueue = s.queue.filter((item) => !succeededIds.has(item.message.id));
				// Keep failed items checked so user knows which failed
				const newCheckedIds = new Set(
					Array.from(s.checkedIds).filter((id) => !succeededIds.has(id))
				);
				return {
					...s,
					queue: newQueue,
					currentIndex: Math.min(s.currentIndex, newQueue.length - 1),
					selectedIndex: Math.min(s.selectedIndex, newQueue.length - 1),
					checkedIds: newCheckedIds,
					isSubmitting: false,
					error: failedCount > 0 ? `Failed to archive ${failedCount} item(s)` : null,
					stats: {
						...s.stats,
						totalProcessed: s.stats.totalProcessed + succeededCount,
						reclassified: s.stats.reclassified + succeededCount
					}
				};
			});

			return { success: succeededCount > 0, count: succeededCount, failed: failedCount };
		},

		/** Clear error */
		clearError() {
			update((s) => ({ ...s, error: null }));
		},

		/** Reset store */
		reset() {
			set(initialState);
		}
	};
}

export const triageStore = createTriageStore();

// Derived stores
export const triageQueue = derived(triageStore, ($s) => $s.queue);
export const currentTriageItem = derived(triageStore, ($s) => $s.queue[$s.currentIndex] ?? null);
export const triageIndex = derived(triageStore, ($s) => $s.currentIndex);
export const triageQueueLength = derived(triageStore, ($s) => $s.queue.length);
export const triageLoading = derived(triageStore, ($s) => $s.isLoading);
export const triageSubmitting = derived(triageStore, ($s) => $s.isSubmitting);
export const triageError = derived(triageStore, ($s) => $s.error);
export const triageStats = derived(triageStore, ($s) => $s.stats);
export const selectedTriageIndex = derived(triageStore, ($s) => $s.selectedIndex);
export const selectedTriageItem = derived(triageStore, ($s) => $s.queue[$s.selectedIndex] ?? null);
export const checkedTriageIds = derived(triageStore, ($s) => $s.checkedIds);
export const triageActionHistory = derived(triageStore, ($s) => $s.actionHistory);
export const canUndo = derived(triageStore, ($s) => $s.actionHistory.length > 0);
export const triageProgress = derived(triageStore, ($s) => {
	const total = $s.queue.length + $s.stats.totalProcessed;
	const processed = $s.stats.totalProcessed;
	return {
		total,
		processed,
		percentage: total > 0 ? Math.round((processed / total) * 100) : 0,
		isComplete: $s.queue.length === 0 && total > 0
	};
});
