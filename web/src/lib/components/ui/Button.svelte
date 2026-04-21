<script lang="ts">
	import type { HTMLButtonAttributes } from 'svelte/elements';

	type Variant = 'primary' | 'secondary' | 'ghost' | 'danger';
	type Size = 'sm' | 'md' | 'lg';

	interface $$Props extends HTMLButtonAttributes {
		variant?: Variant;
		size?: Size;
		loading?: boolean;
		disabled?: boolean;
	}

	export let variant: Variant = 'primary';
	export let size: Size = 'md';
	export let loading = false;
	export let disabled = false;

	// IMPORTANT: These colors MUST have good contrast in both light and dark mode!
	// accent-blue maps to nordic-sage-500 (#6a8a79) - visible green
	// accent-red maps to ember-coral-600 (#c14d35) - visible red
	const variantClasses: Record<Variant, string> = {
		primary: 'bg-nordic-sage-500 text-white hover:bg-nordic-sage-600 active:bg-nordic-sage-700 dark:bg-nordic-sage-500 dark:hover:bg-nordic-sage-400',
		secondary: 'bg-paper-cream-200 dark:bg-spruce-deep-800 text-spruce-deep dark:text-paper-cream hover:bg-paper-cream-300 dark:hover:bg-spruce-deep-700 border border-paper-cream-400 dark:border-spruce-deep-600',
		ghost: 'bg-transparent text-spruce-deep-700 dark:text-spruce-deep-300 hover:bg-paper-cream-200 dark:hover:bg-spruce-deep-800 hover:text-spruce-deep dark:hover:text-paper-cream',
		danger: 'bg-ember-coral-600 text-white hover:bg-ember-coral-700 active:bg-ember-coral-800 dark:bg-ember-coral-600 dark:hover:bg-ember-coral-500'
	};

	// Minimum 44px touch target for mobile accessibility
	const sizeClasses: Record<Size, string> = {
		sm: 'px-3 py-1.5 text-sm gap-1.5 min-h-[36px]',
		md: 'px-4 py-2 text-sm gap-2 min-h-[44px]',
		lg: 'px-5 py-2.5 text-base gap-2 min-h-[48px]'
	};

	$: isDisabled = disabled || loading;
	$: classes = [
		'inline-flex items-center justify-center font-medium rounded-lg',
		'transition-all duration-150 ease-out',
		'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-nordic-sage focus-visible:ring-offset-2 dark:focus-visible:ring-offset-spruce-deep-950',
		'disabled:opacity-50 disabled:cursor-not-allowed disabled:pointer-events-none',
		'touch-manipulation', // Optimizes touch scrolling
		variantClasses[variant],
		sizeClasses[size]
	].join(' ');
</script>

<button
	class={classes}
	disabled={isDisabled}
	aria-disabled={isDisabled}
	aria-busy={loading}
	{...$$restProps}
	on:click
	on:keydown
>
	{#if loading}
		<svg
			class="animate-spin h-4 w-4"
			xmlns="http://www.w3.org/2000/svg"
			fill="none"
			viewBox="0 0 24 24"
			aria-hidden="true"
		>
			<circle
				class="opacity-25"
				cx="12"
				cy="12"
				r="10"
				stroke="currentColor"
				stroke-width="4"
			/>
			<path
				class="opacity-75"
				fill="currentColor"
				d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
			/>
		</svg>
	{/if}
	<slot />
</button>
