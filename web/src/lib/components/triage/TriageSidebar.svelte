<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Button, Badge, Card, Icon } from '$lib/components/ui';
	import ConfidenceBar from './ConfidenceBar.svelte';
	import ReclassifyDropdown from './ReclassifyDropdown.svelte';
	import ExplainabilityPanel from './ExplainabilityPanel.svelte';
	import type { TriageItem, StorageBucket, AlternativeBucket } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let item: TriageItem | null = null;
	export let isMobile = false;

	const dispatch = createEventDispatcher<{
		accept: void;
		reclassify: StorageBucket;
		skip: void;
		defer: void;
	}>();

	let showReclassify = false;

	// Bucket labels
	const bucketLabels: Record<StorageBucket, string> = {
		work_primary: 'Work Primary',
		work_brand_a: 'Work Brand A',
		work_brand_b: 'Lash Lounge',
		work_brand_c: 'Work Brand C',
		subscriptions_review: 'Subscriptions',
		subscriptions_kept: 'Kept Subs',
		automations_low_priority: 'Low Priority',
		automations_needs_review: 'Needs Review',
		receipts_invoices: 'Receipts',
		reference: 'Reference',
		archive: 'Archive'
	};

	$: message = item?.message;
	$: classification = message?.classification;
	$: sender =
		message?.from?.emailAddress?.name || message?.from?.emailAddress?.address || 'Unknown';
	$: senderEmail = message?.from?.emailAddress?.address || '';
	$: toRecipients =
		message?.toRecipients?.map((r) => r.emailAddress?.name || r.emailAddress?.address).join(', ') ||
		'';
	$: timeAgo = message ? formatRelativeTime(new Date(message.receivedDateTime)) : '';
	$: alternatives = item?.alternativeBuckets || [];

	function handleAccept() {
		dispatch('accept');
	}

	function handleReclassify(bucket: StorageBucket) {
		showReclassify = false;
		dispatch('reclassify', bucket);
	}

	function handleSkip() {
		dispatch('skip');
	}

	function handleDefer() {
		dispatch('defer');
	}
</script>

<aside
	class="border-l border-bg-tertiary dark:border-dark-border bg-white dark:bg-dark-surface-secondary flex flex-col h-full overflow-hidden {isMobile
		? 'w-full'
		: 'w-96'}"
>
	{#if !item}
		<div class="flex-1 flex items-center justify-center p-8">
			<div class="text-center text-text-muted">
				<Icon name="ArrowLeft" size={48} class="text-text-muted mb-3" />
				<p>Select an email to see details</p>
				<p class="text-xs mt-2">Use j/k to navigate</p>
			</div>
		</div>
	{:else}
		<!-- Header -->
		<div class="p-4 border-b border-bg-tertiary">
			<h2 class="font-semibold text-text-primary line-clamp-2">
				{message?.subject || '(No subject)'}
			</h2>
		</div>

		<!-- Content -->
		<div class="flex-1 overflow-y-auto">
			<!-- Email Preview -->
			<div class="p-4 border-b border-bg-tertiary">
				<div class="space-y-2 text-sm">
					<div class="flex">
						<span class="w-16 text-text-muted flex-shrink-0">From:</span>
						<div class="flex-1">
							<span class="font-medium text-text-primary">{sender}</span>
							{#if senderEmail && senderEmail !== sender}
								<span class="text-text-muted block text-xs">{senderEmail}</span>
							{/if}
						</div>
					</div>
					{#if toRecipients}
						<div class="flex">
							<span class="w-16 text-text-muted flex-shrink-0">To:</span>
							<span class="text-text-secondary truncate">{toRecipients}</span>
						</div>
					{/if}
					<div class="flex">
						<span class="w-16 text-text-muted flex-shrink-0">Date:</span>
						<span class="text-text-secondary">{timeAgo}</span>
					</div>
				</div>

				<!-- Preview -->
				{#if message?.bodyPreview}
					<div class="mt-4 p-3 bg-bg-secondary rounded-lg">
						<p class="text-sm text-text-secondary line-clamp-4">
							{message.bodyPreview}
						</p>
					</div>
				{/if}

				<a
					href="/messages/{message?.id}"
					class="inline-block mt-3 text-sm text-accent-blue hover:underline"
				>
					View full email →
				</a>
			</div>

			<!-- Classification -->
			{#if classification}
				<div class="p-4 border-b border-bg-tertiary">
					<h3 class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3">
						Suggested Classification
					</h3>

					<div class="flex items-center gap-3 mb-3">
						<Badge variant="default" size="lg">
							{bucketLabels[classification.bucket] || classification.bucket}
						</Badge>
					</div>

					<div class="mb-3">
						<div class="flex items-center justify-between mb-1">
							<span class="text-xs text-text-muted">Confidence</span>
						</div>
						<ConfidenceBar confidence={classification.confidence} size="md" />
					</div>

					<!-- Overlay Tags -->
					{#if classification.overlayTags?.length > 0}
						<div class="flex flex-wrap gap-1">
							{#each classification.overlayTags as tag}
								<Badge
									variant={tag === 'urgent'
										? 'urgent'
										: tag === 'action_required'
											? 'action'
											: 'fyi'}
									size="sm"
								>
									{tag.replace(/_/g, ' ')}
								</Badge>
							{/each}
						</div>
					{/if}
				</div>

				<!-- Explainability -->
				<div class="p-4 border-b border-bg-tertiary">
					<ExplainabilityPanel {classification} />
				</div>
			{/if}

			<!-- Alternative Buckets -->
			{#if alternatives.length > 0}
				<div class="p-4 border-b border-bg-tertiary">
					<h3 class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3">
						Alternatives
					</h3>
					<div class="space-y-2">
						{#each alternatives as alt}
							<button
								class="w-full flex items-center justify-between p-2 rounded-lg hover:bg-bg-secondary transition-colors text-left"
								on:click={() => handleReclassify(alt.bucket)}
							>
								<span class="text-sm text-text-primary">
									{bucketLabels[alt.bucket] || alt.bucket}
								</span>
								<div class="flex items-center gap-2">
									<span class="text-xs text-text-muted">{alt.confidence}%</span>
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
											d="M9 5l7 7-7 7"
										/>
									</svg>
								</div>
							</button>
						{/each}
					</div>
				</div>
			{/if}
		</div>

		<!-- Actions Footer -->
		<div class="p-4 border-t border-bg-tertiary bg-bg-primary">
			<div class="flex flex-col gap-2">
				<Button variant="primary" on:click={handleAccept}>
					✓ Accept Classification
					<kbd class="ml-2 px-1 py-0.5 text-xs bg-white/20 rounded">Enter</kbd>
				</Button>

				<div class="relative">
					<Button variant="secondary" on:click={() => (showReclassify = !showReclassify)}>
						→ Reclassify
						<kbd class="ml-2 px-1 py-0.5 text-xs bg-bg-tertiary rounded">r</kbd>
					</Button>
					<ReclassifyDropdown
						open={showReclassify}
						currentBucket={classification?.bucket}
						on:select={(e) => handleReclassify(e.detail)}
						on:close={() => (showReclassify = false)}
					/>
				</div>

				<div class="flex gap-2">
					<Button variant="ghost" on:click={handleSkip} class="flex-1">
						Skip
						<kbd class="ml-1 px-1 py-0.5 text-xs bg-bg-tertiary rounded">s</kbd>
					</Button>
					<Button variant="ghost" on:click={handleDefer} class="flex-1">
						Defer
						<kbd class="ml-1 px-1 py-0.5 text-xs bg-bg-tertiary rounded">d</kbd>
					</Button>
				</div>
			</div>
		</div>
	{/if}
</aside>
