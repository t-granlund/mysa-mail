<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, slide } from 'svelte/transition';
	import { Button } from '$lib/components/ui';

	export let selectedCount: number = 0;
	export let loading = false;

	const dispatch = createEventDispatcher<{
		unsubscribe: void;
		keep: void;
		clear: void;
	}>();

	$: visible = selectedCount > 0;
</script>

{#if visible}
	<div
		class="sticky bottom-4 mx-auto w-fit"
		in:slide={{ duration: 200 }}
		out:fade={{ duration: 150 }}
	>
		<div
			class="flex items-center gap-3 px-4 py-3 bg-white rounded-xl border border-bg-tertiary shadow-strong"
		>
			<!-- Selection info -->
			<span class="text-sm text-text-secondary">
				<span class="font-semibold text-text-primary">{selectedCount}</span>
				{selectedCount === 1 ? 'subscription' : 'subscriptions'} selected
			</span>

			<div class="w-px h-6 bg-bg-tertiary"></div>

			<!-- Actions -->
			<Button
				variant="danger"
				size="sm"
				{loading}
				on:click={() => dispatch('unsubscribe')}
			>
				Unsubscribe from {selectedCount}
			</Button>

			<Button
				variant="secondary"
				size="sm"
				disabled={loading}
				on:click={() => dispatch('keep')}
			>
				Keep {selectedCount}
			</Button>

			<button
				on:click={() => dispatch('clear')}
				class="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-secondary transition-colors"
				title="Clear selection"
				disabled={loading}
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
				</svg>
			</button>
		</div>
	</div>
{/if}
