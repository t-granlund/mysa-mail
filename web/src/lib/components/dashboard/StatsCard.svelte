<script lang="ts">
	import { Icon } from '$lib/components/ui';

	export let title: string;
	export let value: string | number | undefined | null;
	export let icon = '';

	// Ensure value is never undefined/null for display
	$: displayValue = value ?? 0;
	export let trend: 'up' | 'down' | 'neutral' | null = null;
	export let trendValue = '';
	export let href = '';

	const trendColors = {
		up: 'text-accent-green',
		down: 'text-accent-red',
		neutral: 'text-text-muted'
	};

	const trendIcons = {
		up: '↑',
		down: '↓',
		neutral: '→'
	};
</script>

<svelte:element
	this={href ? 'a' : 'div'}
	{href}
	class="block p-4 bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border shadow-soft dark:shadow-dark-soft
		   {href ? 'hover:shadow-medium hover:border-bg-secondary transition-all cursor-pointer' : ''}"
>
	<div class="flex items-start justify-between">
		<div>
			<p class="text-sm text-text-muted">{title}</p>
			<p class="text-2xl font-bold text-text-primary mt-1">{displayValue}</p>
			{#if trend && trendValue}
				<p class="text-xs mt-1 {trendColors[trend]}">
					{trendIcons[trend]}
					{trendValue}
				</p>
			{/if}
		</div>
		{#if icon}
			<span class="text-2xl text-ink-secondary">
				<Icon name={icon} size={28} strokeWidth={1.5} />
			</span>
		{/if}
	</div>
</svelte:element>
