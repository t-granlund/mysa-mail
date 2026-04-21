/**
 * RangeSelect - Svelte action for shift+click range selection
 *
 * This action enables shift+click behavior on list items for selecting ranges.
 * It tracks the last clicked item and when shift+click occurs, selects all items
 * between the last clicked and the newly clicked item.
 *
 * Usage:
 * ```svelte
 * <div use:rangeSelect={{ items, onSelect, getId }}>
 *   {#each items as item}
 *     <div data-id={item.id}>{item.name}</div>
 *   {/each}
 * </div>
 * ```
 */

import type { Action } from 'svelte/action';

export interface RangeSelectParams<T> {
	/** Array of items in the list */
	items: T[];
	/** Callback when range is selected - receives array of IDs */
	onRangeSelect: (ids: string[]) => void;
	/** Callback for single item toggle */
	onToggle: (id: string) => void;
	/** Function to extract ID from an item */
	getId: (item: T) => string;
	/** CSS selector for clickable items (default: '[data-id]') */
	itemSelector?: string;
}

export interface RangeSelectState {
	lastClickedId: string | null;
	lastClickedIndex: number;
}

/**
 * Svelte action for enabling range selection with shift+click
 */
export function rangeSelect<T>(
	node: HTMLElement,
	params: RangeSelectParams<T>
): { update: (params: RangeSelectParams<T>) => void; destroy: () => void } {
	let currentParams = params;
	let state: RangeSelectState = {
		lastClickedId: null,
		lastClickedIndex: -1
	};

	const itemSelector = params.itemSelector || '[data-id]';

	function handleClick(event: MouseEvent) {
		const target = event.target as HTMLElement;

		// Find the item element (could be the target or a parent)
		const itemEl = target.closest(itemSelector) as HTMLElement | null;
		if (!itemEl) return;

		const id = itemEl.dataset.id;
		if (!id) return;

		// Find the index of this item
		const ids = currentParams.items.map(currentParams.getId);
		const clickedIndex = ids.indexOf(id);
		if (clickedIndex === -1) return;

		if (event.shiftKey && state.lastClickedId !== null && state.lastClickedIndex >= 0) {
			// Range select: select all items between last clicked and this one
			const start = Math.min(state.lastClickedIndex, clickedIndex);
			const end = Math.max(state.lastClickedIndex, clickedIndex);
			const rangeIds = ids.slice(start, end + 1);

			currentParams.onRangeSelect(rangeIds);

			// Don't update lastClickedId on shift+click to allow extending the range
			event.preventDefault();
		} else {
			// Normal click: toggle single item
			currentParams.onToggle(id);

			// Update last clicked state
			state.lastClickedId = id;
			state.lastClickedIndex = clickedIndex;
		}
	}

	// Clear selection state on escape
	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			state.lastClickedId = null;
			state.lastClickedIndex = -1;
		}
	}

	node.addEventListener('click', handleClick);
	document.addEventListener('keydown', handleKeydown);

	return {
		update(newParams: RangeSelectParams<T>) {
			currentParams = newParams;

			// If items changed significantly, reset state
			const newIds = new Set(newParams.items.map(newParams.getId));
			if (state.lastClickedId && !newIds.has(state.lastClickedId)) {
				state.lastClickedId = null;
				state.lastClickedIndex = -1;
			}
		},
		destroy() {
			node.removeEventListener('click', handleClick);
			document.removeEventListener('keydown', handleKeydown);
		}
	};
}

/**
 * Helper function to create a range select handler
 * that works with a selection store
 */
export function createRangeSelectHandler<T extends { id: string }>(
	selectionStore: {
		selectRange: (targetId: string) => void;
		toggle: (id: string) => void;
	}
) {
	return {
		onRangeSelect: (ids: string[]) => {
			// Use the last ID in the range as the target for selectRange
			const targetId = ids[ids.length - 1];
			if (targetId) {
				selectionStore.selectRange(targetId);
			}
		},
		onToggle: (id: string) => {
			selectionStore.toggle(id);
		}
	};
}

export default rangeSelect;
