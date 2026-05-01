<script lang="ts">
	/**
	 * Lazy-loading image component with placeholder and error handling.
	 */

	import { lazyImage } from '$lib/utils/lazyLoad';

	export let src: string;
	/** Alt text for the image. Use empty string for decorative images. */
	export let alt: string;
	export let srcset: string = '';
	export let sizes: string = '';
	export let placeholder: string = '';
	export let aspectRatio: string = '';
	export let rounded: 'none' | 'sm' | 'md' | 'lg' | 'full' = 'md';
	export let objectFit: 'cover' | 'contain' | 'fill' | 'none' = 'cover';
	/** Whether this is a decorative image (will be hidden from screen readers) */
	export let decorative = false;

	let loaded = false;
	let error = false;

	const roundedClass = {
		none: '',
		sm: 'rounded-sm',
		md: 'rounded',
		lg: 'rounded-lg',
		full: 'rounded-full'
	};

	const fitClass = {
		cover: 'object-cover',
		contain: 'object-contain',
		fill: 'object-fill',
		none: 'object-none'
	};

	function handleLoad() {
		loaded = true;
	}

	function handleError() {
		error = true;
	}
</script>

<div
	class="lazy-image-container relative overflow-hidden bg-bg-tertiary {roundedClass[rounded]}"
	style={aspectRatio ? `aspect-ratio: ${aspectRatio}` : ''}
>
	{#if !loaded && !error}
		<!-- Placeholder/loading state -->
		<div
			class="absolute inset-0 flex items-center justify-center animate-pulse"
			role="status"
			aria-label="Loading image"
		>
			{#if placeholder}
				<img
					src={placeholder}
					alt=""
					aria-hidden="true"
					class="w-full h-full {fitClass[objectFit]} blur-sm"
				/>
			{:else}
				<svg
					class="w-8 h-8 text-text-muted dark:text-dark-text-muted"
					fill="none"
					viewBox="0 0 24 24"
					stroke="currentColor"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="1.5"
						d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"
					/>
				</svg>
			{/if}
			<span class="sr-only">Loading...</span>
		</div>
	{/if}

	{#if error}
		<!-- Error state -->
		<div
			class="absolute inset-0 flex flex-col items-center justify-center text-text-muted dark:text-dark-text-muted"
			role="img"
			aria-label={alt ? `Failed to load: ${alt}` : 'Failed to load image'}
		>
			<svg
				class="w-8 h-8 mb-2"
				fill="none"
				viewBox="0 0 24 24"
				stroke="currentColor"
				aria-hidden="true"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="1.5"
					d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
				/>
			</svg>
			<span class="text-xs">Failed to load</span>
		</div>
	{:else}
		<!-- Actual image with lazy loading -->
		<img
			use:lazyImage
			data-src={src}
			data-srcset={srcset || undefined}
			src={placeholder || ''}
			alt={decorative ? '' : alt}
			aria-hidden={decorative ? 'true' : undefined}
			{sizes}
			class="w-full h-full {fitClass[objectFit]} {roundedClass[
				rounded
			]} transition-opacity duration-300
				   {loaded ? 'opacity-100' : 'opacity-0'}"
			loading="lazy"
			on:load={handleLoad}
			on:error={handleError}
		/>
	{/if}
</div>

<style>
	.lazy-image-container {
		contain: layout;
	}
</style>
