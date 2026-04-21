<script lang="ts">
	import { fade, fly } from 'svelte/transition';
	import { Icon } from '$lib/components/ui';

	export let total = 0;
	export let processed = 0;
	export let isComplete = false;

	$: percentage = total > 0 ? Math.round((processed / total) * 100) : 0;
	$: remaining = total - processed;

	// Color based on progress
	$: barColor = percentage >= 100
		? 'bg-accent-green'
		: percentage >= 50
			? 'bg-accent-blue'
			: 'bg-accent-amber';
</script>

<div class="flex items-center gap-3">
	<!-- Progress bar -->
	<div class="flex-1 h-2 bg-bg-tertiary rounded-full overflow-hidden">
		<div
			class="h-full {barColor} transition-all duration-300 ease-out"
			style="width: {percentage}%"
		></div>
	</div>

	<!-- Stats -->
	<div class="flex items-center gap-2 text-sm">
		{#if isComplete}
			<span
				class="text-accent-green font-semibold flex items-center gap-1"
				in:fly={{ x: 10, duration: 300 }}
			>
				<Icon name="CheckCircle2" size={20} class="text-semantic-success" />
				Complete!
			</span>
		{:else}
			<span class="text-text-secondary">
				<span class="font-semibold text-text-primary">{processed}</span>
				of
				<span class="font-semibold text-text-primary">{total}</span>
				triaged
			</span>
			<span class="text-text-muted">({percentage}%)</span>
		{/if}
	</div>

	<!-- Remaining badge -->
	{#if remaining > 0 && !isComplete}
		<div class="px-2 py-0.5 bg-accent-amber/10 text-accent-amber text-xs font-medium rounded-full">
			{remaining} left
		</div>
	{/if}
</div>
