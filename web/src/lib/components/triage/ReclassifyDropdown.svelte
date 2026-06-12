<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { slide } from 'svelte/transition';
	import { Icon } from '$lib/components/ui';
	import type { StorageBucket } from '$lib/types/api';

	export let open = false;
	export let currentBucket: StorageBucket | undefined = undefined;

	const dispatch = createEventDispatcher<{
		select: StorageBucket;
		close: void;
	}>();

	let searchQuery = '';
	let focusedIndex = 0;

	// Bucket groups
	const bucketGroups = [
		{
			label: 'Business',
			buckets: [
				{ id: 'work_primary' as StorageBucket, label: 'Work Primary', icon: 'Building2' },
				{ id: 'work_brand_a' as StorageBucket, label: 'Work Brand A', icon: 'Store' },
				{ id: 'work_brand_b' as StorageBucket, label: 'Lash Lounge', icon: 'Eye' },
				{ id: 'work_brand_c' as StorageBucket, label: 'Work Brand C', icon: 'Scissors' }
			]
		},
		{
			label: 'Categories',
			buckets: [
				{ id: 'subscriptions_review' as StorageBucket, label: 'Subscriptions', icon: 'Newspaper' },
				{ id: 'automations_needs_review' as StorageBucket, label: 'Automations', icon: 'Bot' },
				{ id: 'receipts_invoices' as StorageBucket, label: 'Receipts', icon: 'Receipt' }
			]
		},
		{
			label: 'Other',
			buckets: [
				{ id: 'reference' as StorageBucket, label: 'Reference', icon: 'BookOpen' },
				{ id: 'archive' as StorageBucket, label: 'Archive', icon: 'Package' }
			]
		}
	];

	// Flatten for keyboard navigation
	$: allBuckets = bucketGroups.flatMap((g) => g.buckets);
	$: filteredBuckets = searchQuery
		? allBuckets.filter((b) => b.label.toLowerCase().includes(searchQuery.toLowerCase()))
		: allBuckets;

	function handleSelect(bucketId: StorageBucket) {
		dispatch('select', bucketId);
		close();
	}

	function close() {
		open = false;
		searchQuery = '';
		focusedIndex = 0;
		dispatch('close');
	}

	function handleKeydown(event: KeyboardEvent) {
		switch (event.key) {
			case 'ArrowDown':
				event.preventDefault();
				focusedIndex = Math.min(focusedIndex + 1, filteredBuckets.length - 1);
				break;
			case 'ArrowUp':
				event.preventDefault();
				focusedIndex = Math.max(focusedIndex - 1, 0);
				break;
			case 'Enter':
				event.preventDefault();
				if (filteredBuckets[focusedIndex]) {
					handleSelect(filteredBuckets[focusedIndex].id);
				}
				break;
			case 'Escape':
				event.preventDefault();
				close();
				break;
		}
	}
</script>

{#if open}
	<div
		class="absolute top-full left-0 right-0 mt-1 bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border shadow-medium dark:shadow-dark-strong z-50"
		transition:slide={{ duration: 150 }}
		on:keydown={handleKeydown}
		role="listbox"
		tabindex="-1"
	>
		<!-- Search -->
		<div class="p-2 border-b border-bg-tertiary">
			<input
				type="text"
				bind:value={searchQuery}
				placeholder="Search buckets..."
				class="w-full px-3 py-1.5 text-sm bg-bg-secondary rounded-lg
					   focus:outline-none focus:ring-2 focus:ring-accent-blue"
			/>
		</div>

		<!-- Bucket List -->
		<div class="max-h-64 overflow-y-auto py-1">
			{#if searchQuery}
				<!-- Flat filtered list -->
				{#each filteredBuckets as bucket, i}
					<button
						class="w-full flex items-center gap-2 px-3 py-2 text-left text-sm transition-colors
							   {focusedIndex === i ? 'bg-accent-blue/10 text-accent-blue' : 'hover:bg-bg-secondary'}
							   {bucket.id === currentBucket ? 'font-medium' : ''}"
						on:click={() => handleSelect(bucket.id)}
						on:mouseenter={() => (focusedIndex = i)}
					>
						<span class="text-ink-secondary"
							><Icon name={bucket.icon} size={16} strokeWidth={1.5} /></span
						>
						<span>{bucket.label}</span>
						{#if bucket.id === currentBucket}
							<span class="ml-auto text-xs text-text-muted">current</span>
						{/if}
					</button>
				{/each}
			{:else}
				<!-- Grouped list -->
				{#each bucketGroups as group}
					<div class="py-1">
						<div class="px-3 py-1 text-xs font-medium text-text-muted uppercase">
							{group.label}
						</div>
						{#each group.buckets as bucket}
							<button
								class="w-full flex items-center gap-2 px-3 py-2 text-left text-sm transition-colors
									   hover:bg-bg-secondary
									   {bucket.id === currentBucket ? 'font-medium text-accent-blue' : ''}"
								on:click={() => handleSelect(bucket.id)}
							>
								<span class="text-ink-secondary"
									><Icon name={bucket.icon} size={16} strokeWidth={1.5} /></span
								>
								<span>{bucket.label}</span>
								{#if bucket.id === currentBucket}
									<span class="ml-auto text-xs text-text-muted">current</span>
								{/if}
							</button>
						{/each}
					</div>
				{/each}
			{/if}
		</div>
	</div>
{/if}
