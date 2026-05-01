<script lang="ts">
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import EmailRow from './EmailRow.svelte';
	import BucketEmptyState from './BucketEmptyState.svelte';
	import VirtualList from '$lib/components/shared/VirtualList.svelte';
	import SkeletonList from '$lib/components/shared/SkeletonList.svelte';
	import type { ClassifiedMessage, StorageBucket } from '$lib/types/api';

	export let messages: ClassifiedMessage[] = [];
	export let selectedIndex: number = -1;
	export let bucket: StorageBucket;
	export let isLoading: boolean = false;
	export let checkedIds: Set<string> = new Set();
	export let showCheckboxes: boolean = false;

	// Virtual scrolling threshold
	const VIRTUAL_THRESHOLD = 100;
	const ITEM_HEIGHT = 72; // Height of each email row

	const dispatch = createEventDispatcher<{
		select: { message: ClassifiedMessage; index: number };
		open: { message: ClassifiedMessage };
		archive: { message: ClassifiedMessage };
		markRead: { message: ClassifiedMessage };
		loadMore: void;
		check: { message: ClassifiedMessage; checked: boolean };
	}>();

	// Use virtual scrolling when messages exceed threshold
	$: useVirtualScrolling = messages.length > VIRTUAL_THRESHOLD;

	// Derive whether to show checkboxes (when any are checked)
	$: showCheckboxesComputed = showCheckboxes || checkedIds.size > 0;

	let listContainer: HTMLDivElement;
	let virtualList: VirtualList;

	// Keyboard navigation
	function handleKeydown(event: KeyboardEvent) {
		// Ignore if typing in an input
		if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
			return;
		}

		switch (event.key) {
			case 'j': // Next
			case 'ArrowDown':
				event.preventDefault();
				navigateDown();
				break;
			case 'k': // Previous
			case 'ArrowUp':
				event.preventDefault();
				navigateUp();
				break;
			case 'Enter': // Open
			case 'o':
				event.preventDefault();
				openSelected();
				break;
			case 'e': // Archive
				event.preventDefault();
				archiveSelected();
				break;
		}
	}

	function navigateDown() {
		if (messages.length === 0) return;
		const newIndex = Math.min(selectedIndex + 1, messages.length - 1);
		if (newIndex !== selectedIndex) {
			selectedIndex = newIndex;
			dispatch('select', { message: messages[newIndex], index: newIndex });
			scrollToSelected();
		}
	}

	function navigateUp() {
		if (messages.length === 0) return;
		const newIndex = Math.max(selectedIndex - 1, 0);
		if (newIndex !== selectedIndex) {
			selectedIndex = newIndex;
			dispatch('select', { message: messages[newIndex], index: newIndex });
			scrollToSelected();
		}
	}

	function openSelected() {
		if (selectedIndex >= 0 && selectedIndex < messages.length) {
			const message = messages[selectedIndex];
			dispatch('open', { message });
			goto(`/messages/${message.id}`);
		}
	}

	function archiveSelected() {
		if (selectedIndex >= 0 && selectedIndex < messages.length) {
			dispatch('archive', { message: messages[selectedIndex] });
		}
	}

	function scrollToSelected() {
		if (useVirtualScrolling && virtualList) {
			virtualList.scrollToIndex(selectedIndex);
			return;
		}

		if (!listContainer) return;
		const selectedEl = listContainer.querySelector(`[data-index="${selectedIndex}"]`);
		if (selectedEl) {
			selectedEl.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
		}
	}

	// Handle row selection
	function handleRowSelect(e: CustomEvent<{ message: ClassifiedMessage; index: number }>) {
		selectedIndex = e.detail.index;
		dispatch('select', e.detail);
	}

	// Handle row open (double-click)
	function handleRowOpen(e: CustomEvent<{ message: ClassifiedMessage }>) {
		dispatch('open', e.detail);
		goto(`/messages/${e.detail.message.id}`);
	}

	// Handle row archive
	function handleRowArchive(e: CustomEvent<{ message: ClassifiedMessage }>) {
		dispatch('archive', e.detail);
	}

	// Handle row mark read
	function handleRowMarkRead(e: CustomEvent<{ message: ClassifiedMessage }>) {
		dispatch('markRead', e.detail);
	}

	// Handle row check
	function handleRowCheck(e: CustomEvent<{ message: ClassifiedMessage; checked: boolean }>) {
		dispatch('check', e.detail);
	}

	// Handle virtual list reaching end
	function handleReachEnd() {
		dispatch('loadMore');
	}

	// Infinite scroll (for non-virtual mode)
	function handleScroll(e: Event) {
		const target = e.target as HTMLDivElement;
		const { scrollTop, scrollHeight, clientHeight } = target;

		// Load more when within 200px of bottom
		if (scrollHeight - scrollTop - clientHeight < 200) {
			dispatch('loadMore');
		}
	}

	// Key function for virtual list
	function getItemKey(item: unknown): string {
		return (item as ClassifiedMessage).id;
	}

	// Type-safe item accessor for virtual list
	function asMessage(item: unknown): ClassifiedMessage {
		return item as ClassifiedMessage;
	}

	onMount(() => {
		window.addEventListener('keydown', handleKeydown);
	});

	onDestroy(() => {
		window.removeEventListener('keydown', handleKeydown);
	});
</script>

<!-- Regular list for small datasets -->
{#if !useVirtualScrolling}
	<div
		bind:this={listContainer}
		class="flex-1 overflow-y-auto bg-white dark:bg-dark-surface"
		role="listbox"
		aria-label="Email list"
		on:scroll={handleScroll}
	>
		{#if isLoading && messages.length === 0}
			<SkeletonList variant="email" count={5} />
		{:else if messages.length === 0}
			<BucketEmptyState {bucket} />
		{:else}
			{#each messages as message, index (message.id)}
				<div data-index={index}>
					<EmailRow
						{message}
						{index}
						selected={selectedIndex === index}
						checked={checkedIds.has(message.id)}
						showCheckbox={showCheckboxesComputed}
						on:select={handleRowSelect}
						on:open={handleRowOpen}
						on:archive={handleRowArchive}
						on:markRead={handleRowMarkRead}
						on:check={handleRowCheck}
					/>
				</div>
			{/each}

			<!-- Loading more indicator -->
			{#if isLoading}
				<div class="flex items-center justify-center py-4">
					<div
						class="w-6 h-6 border-2 border-accent-blue border-t-transparent rounded-full animate-spin"
					></div>
					<span class="ml-2 text-sm text-text-muted">Loading more...</span>
				</div>
			{/if}
		{/if}
	</div>
{:else}
	<!-- Virtual list for large datasets -->
	<VirtualList
		bind:this={virtualList}
		items={messages}
		itemHeight={ITEM_HEIGHT}
		bufferSize={10}
		keyFn={getItemKey}
		containerClass="flex-1 bg-white dark:bg-dark-surface"
		on:reachEnd={handleReachEnd}
		let:item
		let:index
	>
		{@const message = asMessage(item)}
		<EmailRow
			{message}
			{index}
			selected={selectedIndex === index}
			checked={checkedIds.has(message.id)}
			showCheckbox={showCheckboxesComputed}
			on:select={handleRowSelect}
			on:open={handleRowOpen}
			on:archive={handleRowArchive}
			on:markRead={handleRowMarkRead}
			on:check={handleRowCheck}
		/>

		<svelte:fragment slot="empty">
			<BucketEmptyState {bucket} />
		</svelte:fragment>
	</VirtualList>

	<!-- Loading more indicator for virtual list -->
	{#if isLoading && messages.length > 0}
		<div class="flex items-center justify-center py-4 border-t border-bg-tertiary">
			<div
				class="w-6 h-6 border-2 border-accent-blue border-t-transparent rounded-full animate-spin"
			></div>
			<span class="ml-2 text-sm text-text-muted">Loading more...</span>
		</div>
	{/if}
{/if}

<!-- Keyboard hints -->
<div class="bg-bg-secondary border-t border-bg-tertiary px-4 py-2">
	<div class="flex items-center justify-center gap-4 text-xs text-text-muted">
		<span
			><kbd
				class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono"
				>j</kbd
			>
			/
			<kbd
				class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono"
				>k</kbd
			> navigate</span
		>
		<span
			><kbd
				class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono"
				>Enter</kbd
			> open</span
		>
		<span
			><kbd
				class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono"
				>e</kbd
			> archive</span
		>
		{#if useVirtualScrolling}
			<span class="text-accent-blue">(virtual scroll)</span>
		{/if}
	</div>
</div>
