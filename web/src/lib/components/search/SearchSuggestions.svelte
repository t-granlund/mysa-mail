<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { RecentSearch } from '$lib/stores/search';

	export let recentSearches: RecentSearch[] = [];
	export let show = true;

	const dispatch = createEventDispatcher<{
		select: { query: string };
		remove: { query: string };
		clearAll: void;
	}>();

	const suggestedSearches = [
		{ query: 'from:', description: 'Search by sender', example: 'from:john@example.com' },
		{ query: 'to:', description: 'Search by recipient', example: 'to:me@company.com' },
		{ query: 'has:attachment', description: 'Emails with attachments', example: 'has:attachment' },
		{ query: 'is:unread', description: 'Unread emails only', example: 'is:unread' },
		{ query: 'in:', description: 'Search in bucket', example: 'in:receipts_invoices' },
		{ query: 'after:', description: 'Emails after date', example: 'after:2024-01-01' },
		{ query: 'before:', description: 'Emails before date', example: 'before:2024-12-31' }
	];

	function formatTimestamp(timestamp: number | string = Date.now()): string {
		const date = new Date(timestamp);
		const now = new Date();
		const diffDays = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60 * 24));

		if (diffDays === 0) return 'Today';
		if (diffDays === 1) return 'Yesterday';
		if (diffDays < 7) return `${diffDays} days ago`;
		return date.toLocaleDateString();
	}
</script>

{#if show}
	<div
		class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border shadow-lg overflow-hidden"
	>
		<!-- Recent Searches -->
		{#if recentSearches.length > 0}
			<div class="border-b border-bg-tertiary">
				<div class="flex items-center justify-between px-4 py-2 bg-bg-secondary">
					<span class="text-xs font-medium text-text-muted uppercase tracking-wide"
						>Recent Searches</span
					>
					<button
						class="text-xs text-accent-blue hover:text-accent-blue/80 transition-colors"
						on:click={() => dispatch('clearAll')}
					>
						Clear all
					</button>
				</div>
				<ul class="divide-y divide-bg-tertiary">
					{#each recentSearches as search}
						<li class="group flex items-center">
							<button
								class="flex-1 flex items-center gap-3 px-4 py-2.5 text-left hover:bg-bg-secondary transition-colors"
								on:click={() => dispatch('select', { query: search.query })}
							>
								<svg
									class="w-4 h-4 text-text-muted"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
									/>
								</svg>
								<span class="flex-1 text-sm text-text-primary truncate">{search.query}</span>
								{#if search.resultCount !== undefined}
									<span class="text-xs text-text-muted">{search.resultCount} results</span>
								{/if}
								<span class="text-xs text-text-muted">{formatTimestamp(search.timestamp)}</span>
							</button>
							<button
								class="p-2 opacity-0 group-hover:opacity-100 text-text-muted hover:text-accent-red transition-all"
								on:click|stopPropagation={() => dispatch('remove', { query: search.query })}
								title="Remove from history"
							>
								<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M6 18L18 6M6 6l12 12"
									/>
								</svg>
							</button>
						</li>
					{/each}
				</ul>
			</div>
		{/if}

		<!-- Suggested Searches -->
		<div>
			<div class="px-4 py-2 bg-bg-secondary">
				<span class="text-xs font-medium text-text-muted uppercase tracking-wide"
					>Search Operators</span
				>
			</div>
			<div class="p-3 grid grid-cols-2 gap-2">
				{#each suggestedSearches as suggestion}
					<button
						class="flex items-center gap-2 p-2 rounded-lg text-left hover:bg-bg-secondary transition-colors group"
						on:click={() => dispatch('select', { query: suggestion.query })}
						title={suggestion.example}
					>
						<code class="px-1.5 py-0.5 bg-bg-tertiary rounded text-xs font-mono text-accent-blue">
							{suggestion.query}
						</code>
						<span class="text-xs text-text-muted truncate group-hover:text-text-secondary">
							{suggestion.description}
						</span>
					</button>
				{/each}
			</div>
		</div>

		<!-- Keyboard hints -->
		<div class="px-4 py-2 bg-bg-secondary border-t border-bg-tertiary">
			<div class="flex items-center gap-4 text-xs text-text-muted">
				<span class="flex items-center gap-1">
					<kbd
						class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono"
						>Enter</kbd
					>
					to search
				</span>
				<span class="flex items-center gap-1">
					<kbd
						class="px-1.5 py-0.5 bg-white dark:bg-dark-surface-tertiary rounded border border-bg-tertiary dark:border-dark-border font-mono"
						>Esc</kbd
					>
					to close
				</span>
			</div>
		</div>
	</div>
{/if}
