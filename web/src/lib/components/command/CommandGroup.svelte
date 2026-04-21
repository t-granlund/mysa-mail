<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fly } from 'svelte/transition';
	import type { Command } from '$lib/stores/commands';
	import CommandItem from './CommandItem.svelte';

	export let title: string;
	export let commands: Array<Command & { matchScore: number; matchedIndices: number[] }>;
	export let selectedIndex: number | null = null;
	export let startIndex = 0; // Global index offset for this group
	export let staggerDelay = 0; // Delay for stagger animation

	const dispatch = createEventDispatcher<{
		execute: Command;
		select: number; // Global index
	}>();

	function handleExecute(event: CustomEvent<Command>) {
		dispatch('execute', event.detail);
	}

	function handleHover(localIndex: number) {
		dispatch('select', startIndex + localIndex);
	}
</script>

{#if commands.length > 0}
	<div 
		class="command-group"
		in:fly={{ y: 8, duration: 150, delay: staggerDelay }}
	>
		<div class="group-header">
			<span class="group-title">{title}</span>
			<span class="group-count">{commands.length}</span>
		</div>
		
		<div class="group-items">
			{#each commands as command, localIndex (command.id)}
				{@const globalIndex = startIndex + localIndex}
				<div 
					class="item-wrapper"
					in:fly={{ y: 4, duration: 100, delay: staggerDelay + (localIndex * 20) }}
				>
					<CommandItem
						{command}
						isSelected={selectedIndex === globalIndex}
						matchedIndices={command.matchedIndices}
						on:execute={handleExecute}
						on:hover={() => handleHover(localIndex)}
					/>
				</div>
			{/each}
		</div>
	</div>
{/if}

<style>
	.command-group {
		padding: 0.5rem 0;
	}

	.command-group:not(:first-child) {
		border-top: 1px solid var(--color-border, #e5e7eb);
	}

	.group-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.375rem 1rem 0.5rem;
	}

	.group-title {
		font-size: 0.6875rem;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: var(--color-text-muted, #6b7280);
	}

	.group-count {
		font-size: 0.625rem;
		font-weight: 500;
		color: var(--color-text-muted, #9ca3af);
		background: var(--color-bg-secondary, #f3f4f6);
		padding: 0.125rem 0.375rem;
		border-radius: 9999px;
	}

	.group-items {
		display: flex;
		flex-direction: column;
	}

	.item-wrapper {
		/* Animation container */
		display: contents;
	}

	/* Dark mode */
	:global(.dark) .command-group:not(:first-child) {
		border-color: #374151;
	}

	:global(.dark) .group-title {
		color: #9ca3af;
	}

	:global(.dark) .group-count {
		background: #374151;
		color: #9ca3af;
	}
</style>
