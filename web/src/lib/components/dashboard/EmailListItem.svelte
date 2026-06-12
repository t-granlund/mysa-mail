<script lang="ts">
	import type { ClassifiedMessage } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let message: ClassifiedMessage;
	export let showBucket = false;

	$: sender = message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'Unknown';
	$: senderInitial = sender.charAt(0).toUpperCase();
	$: timeAgo = formatRelativeTime(new Date(message.receivedDateTime));

	const bucketColors: Record<string, string> = {
		work_primary: 'bg-bucket-workPrimary',
		work_brand_a: 'bg-bucket-work_brand_a',
		work_brand_b: 'bg-bucket-workBrandB',
		work_brand_c: 'bg-bucket-work_brand_c',
		subscriptions_review: 'bg-bucket-automations',
		receipts_invoices: 'bg-bucket-receipts'
	};
</script>

<a
	href="/messages/{message.id}"
	class="flex items-start gap-3 p-3 rounded-lg hover:bg-bg-secondary transition-colors group"
>
	<!-- Avatar -->
	<div
		class="flex-shrink-0 w-10 h-10 rounded-full bg-accent-blue/10 text-accent-blue
				flex items-center justify-center font-medium text-sm"
	>
		{senderInitial}
	</div>

	<!-- Content -->
	<div class="flex-1 min-w-0">
		<div class="flex items-center gap-2">
			<span class="font-medium text-text-primary truncate">{sender}</span>
			<span class="text-xs text-text-muted flex-shrink-0">{timeAgo}</span>
		</div>
		<p class="text-sm text-text-secondary truncate">{message.subject}</p>
		{#if message.bodyPreview}
			<p class="text-xs text-text-muted truncate mt-0.5">{message.bodyPreview}</p>
		{/if}

		<!-- Tags -->
		{#if showBucket && message.classification}
			<div class="flex items-center gap-1.5 mt-1.5">
				<span
					class="w-2 h-2 rounded-full {bucketColors[message.classification.bucket] ||
						'bg-text-muted'}"
				></span>
				<span class="text-xs text-text-muted">
					{message.classification.bucket.replace(/_/g, ' ')}
				</span>
			</div>
		{/if}
	</div>

	<!-- Arrow -->
	<svg
		class="w-4 h-4 text-text-muted opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0"
		fill="none"
		stroke="currentColor"
		viewBox="0 0 24 24"
	>
		<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
	</svg>
</a>
