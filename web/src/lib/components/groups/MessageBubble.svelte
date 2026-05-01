<script lang="ts">
	import type { ClassifiedMessage } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';
	import { sanitizeEmailHtml, sanitizePlainText } from '$lib/utils/sanitize';

	export let message: ClassifiedMessage;
	export let isCurrentMessage = false;
	export let showReplyIndicator = true;

	// Get sender info
	function getSenderName(msg: ClassifiedMessage): string {
		return msg.from?.emailAddress?.name || msg.from?.emailAddress?.address || 'Unknown';
	}

	function getSenderEmail(msg: ClassifiedMessage): string {
		return msg.from?.emailAddress?.address || '';
	}

	function getSenderInitial(msg: ClassifiedMessage): string {
		const name = getSenderName(msg);
		return name.charAt(0).toUpperCase();
	}

	// Avatar color based on email hash
	function getAvatarColor(email: string): string {
		const colors = [
			'bg-accent-blue',
			'bg-accent-purple',
			'bg-accent-green',
			'bg-accent-amber',
			'bg-accent-red'
		];
		const hash = email.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
		return colors[hash % colors.length];
	}

	// Check if message is a reply (simple heuristic)
	function isReply(msg: ClassifiedMessage): boolean {
		return msg.subject?.toLowerCase().startsWith('re:') || false;
	}

	/**
	 * Get sanitized body HTML for safe rendering.
	 * Uses DOMPurify-based sanitization from central utility.
	 */
	function getBodyHtml(msg: ClassifiedMessage): string {
		const body =
			typeof msg.body === 'string' ? { content: msg.body, contentType: 'text' as const } : msg.body;
		if (body?.content) {
			return body.contentType === 'html'
				? sanitizeEmailHtml(body.content)
				: sanitizePlainText(body.content);
		}
		return sanitizePlainText(msg.bodyPreview || '');
	}

	// Get attachment count
	function getAttachmentInfo(msg: ClassifiedMessage): { count: number; text: string } | null {
		if (!msg.hasAttachments) return null;
		// We don't have the actual count in this type, so just indicate presence
		return { count: 1, text: 'attachment' };
	}

	$: senderName = getSenderName(message);
	$: senderEmail = getSenderEmail(message);
	$: senderInitial = getSenderInitial(message);
	$: avatarColor = getAvatarColor(senderEmail);
	$: timeAgo = formatRelativeTime(new Date(message.receivedDateTime));
	$: bodyHtml = getBodyHtml(message);
	$: attachmentInfo = getAttachmentInfo(message);
	$: isReplyMessage = isReply(message);
</script>

<article
	class="rounded-xl border p-4 transition-all duration-200
		   {isCurrentMessage
		? 'border-accent-blue bg-accent-blue/5 ring-1 ring-accent-blue/20'
		: 'border-bg-tertiary bg-bg-primary hover:border-bg-secondary'}"
	aria-current={isCurrentMessage ? 'true' : undefined}
>
	<!-- Header -->
	<header class="flex items-start gap-3 mb-3">
		<!-- Avatar -->
		<div
			class="flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-sm font-medium text-white
				   {isCurrentMessage ? 'bg-accent-blue' : avatarColor}"
			aria-hidden="true"
		>
			{senderInitial}
		</div>

		<!-- Sender info -->
		<div class="flex-1 min-w-0">
			<div class="flex items-center gap-2 flex-wrap">
				<span class="font-semibold text-text-primary">
					{senderName}
				</span>
				{#if senderName !== senderEmail}
					<span class="text-sm text-text-muted truncate">
						{senderEmail}
					</span>
				{/if}
			</div>
			<div class="flex items-center gap-2 text-sm text-text-muted">
				<time
					datetime={message.receivedDateTime}
					title={new Date(message.receivedDateTime).toLocaleString()}
				>
					{timeAgo}
				</time>
				{#if isCurrentMessage}
					<span
						class="px-1.5 py-0.5 text-xs font-medium rounded bg-accent-blue/20 text-accent-blue"
					>
						Current
					</span>
				{/if}
				{#if showReplyIndicator && isReplyMessage}
					<span class="text-xs text-text-muted" title="Reply"> ↩️ Reply </span>
				{/if}
			</div>
		</div>

		<!-- Link to full message -->
		<a
			href="/messages/{message.id}"
			class="flex-shrink-0 p-1.5 rounded-lg text-text-muted hover:text-accent-blue hover:bg-accent-blue/10 transition-colors"
			title="View full message"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
				/>
			</svg>
			<span class="sr-only">Open message</span>
		</a>
	</header>

	<!-- Subject (if different from thread subject) -->
	{#if message.subject}
		<h4 class="text-sm font-medium text-text-primary mb-2 truncate" title={message.subject}>
			{message.subject}
		</h4>
	{/if}

	<!-- Body -->
	<div class="prose prose-sm max-w-none text-text-secondary message-body">
		{@html bodyHtml}
	</div>

	<!-- Attachments -->
	{#if attachmentInfo}
		<div class="mt-3 pt-3 border-t border-bg-tertiary">
			<div class="flex items-center gap-2 text-sm text-text-muted">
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
						d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
					/>
				</svg>
				<span>Has attachments</span>
				<a href="/messages/{message.id}" class="text-accent-blue hover:underline">
					View in full message
				</a>
			</div>
		</div>
	{/if}
</article>

<style>
	/* Limit message body height for long emails */
	.message-body {
		max-height: 400px;
		overflow-y: auto;
	}

	.message-body :global(img) {
		max-width: 100%;
		height: auto;
	}

	.message-body :global(blockquote) {
		border-left: 3px solid var(--color-bg-tertiary);
		padding-left: 1rem;
		margin-left: 0;
		color: var(--color-text-muted);
	}
</style>
