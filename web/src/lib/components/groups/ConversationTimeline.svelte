<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { Icon } from '$lib/components/ui';
	import MessageBubble from './MessageBubble.svelte';
	import type { ClassifiedMessage } from '$lib/types/api';

	export let messages: ClassifiedMessage[] = [];
	export let currentMessageId: string | null = null;
	export let isLoading = false;
	export let scrollToNewest = true;

	let containerRef: HTMLElement;
	let showQuotedContent = false;

	// Sort messages chronologically (oldest first for timeline)
	$: sortedMessages = [...messages].sort(
		(a, b) => new Date(a.receivedDateTime).getTime() - new Date(b.receivedDateTime).getTime()
	);

	// Group messages by date
	$: groupedByDate = sortedMessages.reduce(
		(acc, msg) => {
			const date = new Date(msg.receivedDateTime).toLocaleDateString('en-US', {
				weekday: 'long',
				year: 'numeric',
				month: 'long',
				day: 'numeric'
			});
			if (!acc[date]) acc[date] = [];
			acc[date].push(msg);
			return acc;
		},
		{} as Record<string, ClassifiedMessage[]>
	);

	$: dateGroups = Object.entries(groupedByDate);

	onMount(async () => {
		if (scrollToNewest && containerRef) {
			await tick();
			containerRef.scrollTop = containerRef.scrollHeight;
		}
	});

	async function scrollToMessage(messageId: string) {
		await tick();
		const element = document.getElementById(`message-${messageId}`);
		if (element) {
			element.scrollIntoView({ behavior: 'smooth', block: 'center' });
		}
	}

	function scrollToTop() {
		if (containerRef) {
			containerRef.scrollTo({ top: 0, behavior: 'smooth' });
		}
	}

	function scrollToBottom() {
		if (containerRef) {
			containerRef.scrollTo({ top: containerRef.scrollHeight, behavior: 'smooth' });
		}
	}
</script>

<div class="flex flex-col h-full">
	<!-- Timeline header -->
	<header class="flex items-center justify-between pb-4 border-b border-bg-tertiary mb-4">
		<div class="flex items-center gap-2">
			<svg
				class="w-5 h-5 text-text-muted"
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
			<h2 class="font-semibold text-text-primary">Conversation Timeline</h2>
			<span class="text-sm text-text-muted">
				({messages.length} message{messages.length !== 1 ? 's' : ''})
			</span>
		</div>

		<div class="flex items-center gap-2">
			<!-- Toggle quoted content -->
			<label class="flex items-center gap-2 text-sm text-text-secondary cursor-pointer">
				<input
					type="checkbox"
					bind:checked={showQuotedContent}
					class="w-4 h-4 rounded border-bg-tertiary text-accent-blue focus:ring-accent-blue"
				/>
				Show quoted content
			</label>

			<!-- Navigation buttons -->
			<div class="flex items-center gap-1 border-l border-bg-tertiary pl-2 ml-2">
				<button
					on:click={scrollToTop}
					class="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-secondary transition-colors"
					title="Scroll to oldest"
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
							d="M5 15l7-7 7 7"
						/>
					</svg>
					<span class="sr-only">Scroll to oldest</span>
				</button>
				<button
					on:click={scrollToBottom}
					class="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-secondary transition-colors"
					title="Scroll to newest"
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
							d="M19 9l-7 7-7-7"
						/>
					</svg>
					<span class="sr-only">Scroll to newest</span>
				</button>
			</div>
		</div>
	</header>

	<!-- Timeline content -->
	{#if isLoading}
		<div class="flex-1 flex items-center justify-center">
			<div class="flex items-center gap-2 text-text-muted">
				<svg class="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24" aria-hidden="true">
					<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"
					></circle>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					></path>
				</svg>
				<span>Loading conversation...</span>
			</div>
		</div>
	{:else if messages.length === 0}
		<div class="flex-1 flex items-center justify-center">
			<div class="text-center">
				<Icon name="MessageCircle" size={48} class="text-ink-muted mb-4 mx-auto" />
				<p class="text-text-muted">No messages in this conversation yet</p>
			</div>
		</div>
	{:else}
		<div
			bind:this={containerRef}
			class="flex-1 overflow-y-auto space-y-6 pr-2 scroll-smooth"
			role="log"
			aria-label="Conversation timeline"
		>
			{#each dateGroups as [date, dayMessages] (date)}
				<div class="relative">
					<!-- Date header -->
					<div class="sticky top-0 z-10 flex items-center gap-3 py-2 bg-bg-primary">
						<div class="flex-1 h-px bg-bg-tertiary"></div>
						<span
							class="text-xs font-medium text-text-muted px-2 py-1 bg-bg-secondary rounded-full"
						>
							{date}
						</span>
						<div class="flex-1 h-px bg-bg-tertiary"></div>
					</div>

					<!-- Messages for this date -->
					<div class="space-y-4 mt-2">
						{#each dayMessages as message (message.id)}
							<div id="message-{message.id}" class="timeline-message">
								<MessageBubble {message} isCurrentMessage={message.id === currentMessageId} />
							</div>
						{/each}
					</div>
				</div>
			{/each}

			<!-- End of conversation marker -->
			<div class="text-center py-4 text-text-muted text-sm">
				<span>End of conversation</span>
			</div>
		</div>
	{/if}
</div>

<style>
	/* Subtle timeline connector for visual continuity */
	.timeline-message {
		position: relative;
	}

	/* Custom scrollbar styling */
	.overflow-y-auto::-webkit-scrollbar {
		width: 6px;
	}

	.overflow-y-auto::-webkit-scrollbar-track {
		background: transparent;
	}

	.overflow-y-auto::-webkit-scrollbar-thumb {
		background: var(--color-bg-tertiary);
		border-radius: 3px;
	}

	.overflow-y-auto::-webkit-scrollbar-thumb:hover {
		background: var(--color-text-muted);
	}
</style>
