<script lang="ts">
	type Padding = 'none' | 'sm' | 'md' | 'lg';

	export let selected = false;
	export let hoverable = false;
	export let padding: Padding = 'md';

	const paddingClasses: Record<Padding, string> = {
		none: '',
		sm: 'p-3',
		md: 'p-4',
		lg: 'p-6'
	};

	$: classes = [
		'bg-white dark:bg-dark-surface-secondary rounded-xl border transition-all duration-150',
		paddingClasses[padding],
		selected
			? 'border-accent-blue shadow-medium dark:shadow-dark-medium ring-2 ring-accent-blue/20'
			: 'border-bg-tertiary dark:border-dark-border shadow-soft dark:shadow-dark-soft',
		hoverable && !selected
			? 'hover:shadow-medium dark:hover:shadow-dark-medium hover:border-bg-secondary dark:hover:border-dark-border cursor-pointer'
			: ''
	].join(' ');
</script>

<!-- svelte-ignore a11y-no-noninteractive-tabindex -->
{#if hoverable}
	<div
		class={classes}
		role="button"
		tabindex="0"
		aria-pressed={selected}
		{...$$restProps}
		on:click
		on:keydown={(e) => (e.key === 'Enter' || e.key === ' ') && e.currentTarget.click()}
	>
		<slot />
	</div>
{:else}
	<div class={classes} {...$$restProps}>
		<slot />
	</div>
{/if}
