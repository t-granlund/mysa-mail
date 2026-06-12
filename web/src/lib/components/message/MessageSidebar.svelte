<script lang="ts">
	import { Badge, Button } from '$lib/components/ui';
	import { ConfidenceBar } from '$lib/components/triage';
	import { EmailSummary } from '$lib/components/ai';
	import { summarizeMessage, type EmailSummary as EmailSummaryData } from '$lib/api/endpoints/ai';
	import SenderCard from './SenderCard.svelte';
	import type { ClassifiedMessage, OverlayTag, StorageBucket } from '$lib/types/api';
	import { onMount } from 'svelte';

	export let message: ClassifiedMessage;
	export let threadCount = 0;
	export let onAddTag: (tag: OverlayTag) => void = () => {};
	export let onRemoveTag: (tag: OverlayTag) => void = () => {};
	export let showAiSummary = true;

	// AI Summary state
	let aiSummary: EmailSummaryData | null = null;
	let summaryLoading = false;
	let summaryError = '';

	// Load AI summary when message changes
	$: if (showAiSummary && message?.id) {
		loadAiSummary(message.id);
	}

	async function loadAiSummary(messageId: string) {
		summaryLoading = true;
		summaryError = '';
		try {
			aiSummary = await summarizeMessage(messageId);
		} catch (e) {
			aiSummary = null;
			// Don't show error for demo mode or missing AI
		} finally {
			summaryLoading = false;
		}
	}

	const allTags: OverlayTag[] = [
		'urgent',
		'action_required',
		'waiting_on',
		'delegate',
		'read_later',
		'fyi'
	];

	const tagLabels: Partial<Record<OverlayTag, string>> = {
		urgent: 'Urgent',
		action_required: 'Action Required',
		waiting_on: 'Waiting On',
		delegate: 'Delegate',
		read_later: 'Read Later',
		fyi: 'FYI'
	};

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

	// Map buckets to Badge variants
	type BadgeVariant =
		| 'workPrimary'
		| 'work_brand_a'
		| 'workBrandB'
		| 'work_brand_c'
		| 'automations'
		| 'receipts'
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

	$: classification = message.classification;
	$: currentTags = classification?.overlayTags || [];
	$: availableTags = allTags.filter((t) => !currentTags.includes(t));
	$: signals = classification?.signals || {};
	$: matchedRules = classification?.matchedRules || [];
</script>

<div class="space-y-4">
	<!-- Sender Card -->
	<SenderCard {message} />

	<!-- AI Summary -->
	{#if showAiSummary}
		<EmailSummary data={aiSummary} loading={summaryLoading} compact />
	{/if}

	<!-- Classification -->
	{#if classification}
		<section
			class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4"
			aria-labelledby="classification-heading"
		>
			<h3
				id="classification-heading"
				class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3"
			>
				Classification
			</h3>

			<div class="space-y-3">
				<!-- Bucket -->
				<div class="flex items-center justify-between">
					<span class="text-sm text-text-muted">Bucket</span>
					<Badge variant={bucketVariants[classification.bucket]} size="md">
						{bucketLabels[classification.bucket] || classification.bucket}
					</Badge>
				</div>

				<!-- Confidence -->
				<div>
					<div class="flex items-center justify-between mb-1">
						<span class="text-sm text-text-muted">Confidence</span>
						<span class="text-sm font-medium text-text-primary">{classification.confidence}%</span>
					</div>
					<ConfidenceBar confidence={classification.confidence} size="md" />
				</div>

				<!-- Reason -->
				{#if classification.reasonText}
					<div>
						<span class="text-sm text-text-muted block mb-1">Why this classification?</span>
						<p class="text-sm text-text-secondary bg-bg-secondary p-2 rounded">
							{classification.reasonText}
						</p>
					</div>
				{/if}

				<!-- Signals -->
				{#if Object.keys(signals).length > 0}
					<details class="text-sm">
						<summary
							class="text-text-muted cursor-pointer hover:text-text-secondary transition-colors"
						>
							View classification signals
						</summary>
						<div class="mt-2 p-2 bg-bg-secondary rounded text-xs font-mono space-y-1">
							{#if signals.senderDomain}
								<div><span class="text-text-muted">Domain:</span> {signals.senderDomain}</div>
							{/if}
							{#if signals.subjectKeywords?.length}
								<div>
									<span class="text-text-muted">Keywords:</span>
									{signals.subjectKeywords.join(', ')}
								</div>
							{/if}
							{#if signals.hasAttachments !== undefined}
								<div>
									<span class="text-text-muted">Has attachments:</span>
									{signals.hasAttachments ? 'Yes' : 'No'}
								</div>
							{/if}
						</div>
					</details>
				{/if}
			</div>
		</section>
	{/if}

	<!-- Tags -->
	<section
		class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4"
		aria-labelledby="tags-heading"
	>
		<h3 id="tags-heading" class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3">
			Tags
		</h3>

		<!-- Current tags -->
		{#if currentTags.length > 0}
			<div class="flex flex-wrap gap-2 mb-3" role="list" aria-label="Current tags">
				{#each currentTags as tag}
					<button
						class="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-full
							   bg-accent-blue/10 text-accent-blue hover:bg-accent-red/10 hover:text-accent-red
							   transition-colors group"
						on:click={() => onRemoveTag(tag)}
						title="Remove tag: {tag.replace(/_/g, ' ')}"
						aria-label="Remove tag: {tag.replace(/_/g, ' ')}"
					>
						<span>{tag.replace(/_/g, ' ')}</span>
						<svg
							class="w-3 h-3 opacity-0 group-hover:opacity-100 transition-opacity"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							aria-hidden="true"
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
			</div>
		{:else}
			<p class="text-sm text-text-muted mb-3">No tags applied</p>
		{/if}

		<!-- Add tag buttons -->
		{#if availableTags.length > 0}
			<div class="border-t border-bg-tertiary pt-3">
				<span class="text-xs text-text-muted block mb-2">Add a tag:</span>
				<div class="flex flex-wrap gap-1">
					{#each availableTags as tag}
						<button
							class="text-xs px-2 py-1 rounded-full bg-bg-secondary text-text-muted
								   hover:bg-accent-blue/10 hover:text-accent-blue transition-colors"
							on:click={() => onAddTag(tag)}
							aria-label="Add tag: {tagLabels[tag]}"
						>
							+ {tagLabels[tag]}
						</button>
					{/each}
				</div>
			</div>
		{/if}
	</section>

	<!-- Matched Rules -->
	{#if matchedRules.length > 0}
		<section
			class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4"
			aria-labelledby="rules-heading"
		>
			<h3
				id="rules-heading"
				class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3"
			>
				Matched Rules
			</h3>
			<ul class="space-y-2">
				{#each matchedRules as rule}
					<li class="flex items-center gap-2 text-sm">
						<svg
							class="w-4 h-4 text-accent-blue flex-shrink-0"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							aria-hidden="true"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
							/>
						</svg>
						<span class="text-text-primary flex-1">{rule}</span>
						<a
							href="/rules"
							class="text-xs text-accent-blue hover:underline"
							aria-label="Edit rule: {rule}"
						>
							Edit
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	<!-- Thread info -->
	{#if threadCount > 1}
		<section
			class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4"
			aria-labelledby="thread-heading"
		>
			<h3
				id="thread-heading"
				class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3"
			>
				Conversation
			</h3>
			<div class="flex items-center gap-3">
				<div class="w-10 h-10 rounded-full bg-accent-blue/10 flex items-center justify-center">
					<svg
						class="w-5 h-5 text-accent-blue"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						aria-hidden="true"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
						/>
					</svg>
				</div>
				<div>
					<p class="text-sm font-medium text-text-primary">{threadCount} messages</p>
					<p class="text-xs text-text-muted">in this conversation</p>
				</div>
			</div>
			<a
				href="/messages?conversation={message.conversationId}"
				class="mt-3 w-full inline-flex items-center justify-center gap-2 px-3 py-2 text-sm rounded-lg
					   bg-bg-secondary text-text-secondary hover:bg-accent-blue/10 hover:text-accent-blue transition-colors"
			>
				<svg
					class="w-4 h-4"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 6h16M4 10h16M4 14h16M4 18h16"
					/>
				</svg>
				View full thread
			</a>
		</section>
	{/if}
</div>
