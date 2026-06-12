<script lang="ts">
	import { createEventDispatcher, tick } from 'svelte';
	import { Modal, Icon } from '$lib/components/ui';
	import type { StorageBucket } from '$lib/types/api';

	export let open = false;
	export let itemCount = 0;
	export let currentBucket: StorageBucket | undefined = undefined;

	const dispatch = createEventDispatcher<{
		select: StorageBucket;
		close: void;
	}>();

	let searchQuery = '';
	let focusedIndex = 0;
	let searchInput: HTMLInputElement;

	// Bucket groups - same as ReclassifyDropdown for consistency
	const bucketGroups = [
		{
			label: 'Business',
			buckets: [
				{
					id: 'work_primary' as StorageBucket,
					label: 'Work Primary',
					icon: 'Building2',
					color: 'text-bucket-workPrimary'
				},
				{
					id: 'work_brand_a' as StorageBucket,
					label: 'Work Brand A',
					icon: 'Store',
					color: 'text-bucket-work_brand_a'
				},
				{
					id: 'work_brand_b' as StorageBucket,
					label: 'Lash Lounge',
					icon: 'Eye',
					color: 'text-bucket-workBrandB'
				},
				{
					id: 'work_brand_c' as StorageBucket,
					label: 'Work Brand C',
					icon: 'Scissors',
					color: 'text-bucket-work_brand_c'
				}
			]
		},
		{
			label: 'Categories',
			buckets: [
				{
					id: 'subscriptions_review' as StorageBucket,
					label: 'Subscriptions',
					icon: 'Newspaper',
					color: 'text-accent-amber'
				},
				{
					id: 'subscriptions_kept' as StorageBucket,
					label: 'Kept Subscriptions',
					icon: 'BookmarkCheck',
					color: 'text-accent-green'
				},
				{
					id: 'automations_low_priority' as StorageBucket,
					label: 'Low Priority Automations',
					icon: 'BotOff',
					color: 'text-text-muted'
				},
				{
					id: 'automations_needs_review' as StorageBucket,
					label: 'Automations (Review)',
					icon: 'Bot',
					color: 'text-accent-blue'
				},
				{
					id: 'receipts_invoices' as StorageBucket,
					label: 'Receipts & Invoices',
					icon: 'Receipt',
					color: 'text-accent-green'
				}
			]
		},
		{
			label: 'Other',
			buckets: [
				{
					id: 'reference' as StorageBucket,
					label: 'Reference',
					icon: 'BookOpen',
					color: 'text-text-secondary'
				},
				{
					id: 'archive' as StorageBucket,
					label: 'Archive',
					icon: 'Archive',
					color: 'text-text-muted'
				}
			]
		}
	];

	// Flatten for keyboard navigation and filtering
	$: allBuckets = bucketGroups.flatMap((g) => g.buckets);
	$: filteredBuckets = searchQuery.trim()
		? allBuckets.filter((b) => b.label.toLowerCase().includes(searchQuery.toLowerCase().trim()))
		: allBuckets;

	// Reset focusedIndex when search query changes
	$: if (searchQuery !== undefined) {
		focusedIndex = 0;
	}

	// Reset state when modal opens
	$: if (open) {
		searchQuery = '';
		focusedIndex = 0;
		tick().then(() => searchInput?.focus());
	}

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
				scrollToFocused();
				break;
			case 'ArrowUp':
				event.preventDefault();
				focusedIndex = Math.max(focusedIndex - 1, 0);
				scrollToFocused();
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

	function scrollToFocused() {
		tick().then(() => {
			const focused = document.querySelector('[data-focused="true"]');
			focused?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
		});
	}
</script>

<Modal {open} title="Move {itemCount} item{itemCount === 1 ? '' : 's'} to..." on:close={close}>
	<div class="-mx-6 -mt-4">
		<!-- Search -->
		<div class="px-4 py-3 border-b border-bg-tertiary dark:border-dark-border">
			<div class="relative">
				<div class="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted">
					<Icon name="Search" size={16} strokeWidth={1.5} />
				</div>
				<input
					bind:this={searchInput}
					bind:value={searchQuery}
					on:keydown={handleKeydown}
					type="text"
					placeholder="Search buckets..."
					class="w-full pl-9 pr-4 py-2 text-sm bg-bg-secondary dark:bg-dark-surface-tertiary
					       rounded-lg border border-transparent
					       focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent
					       text-text-primary dark:text-dark-text-primary
					       placeholder:text-text-muted dark:placeholder:text-dark-text-muted"
				/>
			</div>
		</div>

		<!-- Bucket List -->
		<div class="max-h-80 overflow-y-auto">
			{#if filteredBuckets.length === 0}
				<div class="px-4 py-8 text-center text-text-muted">
					<Icon name="SearchX" size={32} strokeWidth={1.5} class="mx-auto mb-2 opacity-50" />
					<p class="text-sm">No buckets match "{searchQuery}"</p>
				</div>
			{:else if searchQuery}
				<!-- Flat filtered list -->
				<div class="py-2">
					{#each filteredBuckets as bucket, i (bucket.id)}
						<button
							class="w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm transition-all
							       {focusedIndex === i
								? 'bg-accent-blue/10 text-accent-blue ring-2 ring-accent-blue ring-inset'
								: 'hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary'}
							       {bucket.id === currentBucket
								? 'font-medium'
								: 'text-text-primary dark:text-dark-text-primary'}"
							data-focused={focusedIndex === i}
							on:click={() => handleSelect(bucket.id)}
							on:mouseenter={() => (focusedIndex = i)}
						>
							<span class={bucket.color}>
								<Icon name={bucket.icon} size={18} strokeWidth={1.5} />
							</span>
							<span class="flex-1">{bucket.label}</span>
							{#if bucket.id === currentBucket}
								<span class="text-xs text-text-muted px-2 py-0.5 bg-bg-tertiary rounded-full"
									>current</span
								>
							{/if}
						</button>
					{/each}
				</div>
			{:else}
				<!-- Grouped list -->
				{#each bucketGroups as group, groupIdx}
					<div
						class="py-2 {groupIdx > 0 ? 'border-t border-bg-tertiary dark:border-dark-border' : ''}"
					>
						<div class="px-4 py-1.5 text-xs font-semibold text-text-muted uppercase tracking-wider">
							{group.label}
						</div>
						{#each group.buckets as bucket}
							{@const globalIndex = allBuckets.findIndex((b) => b.id === bucket.id)}
							<button
								class="w-full flex items-center gap-3 px-4 py-2.5 text-left text-sm transition-all
								       {focusedIndex === globalIndex
									? 'bg-accent-blue/10 text-accent-blue ring-2 ring-accent-blue ring-inset'
									: 'hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary'}
								       {bucket.id === currentBucket
									? 'font-medium'
									: 'text-text-primary dark:text-dark-text-primary'}"
								data-focused={focusedIndex === globalIndex}
								on:click={() => handleSelect(bucket.id)}
								on:mouseenter={() => (focusedIndex = globalIndex)}
							>
								<span class={bucket.color}>
									<Icon name={bucket.icon} size={18} strokeWidth={1.5} />
								</span>
								<span class="flex-1">{bucket.label}</span>
								{#if bucket.id === currentBucket}
									<span
										class="text-xs text-text-muted px-2 py-0.5 bg-bg-tertiary dark:bg-dark-surface-tertiary rounded-full"
										>current</span
									>
								{/if}
							</button>
						{/each}
					</div>
				{/each}
			{/if}
		</div>

		<!-- Footer hint -->
		<div
			class="px-4 py-3 border-t border-bg-tertiary dark:border-dark-border bg-bg-secondary dark:bg-dark-surface-tertiary"
		>
			<div class="flex items-center justify-between text-xs text-text-muted">
				<span>
					<kbd class="px-1.5 py-0.5 bg-bg-tertiary dark:bg-dark-surface rounded font-mono">↑↓</kbd>
					<span class="ml-1">navigate</span>
					<span class="mx-2">•</span>
					<kbd class="px-1.5 py-0.5 bg-bg-tertiary dark:bg-dark-surface rounded font-mono">↵</kbd>
					<span class="ml-1">select</span>
				</span>
				<span class="text-accent-blue">{filteredBuckets.length} buckets</span>
			</div>
		</div>
	</div>
</Modal>
