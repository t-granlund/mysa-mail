<script lang="ts">
	import { BucketCard } from '$lib/components/buckets';
	import { Icon } from '$lib/components/ui';
	import SpruceTree from '$lib/components/icons/SpruceTree.svelte';
	import { unreadCounts, bucketSummaries } from '$lib/stores';
	import type { StorageBucket } from '$lib/types/api';

	// Define all buckets with their display info
	interface BucketInfo {
		id: StorageBucket;
		name: string;
		icon: string;
		color: string;
		description: string;
		category: 'business' | 'automated' | 'system';
	}

	const buckets: BucketInfo[] = [
		// Business buckets
		{
			id: 'work_primary',
			name: 'Work Primary',
			icon: 'Building2',
			color: 'bg-bucket-workPrimary',
			description: 'Emails from Work Primary partnerships and communications',
			category: 'business'
		},
		{
			id: 'work_brand_a',
			name: 'Work Brand A',
			icon: 'Store',
			color: 'bg-bucket-work_brand_a',
			description: 'French bulldog business communications',
			category: 'business'
		},
		{
			id: 'work_brand_b',
			name: 'Lash Lounge',
			icon: 'Eye',
			color: 'bg-bucket-workBrandB',
			description: 'Lash Lounge franchise operations',
			category: 'business'
		},
		{
			id: 'work_brand_c',
			name: 'Work Brand C',
			icon: 'Scissors',
			color: 'bg-bucket-work_brand_c',
			description: 'Work Brand C barbershop updates',
			category: 'business'
		},
		// Automated buckets
		{
			id: 'subscriptions_review',
			name: 'Subscriptions',
			icon: 'Newspaper',
			color: 'bg-accent-blue',
			description: 'Newsletters and subscriptions for review',
			category: 'automated'
		},
		{
			id: 'automations_needs_review',
			name: 'Automations',
			icon: 'Bot',
			color: 'bg-bucket-automations',
			description: 'Automated emails needing attention',
			category: 'automated'
		},
		{
			id: 'receipts_invoices',
			name: 'Receipts & Invoices',
			icon: 'Receipt',
			color: 'bg-bucket-receipts',
			description: 'Purchase confirmations and invoices',
			category: 'automated'
		},
		// System buckets
		{
			id: 'reference',
			name: 'Reference',
			icon: 'BookOpen',
			color: 'bg-text-muted',
			description: 'Emails saved for future reference',
			category: 'system'
		},
		{
			id: 'archive',
			name: 'Archive',
			icon: 'Package',
			color: 'bg-text-muted',
			description: 'Archived emails you no longer need',
			category: 'system'
		}
	];

	// Group buckets by category
	$: businessBuckets = buckets.filter((b) => b.category === 'business');
	$: automatedBuckets = buckets.filter((b) => b.category === 'automated');
	$: systemBuckets = buckets.filter((b) => b.category === 'system');

	// Get counts from store
	function getCount(bucket: StorageBucket): number {
		const summary = $bucketSummaries.find((s) => s.bucket === bucket);
		return summary?.totalCount ?? 0;
	}

	function getUnread(bucket: StorageBucket): number {
		return $unreadCounts[bucket] ?? 0;
	}

	// Calculate totals
	$: totalMessages = buckets.reduce((sum, b) => sum + getCount(b.id), 0);
	$: totalUnread = buckets.reduce((sum, b) => sum + getUnread(b.id), 0);
</script>

<svelte:head>
	<title>Groves | Mysa Mail</title>
</svelte:head>

<div class="min-h-full bg-bg-secondary dark:bg-dark-surface">
	<!-- Header -->
	<div
		class="bg-white dark:bg-dark-surface-secondary border-b border-bg-tertiary dark:border-dark-border"
	>
		<div class="px-4 md:px-6 py-3 md:py-4">
			<div class="flex items-center justify-between gap-4">
				<div class="min-w-0">
					<h1
						class="text-xl md:text-2xl font-bold text-text-primary dark:text-dark-text-primary flex items-center gap-2"
					>
						<SpruceTree size={24} class="text-sage-600" />
						Groves
					</h1>
					<p class="text-sm text-text-muted dark:text-dark-text-muted mt-0.5 hidden sm:block">
						Organized views of your categorized emails
					</p>
				</div>
				<div class="text-right shrink-0">
					<p class="text-xl md:text-2xl font-bold text-text-primary dark:text-dark-text-primary">
						{totalMessages.toLocaleString()}
					</p>
					<p class="text-xs md:text-sm text-text-muted dark:text-dark-text-muted">
						<span class="hidden sm:inline">total </span>messages
						{#if totalUnread > 0}
							· <span class="text-accent-blue font-medium">{totalUnread}</span>
						{/if}
					</p>
				</div>
			</div>
		</div>
	</div>

	<div class="p-4 md:p-6 space-y-6 md:space-y-8">
		<!-- Business Buckets -->
		<section>
			<h2
				class="text-base md:text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-3 md:mb-4 flex items-center gap-2"
			>
				<Icon name="Building2" size={20} class="inline-block" /> Business
			</h2>
			<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4">
				{#each businessBuckets as bucket}
					<BucketCard
						bucket={bucket.id}
						name={bucket.name}
						icon={bucket.icon}
						color={bucket.color}
						description={bucket.description}
						count={getCount(bucket.id)}
						unreadCount={getUnread(bucket.id)}
					/>
				{/each}
			</div>
		</section>

		<!-- Automated Buckets -->
		<section>
			<h2
				class="text-base md:text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-3 md:mb-4 flex items-center gap-2"
			>
				<Icon name="Bot" size={20} class="inline-block" /> Automated
			</h2>
			<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 md:gap-4">
				{#each automatedBuckets as bucket}
					<BucketCard
						bucket={bucket.id}
						name={bucket.name}
						icon={bucket.icon}
						color={bucket.color}
						description={bucket.description}
						count={getCount(bucket.id)}
						unreadCount={getUnread(bucket.id)}
					/>
				{/each}
			</div>
		</section>

		<!-- System Buckets -->
		<section>
			<h2
				class="text-base md:text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-3 md:mb-4 flex items-center gap-2"
			>
				<Icon name="Settings" size={20} class="inline-block" /> System
			</h2>
			<div class="grid grid-cols-1 sm:grid-cols-2 gap-3 md:gap-4">
				{#each systemBuckets as bucket}
					<BucketCard
						bucket={bucket.id}
						name={bucket.name}
						icon={bucket.icon}
						color={bucket.color}
						description={bucket.description}
						count={getCount(bucket.id)}
						unreadCount={getUnread(bucket.id)}
					/>
				{/each}
			</div>
		</section>
	</div>
</div>
