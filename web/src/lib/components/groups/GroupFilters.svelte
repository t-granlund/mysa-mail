<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { GroupFilters } from '$lib/stores/groups';

	export let filters: GroupFilters = {};
	export let isExpanded = false;

	const dispatch = createEventDispatcher<{
		filterChange: { filters: GroupFilters };
		clear: void;
	}>();

	// Local filter state
	let participantEmail = filters.participantEmail || '';
	let startDate = filters.startDate || '';
	let endDate = filters.endDate || '';
	let hasAttachments = filters.hasAttachments || false;
	let minMessages = filters.minMessages || null;

	const minMessageOptions = [
		{ value: null, label: 'Any' },
		{ value: 2, label: '2+ messages' },
		{ value: 5, label: '5+ messages' },
		{ value: 10, label: '10+ messages' },
		{ value: 25, label: '25+ messages' }
	];

	$: activeFilterCount = [participantEmail, startDate, endDate, hasAttachments, minMessages].filter(
		Boolean
	).length;

	function applyFilters() {
		const newFilters: GroupFilters = {};
		if (participantEmail) newFilters.participantEmail = participantEmail;
		if (startDate) newFilters.startDate = startDate;
		if (endDate) newFilters.endDate = endDate;
		if (hasAttachments) newFilters.hasAttachments = true;
		if (minMessages) newFilters.minMessages = minMessages;

		dispatch('filterChange', { filters: newFilters });
	}

	function clearFilters() {
		participantEmail = '';
		startDate = '';
		endDate = '';
		hasAttachments = false;
		minMessages = null;
		dispatch('clear');
	}

	function toggleExpanded() {
		isExpanded = !isExpanded;
	}
</script>

<div class="bg-bg-secondary rounded-xl border border-bg-tertiary">
	<!-- Toggle header -->
	<button
		class="w-full flex items-center justify-between p-4 text-left
			   hover:bg-bg-tertiary/50 transition-colors rounded-xl"
		on:click={toggleExpanded}
		aria-expanded={isExpanded}
	>
		<div class="flex items-center gap-2">
			<svg
				class="w-5 h-5 text-text-muted"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
				/>
			</svg>
			<span class="font-medium text-text-primary">Filters</span>
			{#if activeFilterCount > 0}
				<span class="px-1.5 py-0.5 text-xs font-medium rounded-full bg-accent-blue text-white">
					{activeFilterCount}
				</span>
			{/if}
		</div>
		<svg
			class="w-5 h-5 text-text-muted transition-transform duration-200 {isExpanded
				? 'rotate-180'
				: ''}"
			fill="none"
			stroke="currentColor"
			viewBox="0 0 24 24"
			aria-hidden="true"
		>
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
		</svg>
	</button>

	<!-- Filter fields -->
	{#if isExpanded}
		<div class="px-4 pb-4 space-y-4 border-t border-bg-tertiary">
			<!-- Participant search -->
			<div class="pt-4">
				<label
					for="participant-filter"
					class="block text-sm font-medium text-text-secondary mb-1.5"
				>
					Participant email
				</label>
				<input
					id="participant-filter"
					type="email"
					bind:value={participantEmail}
					placeholder="e.g. john@example.com"
					class="w-full px-3 py-2 text-sm rounded-lg
						   bg-bg-primary border border-bg-tertiary
						   text-text-primary placeholder:text-text-muted
						   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent"
				/>
			</div>

			<!-- Date range -->
			<div class="grid grid-cols-2 gap-3">
				<div>
					<label for="start-date" class="block text-sm font-medium text-text-secondary mb-1.5">
						From date
					</label>
					<input
						id="start-date"
						type="date"
						bind:value={startDate}
						class="w-full px-3 py-2 text-sm rounded-lg
							   bg-bg-primary border border-bg-tertiary
							   text-text-primary
							   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent"
					/>
				</div>
				<div>
					<label for="end-date" class="block text-sm font-medium text-text-secondary mb-1.5">
						To date
					</label>
					<input
						id="end-date"
						type="date"
						bind:value={endDate}
						class="w-full px-3 py-2 text-sm rounded-lg
							   bg-bg-primary border border-bg-tertiary
							   text-text-primary
							   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent"
					/>
				</div>
			</div>

			<!-- Minimum messages -->
			<div>
				<label for="min-messages" class="block text-sm font-medium text-text-secondary mb-1.5">
					Minimum messages
				</label>
				<select
					id="min-messages"
					bind:value={minMessages}
					class="w-full px-3 py-2 text-sm rounded-lg
						   bg-bg-primary border border-bg-tertiary
						   text-text-primary
						   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent"
				>
					{#each minMessageOptions as opt}
						<option value={opt.value}>{opt.label}</option>
					{/each}
				</select>
			</div>

			<!-- Has attachments -->
			<label class="flex items-center gap-2 cursor-pointer">
				<input
					type="checkbox"
					bind:checked={hasAttachments}
					class="w-4 h-4 rounded border-bg-tertiary text-accent-blue focus:ring-accent-blue"
				/>
				<span class="text-sm text-text-secondary">Has attachments</span>
			</label>

			<!-- Action buttons -->
			<div class="flex items-center gap-2 pt-2">
				<button
					on:click={applyFilters}
					class="flex-1 px-4 py-2 text-sm font-medium rounded-lg
						   bg-accent-blue text-white
						   hover:bg-accent-blue/90 transition-colors"
				>
					Apply filters
				</button>
				{#if activeFilterCount > 0}
					<button
						on:click={clearFilters}
						class="px-4 py-2 text-sm font-medium rounded-lg
							   bg-bg-tertiary text-text-secondary
							   hover:bg-bg-primary hover:text-text-primary transition-colors"
					>
						Clear
					</button>
				{/if}
			</div>
		</div>
	{/if}
</div>
