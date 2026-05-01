<script lang="ts">
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { goto } from '$app/navigation';
	import type { ClassifiedMessage } from '$lib/types/api';
	import SearchResultRow from './SearchResultRow.svelte';
	import NoResults from './NoResults.svelte';
	import VirtualList from '$lib/components/shared/VirtualList.svelte';
	import SkeletonList from '$lib/components/shared/SkeletonList.svelte';

	export let results: ClassifiedMessage[] = [];
	export let query = '';
	export let hasFilters = false;
	export let hasMore = false;
	export let isLoadingMore = false;
	export let isLoading = false;

	// Virtual scrolling threshold
	const VIRTUAL_THRESHOLD = 100;
	const ITEM_HEIGHT = 96; // Height of each search result row

	let containerEl: HTMLDivElement;
	let virtualList: VirtualList;
	let observer: IntersectionObserver | null = null;
	let loadMoreTrigger: HTMLDivElement;

	const dispatch = createEventDispatcher<{
		loadMore: void;
		select: { message: ClassifiedMessage; index: number };
	}>();

	// Use virtual scrolling when results exceed threshold
	$: useVirtualScrolling = results.length > VIRTUAL_THRESHOLD;

	onMount(() => {
		// Set up infinite scroll with IntersectionObserver (for non-virtual mode)
		observer = new IntersectionObserver(
			(entries) => {
				if (entries[0].isIntersecting && hasMore && !isLoadingMore) {
					dispatch('loadMore');
				}
			},
			{ threshold: 0.1 }
		);

		if (loadMoreTrigger) {
			observer.observe(loadMoreTrigger);
		}
	});

	onDestroy(() => {
		observer?.disconnect();
	});

	function handleResultClick(event: CustomEvent<{ message: ClassifiedMessage; index: number }>) {
		dispatch('select', event.detail);
		// Navigate to message detail
		goto(`/messages/${event.detail.message.id}`);
	}

	function handleReachEnd() {
		if (hasMore && !isLoadingMore) {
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

	// Re-observe when hasMore changes (for non-virtual mode)
	$: if (observer && loadMoreTrigger && !useVirtualScrolling) {
		observer.disconnect();
		if (hasMore) {
			observer.observe(loadMoreTrigger);
		}
	}
</script>

{#if isLoading && results.length === 0}
	<SkeletonList variant="search" count={5} />
{:else if results.length === 0}
	<NoResults {query} {hasFilters} />
{:else if !useVirtualScrolling}
	<!-- Regular list for small result sets -->
	<div
		bind:this={containerEl}
		class="flex-1 overflow-y-auto"
		role="listbox"
		aria-label="Search results"
	>
		<div class="divide-y divide-bg-tertiary">
			{#each results as message, index (message.id)}
				<SearchResultRow {message} {query} {index} on:click={handleResultClick} />
			{/each}
		</div>

		<!-- Load more trigger -->
		<div bind:this={loadMoreTrigger} class="py-4">
			{#if isLoadingMore}
				<div class="flex items-center justify-center gap-2 text-text-muted">
					<svg class="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
						<circle
							class="opacity-25"
							cx="12"
							cy="12"
							r="10"
							stroke="currentColor"
							stroke-width="4"
						/>
						<path
							class="opacity-75"
							fill="currentColor"
							d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
						/>
					</svg>
					<span class="text-sm">Loading more...</span>
				</div>
			{:else if hasMore}
				<button
					class="w-full py-3 text-sm text-accent-blue hover:text-accent-blue/80 transition-colors"
					on:click={() => dispatch('loadMore')}
				>
					Load more results
				</button>
			{:else if results.length > 0}
				<p class="text-center text-sm text-text-muted py-4">End of results</p>
			{/if}
		</div>
	</div>
{:else}
	<!-- Virtual list for large result sets -->
	<VirtualList
		bind:this={virtualList}
		items={results}
		itemHeight={ITEM_HEIGHT}
		bufferSize={8}
		keyFn={getItemKey}
		containerClass="flex-1"
		on:reachEnd={handleReachEnd}
		let:item
		let:index
	>
		{@const message = asMessage(item)}
		<SearchResultRow {message} {query} {index} on:click={handleResultClick} />

		<svelte:fragment slot="empty">
			<NoResults {query} {hasFilters} />
		</svelte:fragment>
	</VirtualList>

	<!-- Load more indicator for virtual list -->
	{#if isLoadingMore}
		<div
			class="flex items-center justify-center py-4 border-t border-bg-tertiary gap-2 text-text-muted"
		>
			<svg class="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
				<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
				<path
					class="opacity-75"
					fill="currentColor"
					d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
				/>
			</svg>
			<span class="text-sm">Loading more...</span>
		</div>
	{:else if !hasMore && results.length > 0}
		<p class="text-center text-sm text-text-muted py-4 border-t border-bg-tertiary">
			End of results • {results.length} total
		</p>
	{/if}

	<!-- Virtual scroll indicator -->
	<div class="text-center text-xs text-text-muted py-2">
		(virtual scroll) {results.length} results
	</div>
{/if}
