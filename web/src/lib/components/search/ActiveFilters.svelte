<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { SearchFilters } from '$lib/stores/search';
	import type { StorageBucket, OverlayTag } from '$lib/types/api';

	export let filters: SearchFilters;

	const dispatch = createEventDispatcher<{
		remove: { filterType: keyof SearchFilters; value?: string };
		clearAll: void;
	}>();

	// Bucket display names
	const bucketNames: Record<StorageBucket, string> = {
		work_primary: 'Work Primary',
		work_brand_a: 'Work Brand A',
		work_brand_b: 'Lash Lounge',
		work_brand_c: 'Work Brand C',
		subscriptions_review: 'Subs Review',
		subscriptions_kept: 'Subscriptions',
		automations_low_priority: 'Low Priority',
		automations_needs_review: 'Needs Review',
		receipts_invoices: 'Receipts',
		reference: 'Reference',
		archive: 'Archive'
	};

	// Tag display names
	const tagNames: Partial<Record<OverlayTag, string>> = {
		urgent: 'Urgent',
		action_required: 'Action Required',
		waiting_on: 'Waiting On',
		delegate: 'Delegate',
		read_later: 'Read Later',
		fyi: 'FYI'
	};

	function formatDate(date: string): string {
		return new Date(date).toLocaleDateString('en-US', {
			month: 'short',
			day: 'numeric',
			year: 'numeric'
		});
	}

	// Build array of active filter chips
	$: activeChips = [
		...filters.buckets.map((b) => ({
			type: 'buckets' as const,
			value: b,
			label: `Bucket: ${bucketNames[b]}`
		})),
		...filters.tags.map((t) => ({
			type: 'tags' as const,
			value: t,
			label: `Tag: ${tagNames[t]}`
		})),
		...(filters.startDate
			? [
					{
						type: 'startDate' as const,
						value: undefined,
						label: `From: ${formatDate(filters.startDate)}`
					}
				]
			: []),
		...(filters.endDate
			? [
					{
						type: 'endDate' as const,
						value: undefined,
						label: `To: ${formatDate(filters.endDate)}`
					}
				]
			: []),
		...(filters.hasAttachments !== null
			? [
					{
						type: 'hasAttachments' as const,
						value: undefined,
						label: filters.hasAttachments ? 'Has attachments' : 'No attachments'
					}
				]
			: []),
		...(filters.isUnread !== null
			? [
					{
						type: 'isUnread' as const,
						value: undefined,
						label: filters.isUnread ? 'Unread only' : 'Read only'
					}
				]
			: []),
		...(filters.sender
			? [{ type: 'sender' as const, value: undefined, label: `From: ${filters.sender}` }]
			: [])
	];

	$: hasFilters = activeChips.length > 0;
</script>

{#if hasFilters}
	<div
		class="flex flex-wrap items-center gap-2 px-4 py-2 bg-bg-secondary border-b border-bg-tertiary"
	>
		<span class="text-xs text-text-muted font-medium">Active filters:</span>

		{#each activeChips as chip}
			<button
				class="inline-flex items-center gap-1.5 px-2.5 py-1 bg-white dark:bg-dark-surface-secondary border border-bg-tertiary dark:border-dark-border
					   rounded-full text-xs text-text-secondary hover:bg-bg-tertiary transition-colors group"
				on:click={() => dispatch('remove', { filterType: chip.type, value: chip.value })}
				title="Click to remove"
			>
				{chip.label}
				<svg
					class="w-3 h-3 text-text-muted group-hover:text-accent-red transition-colors"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M6 18L18 6M6 6l12 12"
					/>
				</svg>
			</button>
		{/each}

		<button
			class="text-xs text-accent-blue hover:text-accent-blue/80 transition-colors ml-2"
			on:click={() => dispatch('clearAll')}
		>
			Clear all
		</button>
	</div>
{/if}
