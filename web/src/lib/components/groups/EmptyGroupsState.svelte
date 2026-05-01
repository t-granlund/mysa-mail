<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Card, Icon } from '$lib/components/ui';

	export let hasFilters = false;
	export let searchTerm = '';

	const dispatch = createEventDispatcher<{ clearFilters: void }>();

	function handleClearFilters() {
		dispatch('clearFilters');
	}
</script>

<Card padding="lg">
	<div class="text-center py-16">
		{#if hasFilters || searchTerm}
			<!-- No results for filters -->
			<div
				class="w-14 h-14 mx-auto mb-4 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center"
			>
				<Icon name="Search" size={28} strokeWidth={1.5} class="text-sage-500" />
			</div>
			<h3 class="text-headline text-text-primary mb-2">Let's widen our search</h3>
			<p class="text-body text-sage-600 dark:text-sage-400 mb-4 max-w-sm mx-auto">
				{#if searchTerm}
					No groups match "{searchTerm}" — try a different term?
				{:else}
					Your filters are quite specific. Try relaxing them a bit.
				{/if}
			</p>
			<button
				on:click={handleClearFilters}
				class="px-4 py-2 text-sm font-medium rounded-lg bg-sage-500 text-white hover:bg-sage-600 transition-colors"
			>
				Clear filters
			</button>
		{:else}
			<!-- No groups at all -->
			<div
				class="w-14 h-14 mx-auto mb-4 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center"
			>
				<Icon name="Users" size={28} strokeWidth={1.5} class="text-sage-500" />
			</div>
			<h3 class="text-headline text-text-primary mb-2">Groups will form naturally ✨</h3>
			<p class="text-body text-sage-600 dark:text-sage-400 mb-4 max-w-sm mx-auto">
				Conversation groups are created automatically as emails with the same participants flow in.
				They'll appear here organically.
			</p>
			<div class="flex items-center justify-center gap-2 text-caption text-sage-500">
				<Icon name="Info" size={14} strokeWidth={1.5} />
				<span>Groups help you follow conversations peacefully</span>
			</div>
		{/if}
	</div>
</Card>
