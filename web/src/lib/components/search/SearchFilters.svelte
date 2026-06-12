<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Checkbox } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import type { SearchFilters } from '$lib/stores/search';
	import type { StorageBucket, OverlayTag } from '$lib/types/api';

	export let filters: SearchFilters;
	export let collapsed = false;
	export let isMobile = false;

	const dispatch = createEventDispatcher<{
		change: { filters: SearchFilters };
		toggleBucket: { bucket: StorageBucket };
		toggleTag: { tag: OverlayTag };
		apply: void;
	}>();

	// Bucket options
	const bucketOptions: { value: StorageBucket; label: string; color: string }[] = [
		{ value: 'work_primary', label: 'Work Primary', color: 'bg-bucket-workPrimary' },
		{ value: 'work_brand_a', label: 'Work Brand A', color: 'bg-bucket-work_brand_a' },
		{ value: 'work_brand_b', label: 'Lash Lounge', color: 'bg-bucket-workBrandB' },
		{ value: 'work_brand_c', label: 'Work Brand C', color: 'bg-bucket-work_brand_c' },
		{ value: 'subscriptions_review', label: 'Subscriptions Review', color: 'bg-accent-amber' },
		{ value: 'subscriptions_kept', label: 'Subscriptions Kept', color: 'bg-accent-green' },
		{ value: 'automations_low_priority', label: 'Low Priority', color: 'bg-bucket-automations' },
		{ value: 'automations_needs_review', label: 'Needs Review', color: 'bg-bucket-automations' },
		{ value: 'receipts_invoices', label: 'Receipts & Invoices', color: 'bg-bucket-receipts' },
		{ value: 'reference', label: 'Reference', color: 'bg-text-muted' },
		{ value: 'archive', label: 'Archive', color: 'bg-text-muted' }
	];

	// Tag options
	const tagOptions: { value: OverlayTag; label: string; icon: string }[] = [
		{ value: 'urgent', label: 'Urgent', icon: 'AlertTriangle' },
		{ value: 'action_required', label: 'Action Required', icon: 'Target' },
		{ value: 'waiting_on', label: 'Waiting On', icon: 'Clock' },
		{ value: 'delegate', label: 'Delegate', icon: 'UserPlus' },
		{ value: 'read_later', label: 'Read Later', icon: 'BookOpen' },
		{ value: 'fyi', label: 'FYI', icon: 'MapPin' }
	];

	// Local state for form inputs
	let startDate = filters.startDate || '';
	let endDate = filters.endDate || '';
	let senderFilter = filters.sender || '';

	// Section collapse states
	let showBuckets = true;
	let showTags = true;
	let showDates = true;
	let showOther = true;

	function handleBucketToggle(bucket: StorageBucket) {
		dispatch('toggleBucket', { bucket });
	}

	function handleTagToggle(tag: OverlayTag) {
		dispatch('toggleTag', { tag });
	}

	function handleDateChange() {
		const newFilters = { ...filters };
		newFilters.startDate = startDate || null;
		newFilters.endDate = endDate || null;
		dispatch('change', { filters: newFilters });
	}

	function handleSenderChange() {
		const newFilters = { ...filters };
		newFilters.sender = senderFilter.trim() || null;
		dispatch('change', { filters: newFilters });
	}

	function handleAttachmentsChange(event: Event) {
		const target = event.target as HTMLInputElement;
		const newFilters = { ...filters };
		newFilters.hasAttachments = target.checked ? true : null;
		dispatch('change', { filters: newFilters });
	}

	function handleUnreadChange(event: Event) {
		const target = event.target as HTMLInputElement;
		const newFilters = { ...filters };
		newFilters.isUnread = target.checked ? true : null;
		dispatch('change', { filters: newFilters });
	}

	function handleApply() {
		dispatch('apply');
	}

	// Sync local state with props
	$: startDate = filters.startDate || '';
	$: endDate = filters.endDate || '';
	$: senderFilter = filters.sender || '';
</script>

<aside
	class="bg-white dark:bg-dark-surface border-r border-bg-tertiary dark:border-dark-border overflow-y-auto flex-shrink-0
		   {isMobile ? 'w-full' : 'w-64'} {collapsed ? 'hidden' : 'block'}"
>
	<div class="p-4">
		<h3 class="text-sm font-semibold text-text-primary mb-4">Filters</h3>

		<!-- Buckets Section -->
		<div class="mb-4">
			<button
				class="flex items-center justify-between w-full text-left text-sm font-medium text-text-secondary mb-2"
				on:click={() => (showBuckets = !showBuckets)}
			>
				<span>Groves</span>
				<svg
					class="w-4 h-4 transition-transform {showBuckets ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>
			{#if showBuckets}
				<div class="space-y-1 max-h-48 overflow-y-auto">
					{#each bucketOptions as option}
						<label
							class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:bg-bg-secondary cursor-pointer transition-colors"
						>
							<input
								type="checkbox"
								checked={filters.buckets.includes(option.value)}
								on:change={() => handleBucketToggle(option.value)}
								class="w-4 h-4 rounded border-bg-tertiary text-accent-blue focus:ring-accent-blue"
							/>
							<span class="w-2 h-2 rounded-full {option.color}"></span>
							<span class="text-sm text-text-primary">{option.label}</span>
						</label>
					{/each}
				</div>
			{/if}
		</div>

		<!-- Tags Section -->
		<div class="mb-4">
			<button
				class="flex items-center justify-between w-full text-left text-sm font-medium text-text-secondary mb-2"
				on:click={() => (showTags = !showTags)}
			>
				<span>Tags</span>
				<svg
					class="w-4 h-4 transition-transform {showTags ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>
			{#if showTags}
				<div class="space-y-1">
					{#each tagOptions as option}
						<label
							class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:bg-bg-secondary cursor-pointer transition-colors"
						>
							<input
								type="checkbox"
								checked={filters.tags.includes(option.value)}
								on:change={() => handleTagToggle(option.value)}
								class="w-4 h-4 rounded border-bg-tertiary text-accent-blue focus:ring-accent-blue"
							/>
							<Icon name={option.icon} size={14} />
							<span class="text-sm text-text-primary">{option.label}</span>
						</label>
					{/each}
				</div>
			{/if}
		</div>

		<!-- Date Range Section -->
		<div class="mb-4">
			<button
				class="flex items-center justify-between w-full text-left text-sm font-medium text-text-secondary mb-2"
				on:click={() => (showDates = !showDates)}
			>
				<span>Date Range</span>
				<svg
					class="w-4 h-4 transition-transform {showDates ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>
			{#if showDates}
				<div class="space-y-2">
					<div>
						<label for="start-date" class="block text-xs text-text-muted mb-1">From</label>
						<input
							id="start-date"
							type="date"
							bind:value={startDate}
							on:change={handleDateChange}
							class="w-full px-3 py-1.5 text-sm border border-bg-tertiary rounded-lg
								   focus:outline-none focus:ring-2 focus:ring-accent-blue"
						/>
					</div>
					<div>
						<label for="end-date" class="block text-xs text-text-muted mb-1">To</label>
						<input
							id="end-date"
							type="date"
							bind:value={endDate}
							on:change={handleDateChange}
							class="w-full px-3 py-1.5 text-sm border border-bg-tertiary rounded-lg
								   focus:outline-none focus:ring-2 focus:ring-accent-blue"
						/>
					</div>
				</div>
			{/if}
		</div>

		<!-- Other Filters Section -->
		<div class="mb-4">
			<button
				class="flex items-center justify-between w-full text-left text-sm font-medium text-text-secondary mb-2"
				on:click={() => (showOther = !showOther)}
			>
				<span>Other</span>
				<svg
					class="w-4 h-4 transition-transform {showOther ? 'rotate-180' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 9l-7 7-7-7"
					/>
				</svg>
			</button>
			{#if showOther}
				<div class="space-y-3">
					<!-- Has Attachments -->
					<label
						class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:bg-bg-secondary cursor-pointer transition-colors"
					>
						<input
							type="checkbox"
							checked={filters.hasAttachments === true}
							on:change={handleAttachmentsChange}
							class="w-4 h-4 rounded border-bg-tertiary text-accent-blue focus:ring-accent-blue"
						/>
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
								d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
							/>
						</svg>
						<span class="text-sm text-text-primary">Has attachments</span>
					</label>

					<!-- Unread Only -->
					<label
						class="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:bg-bg-secondary cursor-pointer transition-colors"
					>
						<input
							type="checkbox"
							checked={filters.isUnread === true}
							on:change={handleUnreadChange}
							class="w-4 h-4 rounded border-bg-tertiary text-accent-blue focus:ring-accent-blue"
						/>
						<div class="w-2 h-2 rounded-full bg-accent-blue"></div>
						<span class="text-sm text-text-primary">Unread only</span>
					</label>

					<!-- Sender Filter -->
					<div>
						<label for="sender-filter" class="block text-xs text-text-muted mb-1">From sender</label
						>
						<input
							id="sender-filter"
							type="text"
							placeholder="e.g. john@example.com"
							bind:value={senderFilter}
							on:change={handleSenderChange}
							on:keydown={(e) => e.key === 'Enter' && handleApply()}
							class="w-full px-3 py-1.5 text-sm border border-bg-tertiary rounded-lg
								   focus:outline-none focus:ring-2 focus:ring-accent-blue
								   placeholder:text-text-muted"
						/>
					</div>
				</div>
			{/if}
		</div>

		<!-- Apply Button -->
		<button
			class="w-full py-2 px-4 bg-accent-blue text-white rounded-lg font-medium
				   hover:bg-accent-blue/90 transition-colors focus:outline-none focus:ring-2
				   focus:ring-accent-blue focus:ring-offset-2"
			on:click={handleApply}
		>
			Apply Filters
		</button>
	</div>
</aside>
