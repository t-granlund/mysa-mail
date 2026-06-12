<script lang="ts">
	import { Card } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import SpruceTree from '$lib/components/icons/SpruceTree.svelte';
	import type { BucketSummary, StorageBucket } from '$lib/types/api';

	export let summaries: BucketSummary[] = [];

	// Bucket display configuration
	const bucketConfig: Record<StorageBucket, { label: string; color: string; href: string }> = {
		work_primary: { label: 'Work Primary', color: 'bg-bucket-workPrimary', href: '/buckets/work-primary' },
		work_brand_a: { label: 'Work Brand A', color: 'bg-bucket-work_brand_a', href: '/buckets/work_brand_a' },
		work_brand_b: {
			label: 'Lash Lounge',
			color: 'bg-bucket-workBrandB',
			href: '/buckets/work-brand-b'
		},
		work_brand_c: { label: 'Work Brand C', color: 'bg-bucket-work_brand_c', href: '/buckets/work_brand_c' },
		subscriptions_review: {
			label: 'Subscriptions',
			color: 'bg-bucket-automations',
			href: '/subscriptions'
		},
		subscriptions_kept: {
			label: 'Kept Subscriptions',
			color: 'bg-accent-green',
			href: '/subscriptions'
		},
		automations_low_priority: {
			label: 'Low Priority',
			color: 'bg-text-muted',
			href: '/automations'
		},
		automations_needs_review: {
			label: 'Needs Review',
			color: 'bg-accent-amber',
			href: '/automations'
		},
		receipts_invoices: { label: 'Receipts', color: 'bg-bucket-receipts', href: '/receipts' },
		reference: { label: 'Reference', color: 'bg-accent-blue', href: '/reference' },
		archive: { label: 'Archive', color: 'bg-text-muted', href: '/archive' }
	};

	// Filter to main buckets we want to show
	const mainBuckets: StorageBucket[] = [
		'work_primary',
		'work_brand_a',
		'work_brand_b',
		'work_brand_c',
		'subscriptions_review',
		'receipts_invoices'
	];

	$: filteredSummaries = summaries.filter((s) => mainBuckets.includes(s.bucket));
	$: maxCount = Math.max(...filteredSummaries.map((s) => s.totalCount), 1);
</script>

<Card padding="none">
	<div class="p-4 border-b border-bg-tertiary">
		<h2 class="font-semibold text-text-primary flex items-center gap-2">
			<SpruceTree size={18} class="text-sage-600" />
			<span>Groves Overview</span>
		</h2>
	</div>

	{#if filteredSummaries.length === 0}
		<div class="p-8 text-center">
			<SpruceTree size={32} class="text-sage-400 mx-auto mb-2" />
			<p class="text-text-muted text-sm">No grove data available</p>
		</div>
	{:else}
		<div class="p-4 space-y-3">
			{#each filteredSummaries as summary (summary.bucket)}
				{@const config = bucketConfig[summary.bucket]}
				{@const barWidth = (summary.totalCount / maxCount) * 100}
				{#if config}
					<a href={config.href} class="block group">
						<div class="flex items-center justify-between mb-1">
							<span
								class="text-sm text-text-primary group-hover:text-accent-blue transition-colors"
							>
								{config.label}
							</span>
							<div class="flex items-center gap-2">
								{#if summary.unreadCount > 0}
									<span class="text-xs font-medium text-accent-blue">
										{summary.unreadCount} new
									</span>
								{/if}
								<span class="text-sm text-text-muted">
									{summary.totalCount}
								</span>
							</div>
						</div>
						<div class="h-2 bg-bg-tertiary rounded-full overflow-hidden">
							<div
								class="h-full rounded-full transition-all duration-300 {config.color}"
								style="width: {barWidth}%"
							></div>
						</div>
					</a>
				{/if}
			{/each}
		</div>
	{/if}
</Card>
