<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { SortOption } from '$lib/stores/search';

	export let totalCount = 0;
	export let executionTimeMs = 0;
	export let sortBy: SortOption = 'relevance';

	const dispatch = createEventDispatcher<{
		sort: { sortBy: SortOption };
	}>();

	const sortOptions: { value: SortOption; label: string }[] = [
		{ value: 'relevance', label: 'Relevance' },
		{ value: 'newest', label: 'Newest first' },
		{ value: 'oldest', label: 'Oldest first' }
	];

	function formatTime(ms: number): string {
		if (ms < 1000) {
			return `${ms}ms`;
		}
		return `${(ms / 1000).toFixed(2)}s`;
	}

	function handleSortChange(event: Event) {
		const target = event.target as HTMLSelectElement;
		dispatch('sort', { sortBy: target.value as SortOption });
	}
</script>

<div
	class="flex items-center justify-between py-3 px-4 bg-white dark:bg-dark-surface-secondary border-b border-bg-tertiary dark:border-dark-border"
>
	<!-- Results count -->
	<div class="text-sm text-text-muted">
		Found
		<span class="font-semibold text-text-primary">{totalCount.toLocaleString()}</span>
		{totalCount === 1 ? 'result' : 'results'}
		{#if executionTimeMs > 0}
			<span class="text-text-muted">in {formatTime(executionTimeMs)}</span>
		{/if}
	</div>

	<!-- Sort dropdown -->
	<div class="flex items-center gap-2">
		<label for="sort-select" class="text-sm text-text-muted">Sort by:</label>
		<select
			id="sort-select"
			value={sortBy}
			on:change={handleSortChange}
			class="text-sm border border-bg-tertiary dark:border-dark-border rounded-lg px-3 py-1.5 bg-white dark:bg-dark-surface-tertiary
				   text-text-primary focus:outline-none focus:ring-2 focus:ring-accent-blue
				   cursor-pointer hover:bg-bg-secondary transition-colors"
		>
			{#each sortOptions as option}
				<option value={option.value}>{option.label}</option>
			{/each}
		</select>
	</div>
</div>
