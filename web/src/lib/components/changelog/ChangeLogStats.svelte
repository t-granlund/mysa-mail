<!-- ChangeLogStats.svelte - Summary statistics -->
<script lang="ts">
	import { changelogStats } from '$lib/stores/changelog';
	import Icon from '$lib/components/ui/Icon.svelte';

	type StatItem = {
		label: string;
		value: number;
		icon: string;
		color: string;
	};

	$: stats = [
		{
			label: 'Actions today',
			value: $changelogStats.actionsToday,
			icon: 'Zap',
			color: 'text-accent-blue'
		},
		{
			label: 'Messages triaged',
			value: $changelogStats.messagesTriaged,
			icon: 'CheckCircle',
			color: 'text-accent-green'
		},
		{
			label: 'Rules created',
			value: $changelogStats.rulesCreated,
			icon: 'FileText',
			color: 'text-accent-purple'
		},
		{
			label: 'Undoable actions',
			value: $changelogStats.undoableCount,
			icon: 'RotateCcw',
			color: 'text-accent-amber'
		}
	] satisfies StatItem[];
</script>

<div class="grid grid-cols-2 md:grid-cols-4 gap-4">
	{#each stats as stat (stat.label)}
		<div
			class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border shadow-soft dark:shadow-dark-soft p-4"
		>
			<div class="flex items-center gap-2 mb-1">
				<Icon name={stat.icon} size={18} />
				<span class="text-2xl font-bold {stat.color}">{stat.value}</span>
			</div>
			<p class="text-xs text-text-muted">{stat.label}</p>
		</div>
	{/each}
</div>
