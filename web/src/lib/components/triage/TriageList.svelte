<script lang="ts">
	import { createEventDispatcher, onMount, afterUpdate, tick } from 'svelte';
	import TriageRow from './TriageRow.svelte';
	import EmptyTriageState from './EmptyTriageState.svelte';
	import VirtualList from '$lib/components/shared/VirtualList.svelte';
	import SkeletonList from '$lib/components/shared/SkeletonList.svelte';
	import type { TriageItem } from '$lib/types/api';

	export let items: TriageItem[] = [];
	export let selectedIndex = -1;
	export let checkedIds: Set<string> = new Set();
	export let stats = { accepted: 0, reclassified: 0, deferred: 0 };
	export let isLoading: boolean = false;

	// Virtual scrolling threshold
	const VIRTUAL_THRESHOLD = 50;
	const ITEM_HEIGHT = 72; // Height of each triage row

	let listContainer: HTMLElement;
	let virtualList: VirtualList;
	const rowElements: HTMLElement[] = [];

	const dispatch = createEventDispatcher<{
		select: { item: TriageItem; index: number };
		check: { id: string; checked: boolean };
		accept: { item: TriageItem; index: number };
		skip: { item: TriageItem; index: number };
	}>();

	// Use virtual scrolling when items exceed threshold
	$: useVirtualScrolling = items.length > VIRTUAL_THRESHOLD;

	// Auto-scroll to keep selected item in view
	async function scrollToSelected() {
		await tick();

		if (useVirtualScrolling && virtualList) {
			virtualList.scrollToIndex(selectedIndex);
			return;
		}

		if (selectedIndex >= 0 && selectedIndex < rowElements.length && listContainer) {
			const row = rowElements[selectedIndex];
			if (row) {
				const containerRect = listContainer.getBoundingClientRect();
				const rowRect = row.getBoundingClientRect();

				// Check if row is above visible area
				if (rowRect.top < containerRect.top) {
					row.scrollIntoView({ behavior: 'smooth', block: 'start' });
				}
				// Check if row is below visible area
				else if (rowRect.bottom > containerRect.bottom) {
					row.scrollIntoView({ behavior: 'smooth', block: 'end' });
				}
			}
		}
	}

	// Watch for selectedIndex changes
	$: if (selectedIndex >= 0) {
		scrollToSelected();
	}

	function handleSelect(e: CustomEvent<{ item: TriageItem; index: number }>) {
		dispatch('select', e.detail);
	}

	function handleCheck(item: TriageItem, e: CustomEvent<{ checked: boolean }>) {
		dispatch('check', { id: item.message.id, checked: e.detail.checked });
	}

	function handleAccept(item: TriageItem, index: number) {
		dispatch('accept', { item, index });
	}

	function handleSkip(item: TriageItem, index: number) {
		dispatch('skip', { item, index });
	}

	// Store references to row elements for scrolling
	function setRowRef(el: HTMLElement | null, index: number) {
		if (el) {
			rowElements[index] = el;
		}
	}

	// Key function for virtual list
	function getItemKey(item: unknown, index: number): string {
		return (item as TriageItem).message.id;
	}

	// Type-safe item accessor for virtual list
	function asTriageItem(item: unknown): TriageItem {
		return item as TriageItem;
	}
</script>

<div
	bind:this={listContainer}
	class="flex-1 overflow-y-auto focus:outline-none"
	class:hidden={useVirtualScrolling}
	tabindex="0"
	role="listbox"
	aria-label="Triage queue"
	aria-activedescendant={selectedIndex >= 0 ? `triage-row-${selectedIndex}` : undefined}
>
	{#if isLoading && items.length === 0}
		<SkeletonList variant="triage" count={5} />
	{:else if items.length === 0}
		<EmptyTriageState {stats} />
	{:else if !useVirtualScrolling}
		<!-- Regular rendering for small lists -->
		{#each items as item, index (item.message.id)}
			<div bind:this={rowElements[index]} id="triage-row-{index}">
				<TriageRow
					{item}
					{index}
					selected={selectedIndex === index}
					checked={checkedIds.has(item.message.id)}
					on:select={handleSelect}
					on:check={(e) => handleCheck(item, e)}
					on:accept={() => handleAccept(item, index)}
					on:reject={() => handleSkip(item, index)}
				/>
			</div>
		{/each}
	{/if}
</div>

<!-- Virtual scrolling for large lists -->
{#if useVirtualScrolling && items.length > 0}
	<VirtualList
		bind:this={virtualList}
		{items}
		itemHeight={ITEM_HEIGHT}
		bufferSize={5}
		keyFn={getItemKey}
		containerClass="flex-1"
		let:item
		let:index
	>
		{@const triageItem = asTriageItem(item)}
		<TriageRow
			item={triageItem}
			{index}
			selected={selectedIndex === index}
			checked={checkedIds.has(triageItem.message.id)}
			on:select={handleSelect}
			on:check={(e) => handleCheck(triageItem, e)}
			on:accept={() => handleAccept(triageItem, index)}
			on:reject={() => handleSkip(triageItem, index)}
		/>

		<svelte:fragment slot="empty">
			<EmptyTriageState {stats} />
		</svelte:fragment>
	</VirtualList>
{/if}
