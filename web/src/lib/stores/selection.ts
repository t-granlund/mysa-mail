// Selection Store Factory - Reusable selection state management
// Provides a factory function to create selection stores for any list of items
import { writable, derived, get, type Readable } from 'svelte/store';

/** Selection state shape */
export interface SelectionState<T> {
	selectedIds: Set<string>;
	lastSelectedId: string | null;
	items: T[];
}

/** Selection store interface */
export interface SelectionStore<T> extends Readable<SelectionState<T>> {
	/** Select a single item by ID */
	select(id: string): void;
	/** Deselect a single item by ID */
	deselect(id: string): void;
	/** Toggle selection for an item */
	toggle(id: string): void;
	/** Select all items */
	selectAll(): void;
	/** Deselect all items */
	deselectAll(): void;
	/** Select items matching a predicate */
	selectWhere(predicate: (item: T) => boolean): void;
	/** Deselect items matching a predicate */
	deselectWhere(predicate: (item: T) => boolean): void;
	/** Toggle items matching a predicate */
	toggleWhere(predicate: (item: T) => boolean): void;
	/** Select a range from last selected to target (for shift+click) */
	selectRange(targetId: string): void;
	/** Update the items list (for when data changes) */
	setItems(items: T[]): void;
	/** Check if an ID is selected */
	isSelected(id: string): boolean;
	/** Get array of selected IDs */
	getSelectedIds(): string[];
	/** Get array of selected items */
	getSelectedItems(): T[];
}

/** Derived stores for convenience */
export interface SelectionDerived<T> {
	selectedIds: Readable<Set<string>>;
	selectedCount: Readable<number>;
	isAllSelected: Readable<boolean>;
	isSomeSelected: Readable<boolean>;
	isNoneSelected: Readable<boolean>;
	selectedItems: Readable<T[]>;
}

/**
 * Create a selection store for a list of items
 * @param initialItems - Initial list of items
 * @param getId - Function to extract ID from an item (defaults to item.id)
 */
export function createSelectionStore<T extends { id?: string }>(
	initialItems: T[] = [],
	getId: (item: T) => string = (item) => item.id ?? ''
): SelectionStore<T> & SelectionDerived<T> {
	const { subscribe, set, update } = writable<SelectionState<T>>({
		selectedIds: new Set(),
		lastSelectedId: null,
		items: initialItems
	});

	// Helper to get current state
	const getState = (): SelectionState<T> => get({ subscribe });

	// Core store methods
	const store: SelectionStore<T> = {
		subscribe,

		select(id: string) {
			update((s) => ({
				...s,
				selectedIds: new Set([...s.selectedIds, id]),
				lastSelectedId: id
			}));
		},

		deselect(id: string) {
			update((s) => {
				const newSelected = new Set(s.selectedIds);
				newSelected.delete(id);
				return {
					...s,
					selectedIds: newSelected,
					lastSelectedId: s.lastSelectedId === id ? null : s.lastSelectedId
				};
			});
		},

		toggle(id: string) {
			update((s) => {
				const newSelected = new Set(s.selectedIds);
				if (newSelected.has(id)) {
					newSelected.delete(id);
					return {
						...s,
						selectedIds: newSelected,
						lastSelectedId: s.lastSelectedId === id ? null : s.lastSelectedId
					};
				} else {
					newSelected.add(id);
					return {
						...s,
						selectedIds: newSelected,
						lastSelectedId: id
					};
				}
			});
		},

		selectAll() {
			update((s) => ({
				...s,
				selectedIds: new Set(s.items.map(getId)),
				lastSelectedId: s.items.length > 0 ? getId(s.items[s.items.length - 1]) : null
			}));
		},

		deselectAll() {
			update((s) => ({
				...s,
				selectedIds: new Set(),
				lastSelectedId: null
			}));
		},

		selectWhere(predicate: (item: T) => boolean) {
			update((s) => {
				const matching = s.items.filter(predicate).map(getId);
				return {
					...s,
					selectedIds: new Set([...s.selectedIds, ...matching]),
					lastSelectedId: matching.length > 0 ? matching[matching.length - 1] : s.lastSelectedId
				};
			});
		},

		deselectWhere(predicate: (item: T) => boolean) {
			update((s) => {
				const matching = new Set(s.items.filter(predicate).map(getId));
				const newSelected = new Set([...s.selectedIds].filter((id) => !matching.has(id)));
				return {
					...s,
					selectedIds: newSelected,
					lastSelectedId: matching.has(s.lastSelectedId ?? '') ? null : s.lastSelectedId
				};
			});
		},

		toggleWhere(predicate: (item: T) => boolean) {
			update((s) => {
				const matching = s.items.filter(predicate).map(getId);
				const allSelected = matching.every((id) => s.selectedIds.has(id));

				if (allSelected) {
					// Deselect all matching
					const toDeselect = new Set(matching);
					return {
						...s,
						selectedIds: new Set([...s.selectedIds].filter((id) => !toDeselect.has(id))),
						lastSelectedId: toDeselect.has(s.lastSelectedId ?? '') ? null : s.lastSelectedId
					};
				} else {
					// Select all matching
					return {
						...s,
						selectedIds: new Set([...s.selectedIds, ...matching]),
						lastSelectedId: matching.length > 0 ? matching[matching.length - 1] : s.lastSelectedId
					};
				}
			});
		},

		selectRange(targetId: string) {
			update((s) => {
				const lastId = s.lastSelectedId;
				if (!lastId) {
					// No previous selection, just select the target
					return {
						...s,
						selectedIds: new Set([...s.selectedIds, targetId]),
						lastSelectedId: targetId
					};
				}

				// Find indices of last selected and target
				const ids = s.items.map(getId);
				const lastIndex = ids.indexOf(lastId);
				const targetIndex = ids.indexOf(targetId);

				if (lastIndex === -1 || targetIndex === -1) {
					// Can't find one of them, just select target
					return {
						...s,
						selectedIds: new Set([...s.selectedIds, targetId]),
						lastSelectedId: targetId
					};
				}

				// Select all items in range
				const start = Math.min(lastIndex, targetIndex);
				const end = Math.max(lastIndex, targetIndex);
				const rangeIds = ids.slice(start, end + 1);

				return {
					...s,
					selectedIds: new Set([...s.selectedIds, ...rangeIds]),
					lastSelectedId: targetId
				};
			});
		},

		setItems(items: T[]) {
			update((s) => {
				// Keep only selected IDs that still exist in new items
				const newIds = new Set(items.map(getId));
				const validSelected = new Set([...s.selectedIds].filter((id) => newIds.has(id)));
				return {
					...s,
					items,
					selectedIds: validSelected,
					lastSelectedId: newIds.has(s.lastSelectedId ?? '') ? s.lastSelectedId : null
				};
			});
		},

		isSelected(id: string): boolean {
			return getState().selectedIds.has(id);
		},

		getSelectedIds(): string[] {
			return [...getState().selectedIds];
		},

		getSelectedItems(): T[] {
			const state = getState();
			return state.items.filter((item) => state.selectedIds.has(getId(item)));
		}
	};

	// Derived stores
	const selectedIds = derived({ subscribe }, ($s) => $s.selectedIds);
	const selectedCount = derived({ subscribe }, ($s) => $s.selectedIds.size);
	const isAllSelected = derived({ subscribe }, ($s) => 
		$s.items.length > 0 && $s.selectedIds.size === $s.items.length
	);
	const isSomeSelected = derived({ subscribe }, ($s) => 
		$s.selectedIds.size > 0 && $s.selectedIds.size < $s.items.length
	);
	const isNoneSelected = derived({ subscribe }, ($s) => $s.selectedIds.size === 0);
	const selectedItems = derived({ subscribe }, ($s) => 
		$s.items.filter((item) => $s.selectedIds.has(getId(item)))
	);

	return {
		...store,
		selectedIds,
		selectedCount,
		isAllSelected,
		isSomeSelected,
		isNoneSelected,
		selectedItems
	};
}

/**
 * Create a simple selection store with inline ID extraction
 * Convenience wrapper for items with 'id' property
 */
export function createSimpleSelectionStore<T extends { id: string }>(initialItems: T[] = []) {
	return createSelectionStore(initialItems, (item) => item.id);
}

/** Type for predefined filter functions */
export type SelectionFilter<T> = (item: T) => boolean;

/** Common filters for email items */
export const emailFilters = {
	read: <T extends { isRead?: boolean }>(item: T) => item.isRead === true,
	unread: <T extends { isRead?: boolean }>(item: T) => item.isRead !== true,
	flagged: <T extends { flag?: { flagStatus?: string } }>(item: T) => 
		item.flag?.flagStatus === 'flagged',
	unflagged: <T extends { flag?: { flagStatus?: string } }>(item: T) => 
		item.flag?.flagStatus !== 'flagged',
	hasAttachments: <T extends { hasAttachments?: boolean }>(item: T) => 
		item.hasAttachments === true,
	highImportance: <T extends { importance?: string }>(item: T) => 
		item.importance === 'high'
};
