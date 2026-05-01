<script lang="ts">
	/**
	 * ThreadMessage.svelte - Single message within a thread context
	 *
	 * Features:
	 * - Compact view when collapsed (sender, date, snippet)
	 * - Full content when expanded
	 * - Smooth animations
	 * - "This message" indicator for current
	 * - Quote handling via QuotedContent
	 */

	import { createEventDispatcher } from 'svelte';
	import { slide } from 'svelte/transition';
	import type { ClassifiedMessage } from '$lib/types/api';
	import { formatRelativeTime, truncate } from '$lib/utils';
	import QuotedContent from './QuotedContent.svelte';
	import Icon from '$lib/components/ui/Icon.svelte';

	export let message: ClassifiedMessage;
	export let isExpanded = false;
	export let isCurrent = false;
	export let index = 0;

	const dispatch = createEventDispatcher<{
		toggle: { id: string; expanded: boolean };
		navigate: { id: string };
	}>();

	function getSenderInitial(): string {
		const name = message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'U';
		return name.charAt(0).toUpperCase();
	}

	function getSenderName(): string {
		return message.from?.emailAddress?.name || message.from?.emailAddress?.address || 'Unknown';
	}

	function getSenderEmail(): string {
		return message.from?.emailAddress?.address || '';
	}

	function handleToggle() {
		dispatch('toggle', { id: message.id, expanded: !isExpanded });
	}

	function handleNavigate() {
		dispatch('navigate', { id: message.id });
	}

	/**
	 * Sanitize HTML content for display
	 */
	function sanitizeHtml(html: string): string {
		html = html.replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '');
		html = html.replace(/<style\b[^<]*(?:(?!<\/style>)<[^<]*)*<\/style>/gi, '');
		html = html.replace(/\s*on\w+\s*=\s*(['"])[^'"]*\1/gi, '');
		html = html.replace(/javascript:/gi, 'blocked:');
		return html;
	}

	$: normalizedBody =
		typeof message.body === 'string'
			? { content: message.body, contentType: 'text' as const }
			: message.body;
	$: bodyContent = normalizedBody?.content || message.bodyPreview || '';
	$: contentType = normalizedBody?.contentType || 'text';
	$: safeContent = contentType === 'html' ? sanitizeHtml(bodyContent) : bodyContent;
	$: recipientCount = (message.toRecipients?.length || 0) + (message.ccRecipients?.length || 0);
</script>

<article
	class="thread-message rounded-lg border transition-all duration-200
	       {isCurrent
		? 'border-accent-blue bg-accent-blue/5 dark:bg-accent-blue/10 shadow-soft ring-1 ring-accent-blue/20'
		: 'border-bg-tertiary dark:border-dark-border bg-white dark:bg-dark-surface-secondary hover:border-bg-secondary dark:hover:border-dark-surface-tertiary'}
	       {isExpanded ? 'shadow-md' : ''}"
	data-message-id={message.id}
	data-index={index}
	aria-current={isCurrent ? 'true' : undefined}
>
	<!-- Collapsed/Header Section - Always visible -->
	<button
		type="button"
		class="w-full flex items-start gap-3 p-3 text-left focus:outline-none
		       focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-inset
		       rounded-lg"
		on:click={handleToggle}
		aria-expanded={isExpanded}
		aria-label="{getSenderName()} - {formatRelativeTime(new Date(message.receivedDateTime))}"
	>
		<!-- Avatar with connector dot -->
		<div class="relative flex-shrink-0">
			<div
				class="w-9 h-9 rounded-full flex items-center justify-center text-sm font-semibold
				       {isCurrent
					? 'bg-accent-blue text-white'
					: 'bg-bg-tertiary dark:bg-dark-surface-tertiary text-text-secondary dark:text-dark-text-secondary'}"
			>
				{getSenderInitial()}
			</div>
		</div>

		<!-- Content -->
		<div class="flex-1 min-w-0">
			<div class="flex items-center gap-2 flex-wrap">
				<span
					class="font-medium text-text-primary dark:text-dark-text-primary text-sm"
					title={getSenderEmail()}
				>
					{getSenderName()}
				</span>

				{#if recipientCount > 1}
					<span
						class="text-xs text-text-muted dark:text-dark-text-muted"
						title="To {message.toRecipients?.length || 0}, CC {message.ccRecipients?.length || 0}"
					>
						to {recipientCount} others
					</span>
				{/if}

				<span class="text-xs text-text-muted dark:text-dark-text-muted ml-auto">
					{formatRelativeTime(new Date(message.receivedDateTime))}
				</span>
			</div>

			<div class="flex items-center gap-2 mt-0.5">
				{#if isCurrent}
					<span
						class="text-xs px-1.5 py-0.5 rounded bg-accent-blue/20 text-accent-blue font-medium"
					>
						This message
					</span>
				{/if}

				{#if !message.isRead}
					<span class="w-2 h-2 rounded-full bg-accent-blue" title="Unread" />
				{/if}

				{#if message.hasAttachments}
					<span class="text-xs text-text-muted dark:text-dark-text-muted" title="Has attachments">
						<Icon name="Paperclip" size={12} />
					</span>
				{/if}

				{#if message.importance === 'high'}
					<span class="text-xs text-accent-red" title="High importance">
						<Icon name="AlertCircle" size={12} />
					</span>
				{/if}
			</div>

			<!-- Collapsed preview -->
			{#if !isExpanded}
				<p class="text-sm text-text-muted dark:text-dark-text-muted truncate mt-1">
					{truncate(message.bodyPreview || '', 120)}
				</p>
			{/if}
		</div>

		<!-- Expand indicator -->
		<div class="flex-shrink-0 pt-1">
			<svg
				class="w-4 h-4 text-text-muted dark:text-dark-text-muted transition-transform duration-200
				       {isExpanded ? 'rotate-90' : ''}"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
			</svg>
		</div>
	</button>

	<!-- Expanded Content -->
	{#if isExpanded}
		<div
			class="px-3 pb-3 border-t border-bg-tertiary dark:border-dark-border"
			transition:slide={{ duration: 200 }}
		>
			<div class="pl-12 pt-3">
				<!-- Subject line if different from thread subject -->
				{#if message.subject}
					<h4 class="text-sm font-medium text-text-primary dark:text-dark-text-primary mb-2">
						{message.subject}
					</h4>
				{/if}

				<!-- Message body with quoted content handling -->
				<div class="message-body">
					<QuotedContent content={safeContent} {contentType} />
				</div>

				<!-- Footer actions -->
				<div
					class="flex items-center gap-3 mt-4 pt-3 border-t border-bg-tertiary dark:border-dark-border"
				>
					{#if !isCurrent}
						<a
							href="/messages/{message.id}"
							class="text-sm text-accent-blue hover:underline inline-flex items-center gap-1"
							on:click={handleNavigate}
						>
							Open this message
							<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
								/>
							</svg>
						</a>
					{/if}

					<span class="text-xs text-text-muted dark:text-dark-text-muted">
						{new Date(message.receivedDateTime).toLocaleString()}
					</span>
				</div>
			</div>
		</div>
	{/if}
</article>

<style>
	.message-body :global(a) {
		color: #8fa89b;
	}

	.message-body :global(a:hover) {
		text-decoration: underline;
	}

	.message-body :global(img) {
		height: auto;
		max-width: 100%;
		border-radius: 0.25rem;
	}
</style>
