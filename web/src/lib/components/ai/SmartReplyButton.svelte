<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import Button from '$lib/components/ui/Button.svelte';

	export let loading = false;
	export let disabled = false;
	export let size: 'sm' | 'md' | 'lg' = 'md';

	const dispatch = createEventDispatcher<{ click: void }>();
</script>

<Button
	variant="secondary"
	{size}
	{loading}
	disabled={disabled || loading}
	on:click={() => dispatch('click')}
	aria-label="Generate smart reply suggestions"
>
	<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
		<path
			stroke-linecap="round"
			stroke-linejoin="round"
			stroke-width="2"
			d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
		/>
	</svg>
	<span class="{size === 'sm' ? 'sr-only sm:not-sr-only' : ''}">
		{loading ? 'Generating...' : 'Smart Reply'}
	</span>
</Button>
