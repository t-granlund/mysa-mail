<script lang="ts">
	import { onMount, onDestroy, tick, createEventDispatcher } from 'svelte';
	import { createVirtualList, type VirtualListState } from '$lib/utils/virtualList';
	import { throttle } from '$lib/utils/debounce';

	// Props
	export let items: unknown[] = [];
	export let itemHeight: number = 60;
	export let bufferSize: number = 5;
	export let containerClass: string = '';
	export let keyFn: (item: unknown, index: number) => string | number = (_, i) => i;

	const dispatch = createEventDispatcher<{
		scroll: { scrollTop: number; scrollHeight: number; clientHeight: number };
		reachEnd: void;
		reachStart: void;
	}>( );

	// State
	let container: HTMLDivElement;
	let containerHeight = 400;
	let scrollTop = 0;
	let state: VirtualListState = {
		startIndex: 0,
		endIndex: 0,
		paddingTop: 0,
		paddingBottom: 0,
		visibleItems: [],
		totalHeight: 0
	};

	// Create virtual list controller
	$: virtualList = createVirtualList(items, { itemHeight, bufferSize });

	// Update state when items or scroll changes
	$: if (virtualList && containerHeight > 0) {
		state = virtualList.getState(scrollTop, containerHeight);
	}

	// Sync items with virtual list
	$: virtualList?.updateItems(items);

	// Throttled scroll handler
	const handleScroll = throttle((e: Event) => {
		const target = e.target as HTMLDivElement;
		scrollTop = target.scrollTop;

		dispatch('scroll', {
			scrollTop: target.scrollTop,
			scrollHeight: target.scrollHeight,
			clientHeight: target.clientHeight
		});

		// Check for reaching boundaries
		if (target.scrollTop + target.clientHeight >= target.scrollHeight - 50) {
			dispatch('reachEnd');
		}

		if (target.scrollTop <= 50) {
			dispatch('reachStart');
		}
	}, 16); // ~60fps

	// ResizeObserver for container
	let resizeObserver: ResizeObserver | null = null;

	onMount(() => {
		if (container) {
			containerHeight = container.clientHeight;

			resizeObserver = new ResizeObserver((entries) => {
				for (const entry of entries) {
					containerHeight = entry.contentRect.height;
				}
			});
			resizeObserver.observe(container);
		}
	});

	onDestroy(() => {
		resizeObserver?.disconnect();
		handleScroll.cancel();
	});

	// Public methods
	export async function scrollToIndex(index: number, behavior: ScrollBehavior = 'smooth'): Promise<void> {
		if (!container || !virtualList) return;

		const targetScrollTop = virtualList.scrollToIndex(index);
		container.scrollTo({ top: targetScrollTop, behavior });

		await tick();
		scrollTop = container.scrollTop;
	}

	export function scrollToTop(behavior: ScrollBehavior = 'smooth'): void {
		container?.scrollTo({ top: 0, behavior });
	}

	export function scrollToBottom(behavior: ScrollBehavior = 'smooth'): void {
		if (!container) return;
		container.scrollTo({ top: container.scrollHeight, behavior });
	}

	export function getVisibleRange(): { start: number; end: number } {
		return { start: state.startIndex, end: state.endIndex };
	}
</script>

<div
	bind:this={container}
	class="virtual-list-container overflow-y-auto {containerClass}"
	on:scroll={handleScroll}
	role="list"
>
	{#if items.length === 0}
		<slot name="empty">
			<div class="flex items-center justify-center h-full text-text-muted">
				No items
			</div>
		</slot>
	{:else}
		<!-- Spacer for items above viewport -->
		<div style="height: {state.paddingTop}px" aria-hidden="true" />

		<!-- Visible items -->
		{#each state.visibleItems as item, i (keyFn(item, state.startIndex + i))}
			<div
				class="virtual-list-item"
				style="height: {itemHeight}px"
				role="listitem"
				data-index={state.startIndex + i}
			>
				<slot {item} index={state.startIndex + i} />
			</div>
		{/each}

		<!-- Spacer for items below viewport -->
		<div style="height: {state.paddingBottom}px" aria-hidden="true" />
	{/if}
</div>

<style>
	.virtual-list-container {
		will-change: transform;
		contain: strict;
	}

	.virtual-list-item {
		contain: layout style;
	}
</style>
