<script lang="ts">
	/**
	 * InlineReply.svelte - Quick reply input at bottom of thread
	 *
	 * Features:
	 * - "Reply" and "Reply All" options
	 * - Opens native compose modal (not system mail app)
	 * - Expandable quick reply for short responses
	 */

	import type { ClassifiedMessage } from '$lib/types/api';
	import { composeStore } from '$lib/stores';

	export let message: ClassifiedMessage;
	export const replyAll = false;

	let isExpanded = false;
	let replyText = '';

	function handleReply() {
		composeStore.reply(message);
	}

	function handleReplyAll() {
		composeStore.replyAll(message);
	}

	function handleExpand() {
		isExpanded = !isExpanded;
	}

	// Quick reply with pre-filled text
	function handleQuickSend() {
		if (!replyText.trim()) return;
		// Open compose with the quick reply text pre-filled
		// The compose modal will handle the actual sending
		composeStore.reply(message);
		// TODO: Pass the replyText to the compose modal
		isExpanded = false;
		replyText = '';
	}

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
			e.preventDefault();
			handleQuickSend();
		}
	}

	$: hasMultipleRecipients =
		(message.toRecipients?.length || 0) + (message.ccRecipients?.length || 0) > 1;
</script>

<div
	class="inline-reply p-3 rounded-lg border
	       border-bg-tertiary dark:border-dark-border
	       bg-bg-secondary dark:bg-dark-surface-secondary"
>
	{#if !isExpanded}
		<!-- Collapsed state: just buttons -->
		<div class="flex items-center gap-2">
			<button
				type="button"
				class="inline-flex items-center gap-2 px-3 py-2 rounded-md
				       bg-accent-blue text-white text-sm font-medium
				       hover:bg-accent-blue/90 transition-colors
				       focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2"
				on:click={handleReply}
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6"
					/>
				</svg>
				Reply
			</button>

			{#if hasMultipleRecipients}
				<button
					type="button"
					class="inline-flex items-center gap-2 px-3 py-2 rounded-md
					       bg-bg-tertiary dark:bg-dark-surface-tertiary
					       text-text-secondary dark:text-dark-text-secondary text-sm font-medium
					       hover:bg-bg-secondary dark:hover:bg-dark-border transition-colors
					       focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2"
					on:click={handleReplyAll}
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6"
						/>
					</svg>
					Reply All
				</button>
			{/if}

			<button
				type="button"
				class="ml-auto text-xs text-text-muted dark:text-dark-text-muted
				       hover:text-text-secondary dark:hover:text-dark-text-secondary transition-colors"
				on:click={handleExpand}
			>
				Write quick note...
			</button>
		</div>
	{:else}
		<!-- Expanded state: textarea + buttons -->
		<div class="space-y-3">
			<div class="flex items-center justify-between">
				<span class="text-sm text-text-muted dark:text-dark-text-muted">
					To: {message.from?.emailAddress?.address || 'Unknown'}
				</span>
				<button
					type="button"
					class="text-text-muted dark:text-dark-text-muted hover:text-text-secondary
					       dark:hover:text-dark-text-secondary transition-colors"
					on:click={handleExpand}
					aria-label="Collapse"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 18L18 6M6 6l12 12"
						/>
					</svg>
				</button>
			</div>

			<textarea
				bind:value={replyText}
				on:keydown={handleKeydown}
				placeholder="Write a quick reply... (Ctrl+Enter to open full compose)"
				class="w-full px-3 py-2 rounded-md border border-bg-tertiary dark:border-dark-border
				       bg-white dark:bg-dark-surface
				       text-text-primary dark:text-dark-text-primary text-sm
				       placeholder:text-text-muted dark:placeholder:text-dark-text-muted
				       focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent
				       resize-none"
				rows="3"
			/>

			<div class="flex items-center gap-2">
				<button
					type="button"
					class="inline-flex items-center gap-2 px-3 py-2 rounded-md
					       bg-accent-blue text-white text-sm font-medium
					       hover:bg-accent-blue/90 transition-colors
					       focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2"
					on:click={handleReply}
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
						/>
					</svg>
					Open Compose
				</button>

				{#if hasMultipleRecipients}
					<button
						type="button"
						class="inline-flex items-center gap-2 px-3 py-2 rounded-md
						       bg-bg-tertiary dark:bg-dark-surface-tertiary
						       text-text-secondary dark:text-dark-text-secondary text-sm font-medium
						       hover:bg-bg-secondary dark:hover:bg-dark-border transition-colors
						       focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2"
						on:click={handleReplyAll}
					>
						Reply All
					</button>
				{/if}

				<span class="ml-auto text-xs text-text-muted dark:text-dark-text-muted">
					Opens full composer
				</span>
			</div>
		</div>
	{/if}
</div>
