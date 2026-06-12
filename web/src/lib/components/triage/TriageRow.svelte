<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, scale } from 'svelte/transition';
	import { Checkbox, Badge } from '$lib/components/ui';
	import ConfidenceBar from './ConfidenceBar.svelte';
	import type { TriageItem, StorageBucket } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';
	import Icon from '$lib/components/ui/Icon.svelte';

	export let item: TriageItem;
	export let selected = false;
	export let checked = false;
	export let index = 0;

	let isHovered = false;

	const dispatch = createEventDispatcher<{
		select: { item: TriageItem; index: number };
		check: { checked: boolean };
		accept: void;
		reject: void;
		reclassify: void;
	}>();

	// Bucket display config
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

	// Priority icon name based on overlay tags
	function getPriorityIconName(item: TriageItem): string {
		const tags = item.message.classification?.overlayTags || [];
		if (tags.includes('urgent')) return 'Flame';
		if (tags.includes('action_required')) return 'Target';
		return 'Zap';
	}

	// Priority icon color based on overlay tags
	function getPriorityIconColor(item: TriageItem): string {
		const tags = item.message.classification?.overlayTags || [];
		if (tags.includes('urgent')) return 'text-accent-red';
		if (tags.includes('action_required')) return 'text-accent-blue';
		return 'text-accent-amber';
	}

	$: message = item.message;
	$: classification = message.classification;
	$: sender = message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'Unknown';
	$: senderEmail = message.from?.emailAddress?.address || '';
	$: timeAgo = formatRelativeTime(new Date(message.receivedDateTime));
	$: bucket = classification?.bucket;
	$: confidence = classification?.confidence ?? 0;
	$: priorityIconName = getPriorityIconName(item);
	$: priorityIconColor = getPriorityIconColor(item);

	function handleClick() {
		dispatch('select', { item, index });
	}

	function handleCheckChange(e: CustomEvent<boolean>) {
		dispatch('check', { checked: e.detail });
	}

	function handleAccept(e: MouseEvent) {
		e.stopPropagation();
		dispatch('accept');
	}

	function handleReject(e: MouseEvent) {
		e.stopPropagation();
		dispatch('reject');
	}
</script>

<div
	class="group relative flex items-start gap-3 p-3 border-b border-bg-tertiary cursor-pointer transition-all duration-150
		   {selected
		? 'bg-accent-blue/10 border-l-[3px] border-l-accent-blue ring-1 ring-accent-blue/20 ring-inset'
		: 'hover:bg-bg-secondary border-l-[3px] border-l-transparent'}
		   {checked ? 'bg-accent-blue/5' : ''}"
	role="option"
	aria-selected={selected}
	tabindex={selected ? 0 : -1}
	on:click={handleClick}
	on:keydown={(e) => e.key === 'Enter' && handleClick()}
	on:mouseenter={() => (isHovered = true)}
	on:mouseleave={() => (isHovered = false)}
>
	<!-- Selection indicator -->
	{#if selected}
		<div
			class="absolute left-0 top-1/2 -translate-y-1/2 w-1 h-8 bg-accent-blue rounded-r-full"
			in:scale={{ duration: 150 }}
		></div>
	{/if}

	<!-- Checkbox -->
	<div class="pt-0.5" on:click|stopPropagation on:keydown|stopPropagation role="presentation">
		<Checkbox {checked} on:change={handleCheckChange} />
	</div>

	<!-- Priority Icon -->
	<span
		class="pt-0.5 flex-shrink-0 {priorityIconColor}"
		role="img"
		aria-label={priorityIconName === 'Flame'
			? 'Urgent'
			: priorityIconName === 'Target'
				? 'Action required'
				: 'Normal priority'}
	>
		<Icon name={priorityIconName} size={18} />
	</span>

	<!-- Main Content -->
	<div class="flex-1 min-w-0">
		<!-- Subject -->
		<p
			class="font-medium text-text-primary truncate {selected ? 'text-accent-blue' : ''}"
			title={message.subject}
		>
			{message.subject || '(No subject)'}
		</p>

		<!-- From -->
		<p class="text-sm text-text-secondary truncate">
			<span class="text-text-muted">From:</span>
			{sender}
			{#if senderEmail && senderEmail !== sender}
				<span class="text-text-muted">({senderEmail})</span>
			{/if}
		</p>

		<!-- Suggested Bucket + Confidence -->
		{#if bucket}
			<div class="flex items-center gap-2 mt-1.5">
				<span class="text-text-muted">→</span>
				<Badge variant="default" size="sm">{bucketLabels[bucket] || bucket}</Badge>
				<div class="w-20">
					<ConfidenceBar {confidence} size="sm" showLabel={true} />
				</div>
			</div>
		{/if}
	</div>

	<!-- Time -->
	<span class="text-xs text-text-muted flex-shrink-0 pt-1">{timeAgo}</span>

	<!-- Quick Actions -->
	<div
		class="flex items-center gap-1 opacity-0 group-hover:opacity-100 focus-within:opacity-100 {selected
			? 'opacity-100'
			: ''} transition-opacity"
		role="group"
		aria-label="Triage actions"
	>
		<!-- Accept button with keyboard hint -->
		<div class="relative">
			<button
				on:click={handleAccept}
				class="p-2 rounded-lg text-accent-green hover:bg-accent-green/10 hover:scale-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-green transition-all min-w-[44px] min-h-[44px] flex items-center justify-center"
				aria-label="Accept classification (keyboard: a)"
				type="button"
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
						d="M5 13l4 4L19 7"
					/>
				</svg>
			</button>
			<!-- Keyboard hint on hover (decorative) -->
			{#if isHovered || selected}
				<span
					class="absolute -bottom-5 left-1/2 -translate-x-1/2 text-[10px] font-mono text-text-muted whitespace-nowrap"
					in:fade={{ duration: 100 }}
					aria-hidden="true"
				>
					a
				</span>
			{/if}
		</div>

		<!-- Skip button with keyboard hint -->
		<div class="relative">
			<button
				on:click={handleReject}
				class="p-2 rounded-lg text-text-secondary dark:text-dark-text-secondary hover:text-accent-amber hover:bg-accent-amber/10 hover:scale-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-amber transition-all min-w-[44px] min-h-[44px] flex items-center justify-center"
				aria-label="Skip for now (keyboard: s)"
				type="button"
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
						d="M13 5l7 7-7 7M5 5l7 7-7 7"
					/>
				</svg>
			</button>
			{#if isHovered || selected}
				<span
					class="absolute -bottom-5 left-1/2 -translate-x-1/2 text-[10px] font-mono text-text-muted whitespace-nowrap"
					in:fade={{ duration: 100 }}
					aria-hidden="true"
				>
					s
				</span>
			{/if}
		</div>
	</div>
</div>
