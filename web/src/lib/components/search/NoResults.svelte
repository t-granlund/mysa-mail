<script lang="ts">
	import { Icon } from '$lib/components/ui';

	export let query = '';
	export let hasFilters = false;

	const suggestions = [
		'Try different keywords or check spelling',
		'Use broader terms to cast a wider net',
		'Search for sender names or email addresses',
		'Relax some filters to see more results'
	];

	const exampleSearches = [
		{ query: 'from:john', description: 'Find emails from John' },
		{ query: 'has:attachment', description: 'Find emails with attachments' },
		{ query: 'is:unread', description: 'Find unread emails' },
		{ query: 'invoice OR receipt', description: 'Find invoices or receipts' }
	];
</script>

<div class="flex flex-col items-center justify-center py-16 px-6 text-center">
	<!-- Icon -->
	<div
		class="w-14 h-14 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center mb-4"
	>
		<Icon name="Search" size={28} strokeWidth={1.5} class="text-sage-500" />
	</div>

	<!-- Title -->
	<h3 class="text-headline text-text-primary mb-2">Let's widen our search</h3>

	<!-- Description -->
	<p class="text-body text-sage-600 dark:text-sage-400 max-w-sm mb-4">
		{#if query}
			We couldn't find emails matching
			<span class="font-medium text-sage-700 dark:text-sage-300">"{query}"</span>
			{#if hasFilters}
				with those filters.
			{/if}
		{:else if hasFilters}
			No emails match these filters — try relaxing them.
		{:else}
			Enter a search term above to find what you're looking for.
		{/if}
	</p>

	<!-- Suggestions -->
	<div
		class="bg-cream-100 dark:bg-sage-900/30 rounded-lg p-4 max-w-md w-full mb-6 border border-cream-200 dark:border-sage-700"
	>
		<h4 class="text-sm font-medium text-sage-700 dark:text-sage-300 mb-3 text-left">
			Gentle suggestions:
		</h4>
		<ul class="space-y-2 text-left">
			{#each suggestions as suggestion}
				<li class="flex items-start gap-2 text-sm text-sage-600 dark:text-sage-400">
					<Icon
						name="ArrowRight"
						size={16}
						strokeWidth={2}
						class="mt-0.5 text-sage-500 flex-shrink-0"
					/>
					{suggestion}
				</li>
			{/each}
		</ul>
	</div>

	<!-- Example searches -->
	{#if query || hasFilters}
		<div class="text-sm text-sage-500">
			<span class="font-medium">Try these searches:</span>
			<div class="flex flex-wrap gap-2 mt-2 justify-center">
				{#each exampleSearches as example}
					<button
						class="px-3 py-1.5 bg-white dark:bg-sage-900/30 border border-cream-300 dark:border-sage-700 rounded-full text-sm
							   hover:bg-cream-100 dark:hover:bg-sage-800 hover:border-sage-400/50 transition-colors"
						title={example.description}
						on:click
					>
						{example.query}
					</button>
				{/each}
			</div>
		</div>
	{/if}
</div>
