<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Badge } from '$lib/components/ui';
	import type { ClassifiedMessage, OverlayTag, StorageBucket } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let message: ClassifiedMessage;
	export let query = '';
	export let index = 0;

	const dispatch = createEventDispatcher<{
		click: { message: ClassifiedMessage; index: number };
	}>();

	// Badge variant type (matching Badge.svelte)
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

	// Bucket display config
	const bucketConfig: Record<StorageBucket, { label: string; variant: BadgeVariant }> = {
		work_primary: { label: 'Work Primary', variant: 'workPrimary' },
		work_brand_a: { label: 'Work Brand A', variant: 'work_brand_a' },
		work_brand_b: { label: 'Lash Lounge', variant: 'workBrandB' },
		work_brand_c: { label: 'Work Brand C', variant: 'work_brand_c' },
		subscriptions_review: { label: 'Subs Review', variant: 'default' },
		subscriptions_kept: { label: 'Subscriptions', variant: 'default' },
		automations_low_priority: { label: 'Low Priority', variant: 'automations' },
		automations_needs_review: { label: 'Needs Review', variant: 'automations' },
		receipts_invoices: { label: 'Receipts', variant: 'receipts' },
		reference: { label: 'Reference', variant: 'default' },
		archive: { label: 'Archive', variant: 'default' }
	};

	// Tag display config
	const tagConfig: Partial<
		Record<
			OverlayTag,
			{ label: string; variant: 'urgent' | 'action' | 'fyi' | 'default' | 'waiting' }
		>
	> = {
		urgent: { label: 'Urgent', variant: 'urgent' },
		action_required: { label: 'Action', variant: 'action' },
		waiting_on: { label: 'Waiting', variant: 'waiting' },
		delegate: { label: 'Delegate', variant: 'default' },
		read_later: { label: 'Later', variant: 'fyi' },
		fyi: { label: 'FYI', variant: 'fyi' }
	};

	/** Highlight matching text with yellow background */
	function highlightMatches(text: string, searchQuery: string): string {
		if (!searchQuery.trim() || !text) return escapeHtml(text || '');

		// Split query into words and escape for regex
		const words = searchQuery.trim().split(/\s+/).filter(Boolean);
		if (words.length === 0) return escapeHtml(text);

		// Create regex pattern
		const pattern = words.map(escapeRegex).join('|');
		const regex = new RegExp(`(${pattern})`, 'gi');

		// Replace matches with highlighted spans
		return escapeHtml(text).replace(regex, '<mark class="bg-yellow-200 px-0.5 rounded">$1</mark>');
	}

	function escapeHtml(text: string): string {
		return text
			.replace(/&/g, '&amp;')
			.replace(/</g, '&lt;')
			.replace(/>/g, '&gt;')
			.replace(/"/g, '&quot;')
			.replace(/'/g, '&#039;');
	}

	function escapeRegex(str: string): string {
		return str.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
	}

	/** Get initials from sender name */
	function getInitials(name: string): string {
		return name
			.split(' ')
			.map((n) => n[0])
			.slice(0, 2)
			.join('')
			.toUpperCase();
	}

	/** Generate avatar color from email */
	function getAvatarColor(email: string): string {
		const colors = [
			'bg-accent-blue',
			'bg-accent-green',
			'bg-accent-amber',
			'bg-bucket-workPrimary',
			'bg-bucket-work_brand_a'
		];
		let hash = 0;
		for (let i = 0; i < email.length; i++) {
			hash = email.charCodeAt(i) + ((hash << 5) - hash);
		}
		return colors[Math.abs(hash) % colors.length];
	}

	$: sender = message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'Unknown';
	$: senderEmail = message.from?.emailAddress?.address || '';
	$: initials = getInitials(sender);
	$: avatarColor = getAvatarColor(senderEmail);
	$: timeAgo = formatRelativeTime(new Date(message.receivedDateTime));
	$: bucket = message.classification?.bucket;
	$: bucketInfo = bucket ? bucketConfig[bucket] : null;
	$: tags = message.classification?.overlayTags || [];
	$: isUnread = !message.isRead;
	$: highlightedSubject = highlightMatches(message.subject || '(No subject)', query);
	$: highlightedPreview = highlightMatches(message.bodyPreview || '', query);
</script>

<button
	type="button"
	class="w-full flex items-start gap-4 p-4 bg-white dark:bg-dark-surface-secondary hover:bg-bg-secondary border-b border-bg-tertiary dark:border-dark-border
		   transition-colors duration-150 text-left cursor-pointer group
		   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-accent-blue"
	on:click={() => dispatch('click', { message, index })}
	role="option"
	aria-selected="false"
>
	<!-- Avatar -->
	<div
		class="w-10 h-10 rounded-full {avatarColor} flex items-center justify-center text-white text-sm font-medium flex-shrink-0"
	>
		{initials}
	</div>

	<!-- Content -->
	<div class="flex-1 min-w-0">
		<!-- Header row -->
		<div class="flex items-center gap-2 mb-1">
			<!-- Unread indicator -->
			{#if isUnread}
				<div class="w-2 h-2 rounded-full bg-accent-blue flex-shrink-0" title="Unread"></div>
			{/if}

			<!-- Sender -->
			<span class="font-medium text-text-primary truncate {isUnread ? 'font-semibold' : ''}">
				{sender}
			</span>

			<!-- Bucket badge -->
			{#if bucketInfo}
				<Badge variant={bucketInfo.variant} size="sm">{bucketInfo.label}</Badge>
			{/if}

			<!-- Tags -->
			{#each tags.slice(0, 1) as tag}
				{@const config = tagConfig[tag]}
				{#if config}
					<Badge variant={config.variant} size="sm">{config.label}</Badge>
				{/if}
			{/each}

			<!-- Spacer -->
			<span class="flex-1"></span>

			<!-- Time -->
			<span class="text-xs text-text-muted flex-shrink-0">{timeAgo}</span>
		</div>

		<!-- Subject with highlighting -->
		<p
			class="text-sm text-text-primary truncate {isUnread ? 'font-medium' : ''}"
			title={message.subject}
		>
			{@html highlightedSubject}
		</p>

		<!-- Preview snippet with highlighting -->
		<p class="text-sm text-text-muted line-clamp-2 mt-0.5">
			{@html highlightedPreview}
		</p>

		<!-- Meta row -->
		<div class="flex items-center gap-3 mt-2 text-xs text-text-muted">
			{#if message.hasAttachments}
				<span class="flex items-center gap-1" title="Has attachments">
					<svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
						/>
					</svg>
					Attachments
				</span>
			{/if}

			<span class="truncate" title={senderEmail}>
				{senderEmail}
			</span>
		</div>
	</div>

	<!-- Arrow indicator on hover -->
	<div class="opacity-0 group-hover:opacity-100 transition-opacity text-text-muted">
		<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
		</svg>
	</div>
</button>
