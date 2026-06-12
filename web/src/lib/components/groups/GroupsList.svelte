<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import GroupCard from './GroupCard.svelte';
	import EmptyGroupsState from './EmptyGroupsState.svelte';
	import VirtualList from '$lib/components/shared/VirtualList.svelte';
	import SkeletonList from '$lib/components/shared/SkeletonList.svelte';
	import { Dropdown } from '$lib/components/ui';
	import type { EmailGroup } from '$lib/types/api';
	import type { GroupSortBy } from '$lib/stores/groups';

	export let groups: EmailGroup[] = [];
	export let isLoading = false;
	export let hasMore = false;
	export let sortBy: GroupSortBy = 'latestMessage';
	export let hasFilters = false;
	export let searchTerm = '';

	// Virtual scrolling threshold
	const VIRTUAL_THRESHOLD = 50;
	const ITEM_HEIGHT = 120; // Approximate height of GroupCard

	let virtualList: VirtualList;

	const dispatch = createEventDispatcher<{
		selectGroup: { group: EmailGroup };
		loadMore: void;
		sortChange: { sortBy: GroupSortBy };
		clearFilters: void;
	}>();

	// Use virtual scrolling when groups exceed threshold
	$: useVirtualScrolling = groups.length > VIRTUAL_THRESHOLD;

	const sortOptions: { id: GroupSortBy; label: string; icon: string }[] = [
		{ id: 'latestMessage', label: 'Recent activity', icon: 'Clock' },
		{ id: 'messageCount', label: 'Message count', icon: 'BarChart2' },
		{ id: 'participantCount', label: 'Participants', icon: 'Users' }
	];

	$: currentSortLabel = sortOptions.find((o) => o.id === sortBy)?.label || 'Sort';

	function handleGroupClick(e: CustomEvent<{ group: EmailGroup }>) {
		dispatch('selectGroup', e.detail);
	}

	function handleSortChange(value: GroupSortBy) {
		dispatch('sortChange', { sortBy: value });
	}

	function handleDropdownChange(e: CustomEvent<string | string[]>) {
		const value = Array.isArray(e.detail) ? e.detail[0] : e.detail;
		if (value) handleSortChange(value as GroupSortBy);
	}

	function handleLoadMore() {
		dispatch('loadMore');
	}

	function handleReachEnd() {
		if (hasMore && !isLoading) {
			dispatch('loadMore');
		}
	}

	// Key function for virtual list
	function getItemKey(item: unknown): string {
		return (item as EmailGroup).id;
	}

	// Type-safe item accessor for virtual list
	function asGroup(item: unknown): EmailGroup {
		return item as EmailGroup;
	}
</script>

<div class="space-y-4">
	<!-- Header with sort -->
	<div class="flex items-center justify-between">
		<p class="text-sm text-text-muted">
			{groups.length} group{groups.length !== 1 ? 's' : ''}
			{#if hasFilters}
				<span class="text-accent-blue">(filtered)</span>
			{/if}
			{#if useVirtualScrolling}
				<span class="text-accent-green text-xs">(virtual)</span>
			{/if}
		</p>

		<!-- Sort dropdown -->
		<Dropdown
			items={sortOptions.map((opt) => ({ id: opt.id, label: `${opt.icon} ${opt.label}` }))}
			selected={sortBy}
			on:change={handleDropdownChange}
		>
			<button
				class="flex items-center gap-2 px-3 py-1.5 text-sm rounded-lg
					   bg-bg-secondary hover:bg-bg-tertiary text-text-secondary
					   transition-colors"
			>
				<svg
					class="w-4 h-4"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M3 4h13M3 8h9m-9 4h6m4 0l4-4m0 0l4 4m-4-4v12"
					/>
				</svg>
				{currentSortLabel}
			</button>
		</Dropdown>
	</div>

	<!-- Loading state -->
	{#if isLoading && groups.length === 0}
		<SkeletonList variant="group" count={5} />
	{:else if groups.length === 0}
		<EmptyGroupsState {hasFilters} {searchTerm} on:clearFilters={() => dispatch('clearFilters')} />
	{:else if !useVirtualScrolling}
		<!-- Regular list for small datasets -->
		<ul class="space-y-3" role="list" aria-label="Email groups">
			{#each groups as group (group.id)}
				<li>
					<GroupCard {group} on:click={handleGroupClick} />
				</li>
			{/each}
		</ul>
	{:else}
		<!-- Virtual list for large datasets -->
		<VirtualList
			bind:this={virtualList}
			items={groups}
			itemHeight={ITEM_HEIGHT}
			bufferSize={5}
			keyFn={getItemKey}
			containerClass="max-h-[600px]"
			on:reachEnd={handleReachEnd}
			let:item
		>
			{@const group = asGroup(item)}
			<div class="py-1.5">
				<GroupCard {group} on:click={handleGroupClick} />
			</div>

			<svelte:fragment slot="empty">
				<EmptyGroupsState
					{hasFilters}
					{searchTerm}
					on:clearFilters={() => dispatch('clearFilters')}
				/>
			</svelte:fragment>
		</VirtualList>
	{/if}

	<!-- Loading more indicator -->
	{#if isLoading && groups.length > 0}
		<div class="flex justify-center py-4">
			<div class="flex items-center gap-2 text-text-muted">
				<svg class="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
					<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"
					></circle>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					></path>
				</svg>
				<span>Loading more...</span>
			</div>
		</div>
	{/if}

	<!-- Load more button (for non-virtual mode) -->
	{#if hasMore && !isLoading && !useVirtualScrolling}
		<div class="flex justify-center pt-4">
			<button
				on:click={handleLoadMore}
				class="px-6 py-2 text-sm font-medium rounded-lg
					   bg-bg-secondary text-text-secondary
					   hover:bg-bg-tertiary hover:text-text-primary
					   transition-colors"
			>
				Load more groups
			</button>
		</div>
	{/if}
</div>
