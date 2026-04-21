<script lang="ts">
	import { onMount } from 'svelte';
	import { themeStore, resolvedTheme } from '$lib/stores/theme';

	// Initialize theme on mount (ensures proper hydration)
	onMount(() => {
		themeStore.initialize();
	});

	// Subscribe to theme changes and apply transitions
	$: if ($resolvedTheme) {
		// Theme class is applied by the store, but we can add transition class here
		if (typeof document !== 'undefined') {
			const root = document.documentElement;
			
			// Add transition class for smooth color changes
			root.classList.add('theme-transition');
			
			// Remove transition class after animation completes
			// This prevents transitions during initial page load
			setTimeout(() => {
				root.classList.remove('theme-transition');
			}, 300);
		}
	}
</script>

<!-- ThemeProvider wraps children and handles theme state -->
<slot />

<style>
	/* These styles are applied to :global to affect the whole document */
	:global(html.theme-transition),
	:global(html.theme-transition *),
	:global(html.theme-transition *::before),
	:global(html.theme-transition *::after) {
		transition:
			background-color 200ms ease-out,
			border-color 200ms ease-out,
			color 200ms ease-out !important;
	}
</style>
