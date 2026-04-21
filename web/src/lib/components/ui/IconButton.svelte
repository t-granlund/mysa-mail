<script lang="ts">
	import type { HTMLButtonAttributes } from 'svelte/elements';

	type Variant = 'primary' | 'secondary' | 'ghost' | 'danger';
	type Size = 'sm' | 'md' | 'lg';

	interface $$Props extends HTMLButtonAttributes {
		tooltip?: string;
		variant?: Variant;
		size?: Size;
		disabled?: boolean;
	}

	export let tooltip = '';
	export let variant: Variant = 'ghost';
	export let size: Size = 'md';
	export let disabled = false;

	let showTooltip = false;
	let tooltipTimeout: ReturnType<typeof setTimeout>;

	const variantClasses: Record<Variant, string> = {
		primary: 'bg-accent-blue text-white hover:bg-accent-blue/90',
		secondary: 'bg-bg-tertiary text-text-primary hover:bg-bg-secondary',
		ghost: 'bg-transparent text-text-secondary hover:bg-bg-secondary hover:text-text-primary',
		danger: 'bg-transparent text-text-secondary hover:bg-accent-red/10 hover:text-accent-red'
	};

	const sizeClasses: Record<Size, string> = {
		sm: 'p-1.5 [&>svg]:w-4 [&>svg]:h-4',
		md: 'p-2 [&>svg]:w-5 [&>svg]:h-5',
		lg: 'p-2.5 [&>svg]:w-6 [&>svg]:h-6'
	};

	function handleMouseEnter() {
		if (tooltip) {
			tooltipTimeout = setTimeout(() => {
				showTooltip = true;
			}, 500);
		}
	}

	function handleMouseLeave() {
		clearTimeout(tooltipTimeout);
		showTooltip = false;
	}

	$: classes = [
		'relative inline-flex items-center justify-center rounded-lg',
		'transition-all duration-150 ease-out',
		'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2',
		'disabled:opacity-50 disabled:cursor-not-allowed',
		variantClasses[variant],
		sizeClasses[size]
	].join(' ');
</script>

<button
	class={classes}
	{disabled}
	aria-label={tooltip}
	title={tooltip}
	on:mouseenter={handleMouseEnter}
	on:mouseleave={handleMouseLeave}
	on:focus={handleMouseEnter}
	on:blur={handleMouseLeave}
	{...$$restProps}
	on:click
	on:keydown
>
	<slot />

	{#if showTooltip && tooltip}
		<div
			class="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 px-2 py-1
				   bg-text-primary text-white text-xs rounded whitespace-nowrap
				   animate-fade-in z-50 pointer-events-none"
			role="tooltip"
		>
			{tooltip}
			<div
				class="absolute top-full left-1/2 -translate-x-1/2 border-4 border-transparent border-t-text-primary"
			></div>
		</div>
	{/if}
</button>
