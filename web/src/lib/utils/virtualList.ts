// Virtual List Implementation for Mysa Mail
// Renders only visible items + buffer for optimal performance

export interface VirtualListConfig {
	/** Estimated height of each item in pixels */
	itemHeight: number;
	/** Number of extra items to render above/below visible area */
	bufferSize?: number;
	/** Container height (if not using natural height) */
	containerHeight?: number;
}

export interface VirtualListState {
	/** Index of first visible item */
	startIndex: number;
	/** Index of last visible item */
	endIndex: number;
	/** Padding at top to maintain scroll position */
	paddingTop: number;
	/** Padding at bottom to maintain total height */
	paddingBottom: number;
	/** Items currently visible in viewport */
	visibleItems: unknown[];
	/** Total scrollable height */
	totalHeight: number;
}

export interface VariableHeightItem {
	id: string;
	height?: number;
}

/**
 * Creates a virtual list controller for efficiently rendering long lists.
 * Only renders visible items + a configurable buffer for smooth scrolling.
 */
export function createVirtualList<T>(
	items: T[],
	config: VirtualListConfig
): {
	getState: (scrollTop: number, containerHeight: number) => VirtualListState;
	scrollToIndex: (index: number) => number;
	updateItems: (newItems: T[]) => void;
} {
	const { itemHeight, bufferSize = 5 } = config;
	let currentItems = items;

	function getState(scrollTop: number, containerHeight: number): VirtualListState {
		const totalItems = currentItems.length;
		const totalHeight = totalItems * itemHeight;

		if (totalItems === 0) {
			return {
				startIndex: 0,
				endIndex: 0,
				paddingTop: 0,
				paddingBottom: 0,
				visibleItems: [],
				totalHeight: 0
			};
		}

		// Calculate visible range
		const visibleCount = Math.ceil(containerHeight / itemHeight);
		const scrolledItems = Math.floor(scrollTop / itemHeight);

		// Add buffer above and below
		const startIndex = Math.max(0, scrolledItems - bufferSize);
		const endIndex = Math.min(totalItems - 1, scrolledItems + visibleCount + bufferSize);

		// Calculate padding to maintain scroll position
		const paddingTop = startIndex * itemHeight;
		const paddingBottom = (totalItems - endIndex - 1) * itemHeight;

		// Slice visible items
		const visibleItems = currentItems.slice(startIndex, endIndex + 1);

		return {
			startIndex,
			endIndex,
			paddingTop,
			paddingBottom,
			visibleItems,
			totalHeight
		};
	}

	function scrollToIndex(index: number): number {
		return Math.max(0, index * itemHeight);
	}

	function updateItems(newItems: T[]): void {
		currentItems = newItems;
	}

	return {
		getState,
		scrollToIndex,
		updateItems
	};
}

/**
 * Variable height virtual list for items with different heights.
 * Uses cached height measurements for accurate positioning.
 */
export class VariableHeightVirtualList<T extends VariableHeightItem> {
	private items: T[] = [];
	private heights: Map<string, number> = new Map();
	private defaultHeight: number;
	private bufferSize: number;
	private positionCache: Map<number, number> = new Map();

	constructor(config: { defaultHeight: number; bufferSize?: number }) {
		this.defaultHeight = config.defaultHeight;
		this.bufferSize = config.bufferSize ?? 5;
	}

	setItems(items: T[]): void {
		this.items = items;
		this.positionCache.clear();
	}

	setItemHeight(id: string, height: number): void {
		if (this.heights.get(id) !== height) {
			this.heights.set(id, height);
			this.positionCache.clear(); // Invalidate position cache
		}
	}

	private getItemHeight(item: T): number {
		return this.heights.get(item.id) ?? item.height ?? this.defaultHeight;
	}

	private getItemPosition(index: number): number {
		if (this.positionCache.has(index)) {
			return this.positionCache.get(index)!;
		}

		let position = 0;
		for (let i = 0; i < index; i++) {
			position += this.getItemHeight(this.items[i]);
		}

		this.positionCache.set(index, position);
		return position;
	}

	getTotalHeight(): number {
		return this.items.reduce((sum, item) => sum + this.getItemHeight(item), 0);
	}

	getState(
		scrollTop: number,
		containerHeight: number
	): VirtualListState & { itemPositions: number[] } {
		if (this.items.length === 0) {
			return {
				startIndex: 0,
				endIndex: 0,
				paddingTop: 0,
				paddingBottom: 0,
				visibleItems: [],
				totalHeight: 0,
				itemPositions: []
			};
		}

		// Binary search for start index
		let startIndex = this.findIndexAtPosition(scrollTop);
		startIndex = Math.max(0, startIndex - this.bufferSize);

		// Find end index
		let endIndex = startIndex;
		let currentPosition = this.getItemPosition(startIndex);
		const targetEnd = scrollTop + containerHeight;

		while (endIndex < this.items.length - 1 && currentPosition < targetEnd) {
			currentPosition += this.getItemHeight(this.items[endIndex]);
			endIndex++;
		}
		endIndex = Math.min(this.items.length - 1, endIndex + this.bufferSize);

		// Calculate padding
		const paddingTop = this.getItemPosition(startIndex);
		const totalHeight = this.getTotalHeight();
		const lastItemEnd = this.getItemPosition(endIndex) + this.getItemHeight(this.items[endIndex]);
		const paddingBottom = totalHeight - lastItemEnd;

		// Slice visible items
		const visibleItems = this.items.slice(startIndex, endIndex + 1);

		// Calculate positions for visible items
		const itemPositions: number[] = [];
		let pos = paddingTop;
		for (let i = startIndex; i <= endIndex; i++) {
			itemPositions.push(pos);
			pos += this.getItemHeight(this.items[i]);
		}

		return {
			startIndex,
			endIndex,
			paddingTop,
			paddingBottom: Math.max(0, paddingBottom),
			visibleItems,
			totalHeight,
			itemPositions
		};
	}

	private findIndexAtPosition(position: number): number {
		let low = 0;
		let high = this.items.length - 1;

		while (low < high) {
			const mid = Math.floor((low + high) / 2);
			const itemPos = this.getItemPosition(mid);

			if (itemPos < position) {
				low = mid + 1;
			} else {
				high = mid;
			}
		}

		return low;
	}

	scrollToIndex(index: number): number {
		if (index < 0 || index >= this.items.length) return 0;
		return this.getItemPosition(index);
	}
}

/**
 * Hook-like function for use in Svelte components.
 * Returns reactive state based on scroll position.
 */
export function useVirtualList<T>(items: T[], config: VirtualListConfig) {
	const list = createVirtualList(items, config);
	let scrollTop = 0;
	let containerHeight = config.containerHeight ?? 400;

	return {
		setScroll(newScrollTop: number) {
			scrollTop = newScrollTop;
		},
		setContainerHeight(height: number) {
			containerHeight = height;
		},
		updateItems(newItems: T[]) {
			list.updateItems(newItems);
		},
		getState() {
			return list.getState(scrollTop, containerHeight);
		},
		scrollToIndex(index: number) {
			return list.scrollToIndex(index);
		}
	};
}
