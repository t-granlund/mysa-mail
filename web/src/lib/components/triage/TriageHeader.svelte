<script lang="ts">
	import { Button, Dropdown } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import { triageStore, triageQueueLength, triageStats } from '$lib/stores';

	export let selectedCount = 0;
	export let onSelectAll: () => void = () => {};
	export let onClearSelection: () => void = () => {};
	export let onApplyAllSuggestions: () => void = () => {};

	type FilterOption = 'all' | 'high' | 'low';
	export let filter: FilterOption = 'all';
	export let onFilterChange: (filter: FilterOption) => void = () => {};

	const filterItems = [
		{ id: 'all', label: 'All items' },
		{ id: 'high', label: 'High confidence (90%+)' },
		{ id: 'low', label: 'Low confidence (<90%)' }
	];

	function handleFilterDropdownChange(e: CustomEvent<string | string[]>) {
		const value = Array.isArray(e.detail) ? e.detail[0] : e.detail;
		onFilterChange(value as FilterOption);
	}

	$: queueLength = $triageQueueLength;
	$: stats = $triageStats;
	$: processedCount = stats.totalProcessed;
</script>

<header class="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-bg-tertiary">
	<div class="flex items-center gap-4">
		<div>
			<h1 class="text-xl font-semibold text-text-primary flex items-center gap-2">
				<Icon name="Sparkles" size={20} class="text-sage-500" />
				<span>Needs Attention</span>
				{#if queueLength > 0}
					<span class="px-2 py-0.5 text-sm rounded-full bg-sage-100 text-sage-600 dark:bg-sage-900 dark:text-sage-300">
						{queueLength} {queueLength === 1 ? 'item' : 'items'} to review
					</span>
				{/if}
			</h1>
			{#if processedCount > 0}
				<p class="text-sm text-sage-500 mt-0.5">
					✓ {processedCount} organized this session — nice work!
				</p>
			{/if}
		</div>
	</div>

	<div class="flex items-center gap-3">
		<!-- Filter -->
		<div class="w-44">
			<Dropdown
				items={filterItems}
				selected={filter}
				placeholder="Filter"
				on:change={handleFilterDropdownChange}
			/>
		</div>

		<!-- Bulk Actions -->
		{#if selectedCount > 0}
			<div class="flex items-center gap-2">
				<span class="text-sm text-text-muted">{selectedCount} selected</span>
				<Button variant="ghost" size="sm" on:click={onClearSelection}>
					Clear
				</Button>
			</div>
		{:else}
			<Button variant="ghost" size="sm" on:click={onSelectAll}>
				Select All
			</Button>
		{/if}

		<Button variant="secondary" size="sm" on:click={onApplyAllSuggestions}>
			✓ Apply All Suggestions
		</Button>
	</div>
</header>
