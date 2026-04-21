<!--
	ScreenReaderOnly.svelte
	Visually hidden content that remains accessible to screen readers.
	Perfect for icon-only buttons, skip links, and supplementary information.
	
	Usage:
	<button>
		<IconTrash />
		<ScreenReaderOnly>Delete item</ScreenReaderOnly>
	</button>
-->
<script lang="ts">
	/**
	 * If true, the content becomes visible when focused.
	 * Useful for skip links and similar patterns.
	 */
	export let focusable = false;
	
	/**
	 * HTML tag to render. Defaults to span for inline usage.
	 */
	export let as: 'span' | 'div' | 'p' = 'span';
</script>

{#if as === 'span'}
	<span
		class="sr-only"
		class:sr-only-focusable={focusable}
	>
		<slot />
	</span>
{:else if as === 'div'}
	<div
		class="sr-only"
		class:sr-only-focusable={focusable}
	>
		<slot />
	</div>
{:else if as === 'p'}
	<p
		class="sr-only"
		class:sr-only-focusable={focusable}
	>
		<slot />
	</p>
{/if}

<style>
	/* Base styles: visually hidden but accessible */
	.sr-only {
		position: absolute;
		width: 1px;
		height: 1px;
		padding: 0;
		margin: -1px;
		overflow: hidden;
		clip: rect(0, 0, 0, 0);
		white-space: nowrap;
		border: 0;
	}
	
	/* Focusable variant: becomes visible on focus */
	.sr-only-focusable:focus,
	.sr-only-focusable:focus-within {
		position: static;
		width: auto;
		height: auto;
		padding: inherit;
		margin: inherit;
		overflow: visible;
		clip: auto;
		white-space: normal;
	}
</style>
