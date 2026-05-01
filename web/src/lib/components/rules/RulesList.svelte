<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Icon } from '$lib/components/ui';
	import RuleCard from './RuleCard.svelte';
	import RulesEmptyState from './RulesEmptyState.svelte';
	import SkeletonList from '$lib/components/shared/SkeletonList.svelte';
	import { debounce } from '$lib/utils/debounce';
	import type { Rule } from '$lib/types/api';

	export let rules: Rule[] = [];
	export let isLoading = false;

	const dispatch = createEventDispatcher<{
		create: void;
		createExample: { type: 'domain' | 'subject' | 'sender' };
		edit: Rule;
		duplicate: Rule;
		toggle: Rule;
		delete: Rule;
	}>();

	// Filter state
	type FilterStatus = 'all' | 'active' | 'inactive';
	let filterStatus: FilterStatus = 'all';
	let searchInput = '';
	let searchQuery = '';

	// Debounced search
	const debouncedSearch = debounce((value: string) => {
		searchQuery = value;
	}, 200);

	// Reactively update search with debouncing
	$: debouncedSearch(searchInput);

	// Sort state
	type SortBy = 'name' | 'created' | 'matches' | 'priority';
	let sortBy: SortBy = 'priority';
	let sortOrder: 'asc' | 'desc' = 'asc';

	// Apply filters and sorting
	$: filteredRules = applyFilters(rules, filterStatus, searchQuery);
	$: sortedRules = applySorting(filteredRules, sortBy, sortOrder);

	function applyFilters(rules: Rule[], status: FilterStatus, query: string): Rule[] {
		return rules.filter((rule) => {
			// Status filter
			if (status === 'active' && !rule.isActive) return false;
			if (status === 'inactive' && rule.isActive) return false;

			// Search filter
			if (query.trim()) {
				const q = query.toLowerCase();
				const matchesName = rule.name.toLowerCase().includes(q);
				const matchesDesc = rule.description?.toLowerCase().includes(q);
				const matchesCriteria = JSON.stringify(rule.matchingCriteria).toLowerCase().includes(q);
				if (!matchesName && !matchesDesc && !matchesCriteria) return false;
			}

			return true;
		});
	}

	function applySorting(rules: Rule[], by: SortBy, order: 'asc' | 'desc'): Rule[] {
		const sorted = [...rules].sort((a, b) => {
			let comparison = 0;

			switch (by) {
				case 'name':
					comparison = a.name.localeCompare(b.name);
					break;
				case 'created':
					comparison = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
					break;
				case 'matches':
					comparison = a.matchCount - b.matchCount;
					break;
				case 'priority':
					comparison = a.priority - b.priority;
					break;
			}

			return order === 'asc' ? comparison : -comparison;
		});

		return sorted;
	}

	function toggleSortOrder() {
		sortOrder = sortOrder === 'asc' ? 'desc' : 'asc';
	}

	function clearSearch() {
		searchInput = '';
		searchQuery = '';
	}

	const statusOptions: { id: FilterStatus; label: string }[] = [
		{ id: 'all', label: 'All' },
		{ id: 'active', label: 'Active' },
		{ id: 'inactive', label: 'Inactive' }
	];

	const sortOptions: { id: SortBy; label: string }[] = [
		{ id: 'priority', label: 'Priority' },
		{ id: 'name', label: 'Name' },
		{ id: 'created', label: 'Created' },
		{ id: 'matches', label: 'Matches' }
	];
</script>

<div class="space-y-4">
	<!-- Filters bar -->
	<div class="flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
		<!-- Search -->
		<div class="relative flex-1 max-w-md">
			<svg
				class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
				/>
			</svg>
			<input
				type="text"
				bind:value={searchInput}
				placeholder="Search rules..."
				class="w-full pl-10 pr-4 py-2 border border-bg-tertiary rounded-lg
					   text-text-primary placeholder:text-text-muted
					   focus:outline-none focus:border-accent-blue focus:ring-2 focus:ring-accent-blue/20"
			/>
			{#if searchInput}
				<button
					on:click={clearSearch}
					class="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-text-muted hover:text-text-primary"
					aria-label="Clear search"
				>
					<svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 18L18 6M6 6l12 12"
						/>
					</svg>
				</button>
			{/if}
		</div>

		<div class="flex items-center gap-3">
			<!-- Status filter -->
			<div class="flex items-center bg-bg-secondary rounded-lg p-1">
				{#each statusOptions as option}
					<button
						on:click={() => (filterStatus = option.id)}
						class="px-3 py-1.5 text-sm font-medium rounded-md transition-colors
							   {filterStatus === option.id
							? 'bg-white dark:bg-dark-surface-secondary text-text-primary shadow-sm'
							: 'text-text-muted hover:text-text-secondary'}"
					>
						{option.label}
					</button>
				{/each}
			</div>

			<!-- Sort -->
			<div class="flex items-center gap-1">
				<select
					bind:value={sortBy}
					class="px-3 py-2 text-sm border border-bg-tertiary dark:border-dark-border rounded-lg
						   text-text-primary bg-white dark:bg-dark-surface-tertiary
						   focus:outline-none focus:border-accent-blue"
				>
					{#each sortOptions as option}
						<option value={option.id}>{option.label}</option>
					{/each}
				</select>

				<button
					on:click={toggleSortOrder}
					class="p-2 border border-bg-tertiary rounded-lg text-text-muted
						   hover:text-text-primary hover:bg-bg-secondary transition-colors"
					title={sortOrder === 'asc' ? 'Ascending' : 'Descending'}
				>
					<svg
						class="w-4 h-4 transition-transform {sortOrder === 'desc' ? 'rotate-180' : ''}"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M3 4h13M3 8h9m-9 4h6m4 0l4-4m0 0l4 4m-4-4v12"
						/>
					</svg>
				</button>
			</div>
		</div>
	</div>

	<!-- Results count -->
	{#if rules.length > 0}
		<p class="text-sm text-text-muted">
			Showing {sortedRules.length} of {rules.length} rule{rules.length !== 1 ? 's' : ''}
			{#if searchQuery.trim()}
				<button on:click={clearSearch} class="ml-2 text-accent-blue hover:underline">
					Clear search
				</button>
			{/if}
		</p>
	{/if}

	<!-- Loading state -->
	{#if isLoading}
		<div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
			<SkeletonList variant="rule" count={4} />
		</div>

		<!-- Empty state -->
	{:else if rules.length === 0}
		<RulesEmptyState
			on:create={() => dispatch('create')}
			on:createExample={(e) => dispatch('createExample', e.detail)}
		/>

		<!-- No results -->
	{:else if sortedRules.length === 0}
		<div class="text-center py-12">
			<span class="text-4xl mb-4 block text-ink-secondary"
				><Icon name="SearchX" size={48} strokeWidth={1.5} /></span
			>
			<h3 class="text-lg font-medium text-text-primary mb-2">No rules found</h3>
			<p class="text-text-muted mb-4">No rules match your current filters.</p>
			<button
				on:click={() => {
					clearSearch();
					filterStatus = 'all';
				}}
				class="text-accent-blue hover:underline"
			>
				Clear all filters
			</button>
		</div>

		<!-- Rules list -->
	{:else}
		<div class="grid grid-cols-1 lg:grid-cols-2 gap-4" role="list">
			{#each sortedRules as rule (rule.id)}
				<RuleCard
					{rule}
					on:edit={(e) => dispatch('edit', e.detail)}
					on:duplicate={(e) => dispatch('duplicate', e.detail)}
					on:toggle={(e) => dispatch('toggle', e.detail)}
					on:delete={(e) => dispatch('delete', e.detail)}
				/>
			{/each}
		</div>
	{/if}
</div>
