<script lang="ts">
	import type { StorageBucket } from '$lib/types/api';
	import { Card, Icon } from '$lib/components/ui';

	export let bucket: StorageBucket;
	export let name: string;
	export let icon: string;
	export let color: string;
	export let count: number = 0;
	export let unreadCount: number = 0;
	export let description: string = '';

	// Map bucket slugs to routes
	const bucketRoutes: Record<StorageBucket, string> = {
		work_primary: '/buckets/work-primary',
		work_brand_a: '/buckets/work_brand_a',
		work_brand_b: '/buckets/work-brand-b',
		work_brand_c: '/buckets/work_brand_c',
		subscriptions_review: '/buckets/subscriptions',
		subscriptions_kept: '/buckets/subscriptions-kept',
		automations_low_priority: '/buckets/automations-low',
		automations_needs_review: '/buckets/automations',
		receipts_invoices: '/buckets/receipts',
		reference: '/buckets/reference',
		archive: '/buckets/archive'
	};

	$: href = bucketRoutes[bucket] || `/buckets/${bucket}`;
</script>

<a {href} class="block group">
	<Card hoverable padding="md">
		<div class="flex items-start gap-4">
			<!-- Color accent bar -->
			<div class="w-1.5 h-16 rounded-full {color}"></div>

			<!-- Icon -->
			<span class="text-3xl flex-shrink-0 text-ink-secondary">
				<Icon name={icon} size={32} strokeWidth={1.5} />
			</span>

			<!-- Content -->
			<div class="flex-1 min-w-0">
				<div class="flex items-center gap-2">
					<h3
						class="font-semibold text-text-primary group-hover:text-accent-blue transition-colors truncate"
					>
						{name}
					</h3>
					{#if unreadCount > 0}
						<span class="px-2 py-0.5 text-xs font-medium rounded-full bg-accent-blue text-white">
							{unreadCount}
						</span>
					{/if}
				</div>

				{#if description}
					<p class="text-sm text-text-muted mt-0.5 truncate">{description}</p>
				{/if}

				<p class="text-sm text-text-secondary mt-1">
					{count.toLocaleString()}
					{count === 1 ? 'message' : 'messages'}
				</p>
			</div>

			<!-- Arrow indicator -->
			<svg
				class="w-5 h-5 text-text-muted group-hover:text-accent-blue group-hover:translate-x-1 transition-all"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
			</svg>
		</div>
	</Card>
</a>
