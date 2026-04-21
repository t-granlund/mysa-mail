<!-- ChangeLogFilters.svelte - Filter by action type -->
<script lang="ts">
	import {
		changelogStore,
		changelogFilter,
		type ChangelogFilterCategory
	} from '$lib/stores/changelog';
	import Icon from '$lib/components/ui/Icon.svelte';

	type FilterOption = {
		value: ChangelogFilterCategory;
		label: string;
		icon: string;
	};

	const filters: FilterOption[] = [
		{ value: 'all', label: 'All', icon: 'Layers' },
		{ value: 'triage', label: 'Triage', icon: 'Zap' },
		{ value: 'rules', label: 'Rules', icon: 'FileText' },
		{ value: 'subscriptions', label: 'Subscriptions', icon: 'Mail' },
		{ value: 'moves', label: 'Moves', icon: 'FolderInput' },
		{ value: 'deletes', label: 'Deletes', icon: 'Trash2' }
	];

	function setFilter(filter: ChangelogFilterCategory) {
		changelogStore.setFilter(filter);
	}
</script>

<div class="flex flex-wrap gap-2">
	{#each filters as filter (filter.value)}
		<button
			on:click={() => setFilter(filter.value)}
			class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-sm font-medium transition-colors"
			class:bg-accent-blue={$changelogFilter === filter.value}
			class:text-white={$changelogFilter === filter.value}
			class:bg-bg-tertiary={$changelogFilter !== filter.value}
			class:text-text-secondary={$changelogFilter !== filter.value}
			class:hover:bg-bg-secondary={$changelogFilter !== filter.value}
			aria-pressed={$changelogFilter === filter.value}
		>
			<Icon name={filter.icon} size={14} />
			{filter.label}
		</button>
	{/each}
</div>
