<script lang="ts">
	/**
	 * ThreadView.svelte - Enhanced thread/conversation viewing
	 *
	 * Features:
	 * - Improved thread timeline with visual connector lines
	 * - Expand/collapse individual messages
	 * - "Expand all" / "Collapse all" buttons
	 * - Current message highlighted
	 * - Jump to newest/oldest buttons
	 * - Keyboard shortcuts (e/c/E/C)
	 * - Lazy loading with skeleton states
	 * - Smooth scroll to current message
	 */

	import { onMount, onDestroy, tick } from 'svelte';
	import { fly } from 'svelte/transition';
	import type { ClassifiedMessage } from '$lib/types/api';
	import ThreadMessage from './ThreadMessage.svelte';
	import ThreadNav from './ThreadNav.svelte';
	import ThreadSummary from './ThreadSummary.svelte';
	import InlineReply from './InlineReply.svelte';

	export let messages: ClassifiedMessage[] = [];
	export let currentMessageId: string;
	export let showSummary = true;
	export let showInlineReply = true;
	export let isLoading = false;
	export let enableKeyboardShortcuts = true;

	// Track expanded messages - current one is always expanded by default
	let expandedIds = new Set<string>([currentMessageId]);
	let threadContainer: HTMLElement;
	let focusedIndex = 0;

	// Sort messages by date (oldest first for thread view)
	$: sortedMessages = [...messages].sort(
		(a, b) => new Date(a.receivedDateTime).getTime() - new Date(b.receivedDateTime).getTime()
	);

	// Get current message index
	$: currentIndex = sortedMessages.findIndex((m) => m.id === currentMessageId);

	// Sync focusedIndex with currentIndex on mount
	$: if (currentIndex >= 0) focusedIndex = currentIndex;

	// Get latest message for inline reply
	$: latestMessage = sortedMessages[sortedMessages.length - 1];

	function toggleExpand(id: string) {
		if (expandedIds.has(id)) {
			expandedIds.delete(id);
		} else {
			expandedIds.add(id);
		}
		expandedIds = new Set(expandedIds);
	}

	function expandAll() {
		expandedIds = new Set(messages.map((m) => m.id));
	}

	function collapseAll() {
		expandedIds = new Set([currentMessageId]);
	}

	function expandCurrent() {
		const msg = sortedMessages[focusedIndex];
		if (msg && !expandedIds.has(msg.id)) {
			expandedIds.add(msg.id);
			expandedIds = new Set(expandedIds);
		}
	}

	function collapseCurrent() {
		const msg = sortedMessages[focusedIndex];
		if (msg && expandedIds.has(msg.id)) {
			expandedIds.delete(msg.id);
			expandedIds = new Set(expandedIds);
		}
	}

	function scrollToMessage(index: number) {
		const messageEl = threadContainer?.querySelector(`[data-index="${index}"]`);
		if (messageEl) {
			messageEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
		}
	}

	function handleToggle(e: CustomEvent<{ id: string; expanded: boolean }>) {
		toggleExpand(e.detail.id);
	}

	function handleNavigation(
		e: CustomEvent<{ direction: 'prev' | 'next' | 'first' | 'last'; index: number }>
	) {
		focusedIndex = e.detail.index;
		scrollToMessage(focusedIndex);
	}

	function handleKeydown(e: KeyboardEvent) {
		if (!enableKeyboardShortcuts) return;

		// Don't capture if typing in an input
		const target = e.target as HTMLElement;
		if (
			target.tagName === 'INPUT' ||
			target.tagName === 'TEXTAREA' ||
			target.isContentEditable
		) {
			return;
		}

		switch (e.key) {
			case 'e':
				if (!e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) {
					e.preventDefault();
					expandCurrent();
				}
				break;
			case 'c':
				if (!e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) {
					e.preventDefault();
					collapseCurrent();
				}
				break;
			case 'E':
				if (e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) {
					e.preventDefault();
					expandAll();
				}
				break;
			case 'C':
				if (e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) {
					e.preventDefault();
					collapseAll();
				}
				break;
		}
	}

	// Scroll to current message on mount
	onMount(async () => {
		if (enableKeyboardShortcuts) {
			window.addEventListener('keydown', handleKeydown);
		}

		await tick();

		// Small delay to ensure layout is complete
		setTimeout(() => {
			if (currentIndex >= 0) {
				scrollToMessage(currentIndex);
			}
		}, 100);
	});

	onDestroy(() => {
		window.removeEventListener('keydown', handleKeydown);
	});
</script>

<section class="thread-view space-y-4" aria-labelledby="thread-heading" bind:this={threadContainer}>
	<!-- Thread Header -->
	<div class="flex items-center justify-between gap-4 flex-wrap">
		<h3
			id="thread-heading"
			class="text-sm font-medium text-text-primary dark:text-dark-text-primary flex items-center gap-2"
		>
			<svg
				class="w-4 h-4 text-text-muted dark:text-dark-text-muted"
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
			Conversation
			<span class="text-text-muted dark:text-dark-text-muted font-normal">
				({messages.length} {messages.length === 1 ? 'message' : 'messages'})
			</span>
		</h3>

		<div class="flex items-center gap-2">
			<!-- Expand/Collapse controls -->
			<div class="flex gap-1 text-xs">
				<button
					type="button"
					class="px-2 py-1 rounded text-text-muted dark:text-dark-text-muted
					       hover:text-text-primary dark:hover:text-dark-text-primary
					       hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary
					       transition-colors"
					title="Expand all (Shift+E)"
					on:click={expandAll}
				>
					Expand all
				</button>
				<span class="text-text-muted dark:text-dark-text-muted">·</span>
				<button
					type="button"
					class="px-2 py-1 rounded text-text-muted dark:text-dark-text-muted
					       hover:text-text-primary dark:hover:text-dark-text-primary
					       hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary
					       transition-colors"
					title="Collapse all (Shift+C)"
					on:click={collapseAll}
				>
					Collapse all
				</button>
			</div>
		</div>
	</div>

	<!-- Thread Navigation -->
	{#if sortedMessages.length > 1}
		<ThreadNav
			currentIndex={focusedIndex}
			totalMessages={sortedMessages.length}
			enableKeyboard={enableKeyboardShortcuts}
			on:navigate={handleNavigation}
		/>
	{/if}

	<!-- Thread Summary (collapsible) -->
	{#if showSummary && sortedMessages.length > 1}
		<ThreadSummary messages={sortedMessages} />
	{/if}

	<!-- Loading skeleton -->
	{#if isLoading}
		<div class="space-y-3">
			{#each Array(3) as _, i}
				<div
					class="rounded-lg border border-bg-tertiary dark:border-dark-border p-4 animate-pulse"
				>
					<div class="flex items-start gap-3">
						<div class="w-9 h-9 rounded-full bg-bg-tertiary dark:bg-dark-surface-tertiary" />
						<div class="flex-1 space-y-2">
							<div
								class="h-4 bg-bg-tertiary dark:bg-dark-surface-tertiary rounded w-1/4"
							/>
							<div
								class="h-3 bg-bg-tertiary dark:bg-dark-surface-tertiary rounded w-3/4"
							/>
						</div>
					</div>
				</div>
			{/each}
		</div>
	{:else}
		<!-- Thread Messages with Timeline -->
		<div class="relative" role="list">
			<!-- Vertical connector line -->
			{#if sortedMessages.length > 1}
				<div
					class="absolute left-[18px] top-0 bottom-0 w-0.5
					       bg-gradient-to-b from-bg-tertiary via-accent-blue/30 to-bg-tertiary
					       dark:from-dark-surface-tertiary dark:via-accent-blue/30 dark:to-dark-surface-tertiary"
					aria-hidden="true"
				/>
			{/if}

			<div class="space-y-3 relative">
				{#each sortedMessages as message, index (message.id)}
					{@const isExpanded = expandedIds.has(message.id)}
					{@const isCurrent = message.id === currentMessageId}
					{@const isFocused = index === focusedIndex}

					<div
						class="relative
						       {isFocused && !isCurrent ? 'ring-2 ring-accent-blue/30 rounded-lg' : ''}"
						role="listitem"
						in:fly={{ y: 20, duration: 200, delay: index * 50 }}
					>
						<!-- Timeline dot -->
						{#if sortedMessages.length > 1}
							<div
								class="absolute left-[14px] top-[18px] w-2.5 h-2.5 rounded-full z-10
								       {isCurrent
									? 'bg-accent-blue ring-2 ring-accent-blue/30'
									: 'bg-bg-tertiary dark:bg-dark-surface-tertiary border-2 border-bg-secondary dark:border-dark-surface-secondary'}"
								aria-hidden="true"
							/>
						{/if}

						<div class="{sortedMessages.length > 1 ? 'ml-10' : ''}">
							<ThreadMessage
								{message}
								{isExpanded}
								{isCurrent}
								{index}
								on:toggle={handleToggle}
							/>
						</div>
					</div>
				{/each}
			</div>
		</div>
	{/if}

	<!-- Inline Reply -->
	{#if showInlineReply && latestMessage && !isLoading}
		<div class="{sortedMessages.length > 1 ? 'ml-10' : ''}">
			<InlineReply message={latestMessage} />
		</div>
	{/if}

	<!-- Keyboard Shortcuts Hint -->
	{#if enableKeyboardShortcuts && sortedMessages.length > 1}
		<div
			class="flex items-center justify-center gap-4 pt-2 text-xs text-text-muted dark:text-dark-text-muted"
		>
			<span class="flex items-center gap-1">
				<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono"
					>n</kbd
				>
				<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono"
					>p</kbd
				>
				nav
			</span>
			<span class="flex items-center gap-1">
				<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono"
					>e</kbd
				>
				<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono"
					>c</kbd
				>
				expand/collapse
			</span>
			<span class="flex items-center gap-1">
				<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono"
					>E</kbd
				>
				<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono"
					>C</kbd
				>
				all
			</span>
		</div>
	{/if}
</section>
