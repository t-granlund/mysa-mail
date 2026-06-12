<script lang="ts">
	import { goto } from '$app/navigation';
	import { Card, Icon } from '$lib/components/ui';
	import { GroupsList, GroupFilters } from '$lib/components/groups';
	import {
		groupsStore,
		groupsLoading,
		hasMoreGroups,
		groupsSortBy,
		groupsFilters
	} from '$lib/stores/groups';
	import type { PageData } from './$types';
	import type { EmailGroup } from '$lib/types/api';
	import type { GroupSortBy, GroupFilters as GroupFiltersType } from '$lib/stores/groups';

	export let data: PageData;

	// Local state
	let searchTerm = '';
	let showFilters = false;

	// Initialize store with page data
	$: if (data.groups.length > 0) {
		// The page data is the initial load, store manages subsequent loads
	}

	// Filter groups locally by search term
	$: displayGroups = searchTerm
		? data.groups.filter(
				(g) =>
					g.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
					g.subject?.toLowerCase().includes(searchTerm.toLowerCase()) ||
					g.members.some(
						(m) =>
							m.name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
							m.address.toLowerCase().includes(searchTerm.toLowerCase())
					)
			)
		: data.groups;

	// Check if we have active filters
	$: hasActiveFilters = Object.keys($groupsFilters).length > 0 || searchTerm.length > 0;

	function handleGroupSelect(e: CustomEvent<{ group: EmailGroup }>) {
		goto(`/groups/${e.detail.group.id}`);
	}

	function handleSortChange(e: CustomEvent<{ sortBy: GroupSortBy }>) {
		groupsStore.setSort(e.detail.sortBy);
	}

	function handleFilterChange(e: CustomEvent<{ filters: GroupFiltersType }>) {
		groupsStore.setFilters(e.detail.filters);
	}

	function handleClearFilters() {
		searchTerm = '';
		groupsStore.clearFilters();
	}

	function handleLoadMore() {
		groupsStore.loadMoreGroups();
	}
</script>

<svelte:head>
	<title>Groups | Mysa Mail</title>
	<meta name="description" content="Browse email conversations grouped by participants" />
</svelte:head>

<div class="p-6 max-w-6xl mx-auto space-y-6">
	<!-- Page header -->
	<header class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
		<div>
			<h1 class="text-2xl font-bold text-text-primary flex items-center gap-2">
				<Icon name="Users" size={32} />
				Email Groups
			</h1>
			<p class="text-text-secondary mt-1">Follow conversations across multiple emails</p>
		</div>

		<!-- Stats summary -->
		{#if data.stats}
			<div class="flex items-center gap-4">
				<div class="text-center px-4 py-2 bg-bg-secondary rounded-lg">
					<p class="text-2xl font-bold text-text-primary">{data.stats.totalGroups}</p>
					<p class="text-xs text-text-muted">Total groups</p>
				</div>
				<div class="text-center px-4 py-2 bg-bg-secondary rounded-lg">
					<p class="text-2xl font-bold text-text-primary">
						{data.stats.averageMessageCount.toFixed(1)}
					</p>
					<p class="text-xs text-text-muted">Avg messages</p>
				</div>
			</div>
		{/if}
	</header>

	<!-- Search bar -->
	<div class="flex items-center gap-4">
		<div class="flex-1 relative">
			<div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
				<svg
					class="w-5 h-5 text-text-muted"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
					/>
				</svg>
			</div>
			<input
				type="search"
				bind:value={searchTerm}
				placeholder="Search groups by name, subject, or participants..."
				class="w-full pl-10 pr-4 py-2.5 rounded-xl border border-bg-tertiary bg-bg-primary
					   text-text-primary placeholder:text-text-muted
					   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent
					   transition-shadow"
			/>
		</div>

		<!-- Toggle filters -->
		<button
			on:click={() => (showFilters = !showFilters)}
			class="flex items-center gap-2 px-4 py-2.5 rounded-xl border
				   {showFilters || hasActiveFilters
				? 'border-accent-blue bg-accent-blue/5 text-accent-blue'
				: 'border-bg-tertiary bg-bg-secondary text-text-secondary hover:bg-bg-tertiary'}
				   transition-colors"
			aria-expanded={showFilters}
		>
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
				/>
			</svg>
			Filters
			{#if hasActiveFilters}
				<span class="w-2 h-2 rounded-full bg-accent-blue"></span>
			{/if}
		</button>
	</div>

	<!-- Filters panel -->
	{#if showFilters}
		<GroupFilters
			filters={$groupsFilters}
			isExpanded={true}
			on:filterChange={handleFilterChange}
			on:clear={handleClearFilters}
		/>
	{/if}

	<!-- Groups list -->
	<GroupsList
		groups={displayGroups}
		isLoading={$groupsLoading}
		hasMore={$hasMoreGroups}
		sortBy={$groupsSortBy}
		hasFilters={hasActiveFilters}
		{searchTerm}
		on:selectGroup={handleGroupSelect}
		on:sortChange={handleSortChange}
		on:loadMore={handleLoadMore}
		on:clearFilters={handleClearFilters}
	/>

	<!-- Keyboard hint -->
	{#if displayGroups.length > 0}
		<div class="text-center text-sm text-text-muted">
			<kbd class="px-1.5 py-0.5 text-xs font-mono bg-bg-secondary rounded">↑↓</kbd>
			to navigate,
			<kbd class="px-1.5 py-0.5 text-xs font-mono bg-bg-secondary rounded">Enter</kbd>
			to open
		</div>
	{/if}
</div>
