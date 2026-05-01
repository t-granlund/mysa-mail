<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { Command } from '$lib/stores/commands';
	import { Icon } from '$lib/components/ui';

	export let command: Command;
	export let isSelected = false;
	export let matchedIndices: number[] = [];

	const dispatch = createEventDispatcher<{
		execute: Command;
		hover: Command;
	}>();

	/**
	 * Render label with highlighted matched characters
	 */
	function getHighlightedLabel(
		label: string,
		indices: number[]
	): Array<{ char: string; highlighted: boolean }> {
		if (!indices.length) {
			return label.split('').map((char) => ({ char, highlighted: false }));
		}

		const indexSet = new Set(indices);
		return label.split('').map((char, i) => ({
			char,
			highlighted: indexSet.has(i)
		}));
	}

	$: highlightedChars = getHighlightedLabel(command.label, matchedIndices);

	function handleClick() {
		dispatch('execute', command);
	}

	function handleMouseEnter() {
		dispatch('hover', command);
	}
</script>

<button
	class="command-item"
	class:selected={isSelected}
	on:click={handleClick}
	on:mouseenter={handleMouseEnter}
	type="button"
>
	<span class="command-icon">
		<Icon name={command.icon} size={20} strokeWidth={1.5} />
	</span>

	<div class="command-content">
		<span class="command-label">
			{#each highlightedChars as { char, highlighted }}
				{#if highlighted}
					<mark class="highlight">{char}</mark>
				{:else}
					{char}
				{/if}
			{/each}
		</span>
		{#if command.description}
			<span class="command-description">{command.description}</span>
		{/if}
	</div>

	{#if command.shortcut}
		<kbd class="command-shortcut">{command.shortcut}</kbd>
	{/if}
</button>

<style>
	.command-item {
		width: 100%;
		display: flex;
		align-items: center;
		gap: 0.75rem;
		padding: 0.625rem 1rem;
		text-align: left;
		border: none;
		background: transparent;
		cursor: pointer;
		transition: all 0.15s ease;
		border-radius: 0.375rem;
		margin: 0 0.5rem;
		width: calc(100% - 1rem);
	}

	.command-item:hover,
	.command-item.selected {
		background: var(--color-accent-blue-10, rgba(59, 130, 246, 0.1));
	}

	.command-item.selected {
		background: var(--color-accent-blue-15, rgba(59, 130, 246, 0.15));
	}

	.command-icon {
		font-size: 1.25rem;
		line-height: 1;
		flex-shrink: 0;
		width: 1.5rem;
		text-align: center;
	}

	.command-content {
		flex: 1;
		min-width: 0;
		display: flex;
		flex-direction: column;
		gap: 0.125rem;
	}

	.command-label {
		font-size: 0.875rem;
		font-weight: 500;
		color: var(--color-text-primary, #1f2937);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.command-item.selected .command-label {
		color: var(--color-accent-blue, #3b82f6);
	}

	.command-description {
		font-size: 0.75rem;
		color: var(--color-text-muted, #6b7280);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.command-shortcut {
		flex-shrink: 0;
		padding: 0.25rem 0.5rem;
		font-size: 0.6875rem;
		font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace;
		font-weight: 500;
		color: var(--color-text-muted, #6b7280);
		background: var(--color-bg-secondary, #f3f4f6);
		border: 1px solid var(--color-border, #e5e7eb);
		border-radius: 0.25rem;
	}

	.command-item.selected .command-shortcut {
		background: var(--color-accent-blue-10, rgba(59, 130, 246, 0.1));
		border-color: var(--color-accent-blue-30, rgba(59, 130, 246, 0.3));
		color: var(--color-accent-blue, #3b82f6);
	}

	/* Fuzzy match highlighting */
	.highlight {
		background: var(--color-accent-yellow-30, rgba(251, 191, 36, 0.3));
		color: inherit;
		border-radius: 0.125rem;
		padding: 0 0.0625rem;
	}

	.command-item.selected .highlight {
		background: var(--color-accent-blue-30, rgba(59, 130, 246, 0.3));
	}

	/* Dark mode support */
	:global(.dark) .command-item:hover,
	:global(.dark) .command-item.selected {
		background: rgba(59, 130, 246, 0.2);
	}

	:global(.dark) .command-label {
		color: #f3f4f6;
	}

	:global(.dark) .command-description {
		color: #9ca3af;
	}

	:global(.dark) .command-shortcut {
		background: #374151;
		border-color: #4b5563;
		color: #9ca3af;
	}
</style>
