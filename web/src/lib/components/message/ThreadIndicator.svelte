<script lang="ts">
	/**
	 * ThreadIndicator.svelte - Small indicator for email lists
	 *
	 * Shows:
	 * - Thread icon + message count
	 * - "X messages" tooltip
	 * - Compact inline display
	 */

	export let count: number;
	export let unreadCount = 0;
	export let compact = false;

	$: tooltipText = `${count} ${count === 1 ? 'message' : 'messages'} in thread${unreadCount > 0 ? ` (${unreadCount} unread)` : ''}`;
</script>

{#if count > 1}
	<span
		class="thread-indicator inline-flex items-center gap-1
		       {compact
			? 'text-[10px]'
			: 'text-xs'}
		       text-text-muted dark:text-dark-text-muted
		       {unreadCount > 0 ? 'text-accent-blue' : ''}"
		title={tooltipText}
	>
		<svg
			class="{compact ? 'w-3 h-3' : 'w-3.5 h-3.5'}"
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
		<span class="font-medium">{count}</span>
		{#if unreadCount > 0 && !compact}
			<span class="w-1.5 h-1.5 rounded-full bg-accent-blue" />
		{/if}
	</span>
{/if}
