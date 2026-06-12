<script lang="ts">
	import { Badge } from '$lib/components/ui';
	import type { ClassifiedMessage, StorageBucket, OverlayTag } from '$lib/types/api';

	export let message: ClassifiedMessage;
	export let backHref = '/inbox';
	export let backLabel = 'Inbox';

	// Bucket display labels
	const bucketLabels: Record<StorageBucket, string> = {
		work_primary: 'Work Primary',
		work_brand_a: 'Work Brand A',
		work_brand_b: 'Lash Lounge',
		work_brand_c: 'Work Brand C',
		subscriptions_review: 'Subscriptions',
		subscriptions_kept: 'Kept Subs',
		automations_low_priority: 'Low Priority',
		automations_needs_review: 'Automations',
		receipts_invoices: 'Receipts',
		reference: 'Reference',
		archive: 'Archive'
	};

	// Map buckets to Badge variants (bucket colors)
	type BadgeVariant =
		| 'workPrimary'
		| 'work_brand_a'
		| 'workBrandB'
		| 'work_brand_c'
		| 'automations'
		| 'receipts'
		| 'urgent'
		| 'action'
		| 'fyi'
		| 'default';

	const bucketVariants: Record<StorageBucket, BadgeVariant> = {
		work_primary: 'workPrimary',
		work_brand_a: 'work_brand_a',
		work_brand_b: 'workBrandB',
		work_brand_c: 'work_brand_c',
		subscriptions_review: 'default',
		subscriptions_kept: 'default',
		automations_low_priority: 'automations',
		automations_needs_review: 'automations',
		receipts_invoices: 'receipts',
		reference: 'default',
		archive: 'default'
	};

	// Overlay tag to badge variant
	const tagVariants: Partial<Record<OverlayTag, BadgeVariant>> = {
		urgent: 'urgent',
		action_required: 'action',
		waiting_on: 'fyi',
		delegate: 'fyi',
		read_later: 'default',
		fyi: 'fyi'
	};

	// Tag display labels
	const tagLabels: Partial<Record<OverlayTag, string>> = {
		urgent: 'Urgent',
		action_required: 'Action Required',
		waiting_on: 'Waiting On',
		delegate: 'Delegate',
		read_later: 'Read Later',
		fyi: 'FYI'
	};

	$: classification = message.classification;
	$: bucket = classification?.bucket;
	$: tags = classification?.overlayTags || [];
</script>

<header class="mb-6">
	<!-- Back navigation -->
	<a
		href={backHref}
		class="inline-flex items-center gap-1 text-sm text-text-muted hover:text-text-primary transition-colors mb-4 group"
		aria-label="Go back to {backLabel}"
	>
		<svg
			class="w-4 h-4 transition-transform group-hover:-translate-x-0.5"
			fill="none"
			stroke="currentColor"
			viewBox="0 0 24 24"
			aria-hidden="true"
		>
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
		</svg>
		<span>Back to {backLabel}</span>
	</a>

	<!-- Subject -->
	<h1 class="text-2xl font-semibold text-text-primary mb-3 leading-tight">
		{message.subject || '(No subject)'}
	</h1>

	<!-- Badges row -->
	<div class="flex flex-wrap items-center gap-2" role="list" aria-label="Message labels">
		{#if bucket}
			<Badge variant={bucketVariants[bucket]} size="md">
				{bucketLabels[bucket] || bucket}
			</Badge>
		{/if}

		{#each tags as tag}
			<Badge variant={tagVariants[tag] || 'default'} size="md">
				{tagLabels[tag] || tag.replace(/_/g, ' ')}
			</Badge>
		{/each}

		{#if message.hasAttachments}
			<Badge variant="default" size="md">
				<svg
					class="w-3 h-3 mr-1"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
					/>
				</svg>
				Attachments
			</Badge>
		{/if}

		{#if message.importance === 'high'}
			<Badge variant="urgent" size="md">
				<svg class="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
					<path d="M13 10V3L4 14h7v7l9-11h-7z" />
				</svg>
				High Priority
			</Badge>
		{/if}

		{#if message.flag?.flagStatus === 'flagged'}
			<Badge variant="action" size="md">
				<svg class="w-3 h-3 mr-1" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
					<path
						d="M3 21v-4m0 0V5a2 2 0 012-2h6.5l1 1H21l-3 6 3 6h-8.5l-1-1H5a2 2 0 00-2 2zm9-13.5V9"
					/>
				</svg>
				Flagged
			</Badge>
		{/if}

		{#if !message.isRead}
			<span class="inline-flex items-center gap-1 text-xs text-accent-blue font-medium">
				<span class="w-2 h-2 rounded-full bg-accent-blue animate-pulse" aria-hidden="true"></span>
				Unread
			</span>
		{/if}
	</div>
</header>
