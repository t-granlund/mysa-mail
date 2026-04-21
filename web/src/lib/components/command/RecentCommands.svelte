<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fly } from 'svelte/transition';
	import { recentCommands, type Command } from '$lib/stores/commands';
	import CommandItem from './CommandItem.svelte';

	export let selectedIndex: number | null = null;
	export let startIndex = 0;

	const dispatch = createEventDispatcher<{
		execute: Command;
		select: number;
	}>();

	function handleExecute(event: CustomEvent<Command>) {
		dispatch('execute', event.detail);
	}

	function handleHover(localIndex: number) {
		dispatch('select', startIndex + localIndex);
	}
</script>

{#if $recentCommands.length > 0}
	<div class="recent-commands" in:fly={{ y: 8, duration: 150 }}>
		<div class="header">
			<span class="header-icon">⏱️</span>
			<span class="header-title">Recent</span>
		</div>
		
		<div class="items">
			{#each $recentCommands as command, localIndex (command.id)}
				{@const globalIndex = startIndex + localIndex}
				<div 
					class="item-wrapper"
					in:fly={{ y: 4, duration: 100, delay: localIndex * 25 }}
				>
					<CommandItem
						{command}
						isSelected={selectedIndex === globalIndex}
						matchedIndices={[]}
						on:execute={handleExecute}
						on:hover={() => handleHover(localIndex)}
					/>
				</div>
			{/each}
		</div>
	</div>
{/if}

<style>
	.recent-commands {
		padding: 0.5rem 0;
		border-bottom: 1px solid var(--color-border, #e5e7eb);
	}

	.header {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.375rem 1rem 0.5rem;
	}

	.header-icon {
		font-size: 0.75rem;
	}

	.header-title {
		font-size: 0.6875rem;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: var(--color-text-muted, #6b7280);
	}

	.items {
		display: flex;
		flex-direction: column;
	}

	.item-wrapper {
		/* Animation container */
		display: contents;
	}

	/* Dark mode */
	:global(.dark) .recent-commands {
		border-color: #374151;
	}

	:global(.dark) .header-title {
		color: #9ca3af;
	}
</style>
