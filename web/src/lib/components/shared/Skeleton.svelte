<script lang="ts">
	/**
	 * Skeleton loading component with multiple variants.
	 * Provides visual feedback while content is loading.
	 */

	export let variant: 'text' | 'avatar' | 'card' | 'row' | 'button' | 'circle' | 'rect' = 'text';
	export let width: string = '';
	export let height: string = '';
	export let lines: number = 1;
	export let animate: boolean = true;
	export let rounded: 'none' | 'sm' | 'md' | 'lg' | 'full' = 'md';

	// Compute classes based on variant
	$: variantClasses = getVariantClasses(variant);
	$: roundedClass = getRoundedClass(rounded);

	function getVariantClasses(v: typeof variant): string {
		switch (v) {
			case 'text':
				return 'h-4 w-full';
			case 'avatar':
				return 'h-10 w-10 rounded-full';
			case 'card':
				return 'h-32 w-full rounded-lg';
			case 'row':
				return 'h-16 w-full';
			case 'button':
				return 'h-9 w-24 rounded-md';
			case 'circle':
				return 'rounded-full';
			case 'rect':
			default:
				return '';
		}
	}

	function getRoundedClass(r: typeof rounded): string {
		if (variant === 'avatar' || variant === 'circle') return 'rounded-full';
		switch (r) {
			case 'none':
				return 'rounded-none';
			case 'sm':
				return 'rounded-sm';
			case 'md':
				return 'rounded';
			case 'lg':
				return 'rounded-lg';
			case 'full':
				return 'rounded-full';
			default:
				return 'rounded';
		}
	}

	$: style = [width ? `width: ${width}` : '', height ? `height: ${height}` : '']
		.filter(Boolean)
		.join('; ');
</script>

{#if variant === 'text' && lines > 1}
	<div class="flex flex-col gap-2">
		{#each Array(lines) as _, i (i)}
			<div
				class="skeleton bg-bg-tertiary {animate
					? 'animate-shimmer'
					: ''} {variantClasses} {roundedClass} {i === lines - 1 ? 'w-3/4' : 'w-full'}"
				{style}
				aria-hidden="true"
			/>
		{/each}
	</div>
{:else if variant === 'row'}
	<div class="flex items-center gap-3 p-3">
		<div
			class="skeleton bg-bg-tertiary h-10 w-10 rounded-full {animate ? 'animate-shimmer' : ''}"
			aria-hidden="true"
		/>
		<div class="flex-1 space-y-2">
			<div
				class="skeleton bg-bg-tertiary h-4 rounded w-1/3 {animate ? 'animate-shimmer' : ''}"
				aria-hidden="true"
			/>
			<div
				class="skeleton bg-bg-tertiary h-3 rounded w-2/3 {animate ? 'animate-shimmer' : ''}"
				aria-hidden="true"
			/>
		</div>
		<div
			class="skeleton bg-bg-tertiary h-3 rounded w-12 {animate ? 'animate-shimmer' : ''}"
			aria-hidden="true"
		/>
	</div>
{:else if variant === 'card'}
	<div
		class="skeleton-card bg-bg-tertiary rounded-lg p-4 {animate ? 'animate-shimmer' : ''}"
		{style}
	>
		<div class="flex items-center gap-3 mb-4">
			<div class="h-10 w-10 rounded-full bg-bg-secondary" />
			<div class="flex-1">
				<div class="h-4 rounded w-1/2 bg-bg-secondary mb-2" />
				<div class="h-3 rounded w-1/3 bg-bg-secondary" />
			</div>
		</div>
		<div class="space-y-2">
			<div class="h-4 rounded bg-bg-secondary" />
			<div class="h-4 rounded bg-bg-secondary w-5/6" />
			<div class="h-4 rounded bg-bg-secondary w-4/6" />
		</div>
	</div>
{:else}
	<div
		class="skeleton bg-bg-tertiary {animate
			? 'animate-shimmer'
			: ''} {variantClasses} {roundedClass}"
		{style}
		aria-hidden="true"
	/>
{/if}

<style>
	@keyframes shimmer {
		0% {
			background-position: -200% 0;
		}
		100% {
			background-position: 200% 0;
		}
	}

	.animate-shimmer {
		background: linear-gradient(
			90deg,
			var(--bg-tertiary) 25%,
			var(--bg-secondary) 50%,
			var(--bg-tertiary) 75%
		);
		background-size: 200% 100%;
		animation: shimmer 1.5s ease-in-out infinite;
	}

	.skeleton {
		position: relative;
		overflow: hidden;
	}

	.skeleton-card {
		position: relative;
		overflow: hidden;
	}
</style>
