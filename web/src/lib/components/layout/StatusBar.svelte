<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { totalUnread, briefLoading } from '$lib/stores';

	export let showSyncStatus = true;

	let lastSyncTime: Date | null = null;
	let isOnline = true;
	let isSyncing = false;
	let syncInterval: ReturnType<typeof setInterval>;

	$: isSyncing = $briefLoading;
	$: formattedSyncTime = lastSyncTime ? formatRelativeTime(lastSyncTime) : 'Never';

	function formatRelativeTime(date: Date): string {
		const now = new Date();
		const diffMs = now.getTime() - date.getTime();
		const diffMins = Math.floor(diffMs / (1000 * 60));

		if (diffMins < 1) return 'Just now';
		if (diffMins < 60) return `${diffMins}m ago`;
		return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
	}

	function handleOnline() {
		isOnline = true;
	}

	function handleOffline() {
		isOnline = false;
	}

	onMount(() => {
		isOnline = navigator.onLine;
		window.addEventListener('online', handleOnline);
		window.addEventListener('offline', handleOffline);

		// Update "X ago" display every minute
		syncInterval = setInterval(() => {
			lastSyncTime = lastSyncTime; // Trigger reactivity
		}, 60000);

		// Set initial sync time
		lastSyncTime = new Date();
	});

	onDestroy(() => {
		window.removeEventListener('online', handleOnline);
		window.removeEventListener('offline', handleOffline);
		clearInterval(syncInterval);
	});
</script>

<footer
	class="flex items-center justify-between h-8 px-4 bg-bg-secondary dark:bg-dark-surface-secondary border-t border-bg-tertiary dark:border-dark-border text-xs text-text-muted dark:text-dark-text-muted"
>
	<!-- Left: Connection Status -->
	<div class="flex items-center gap-4">
		{#if showSyncStatus}
			<div class="flex items-center gap-1.5">
				{#if !isOnline}
					<span class="w-2 h-2 rounded-full bg-accent-red"></span>
					<span>Offline</span>
				{:else if isSyncing}
					<svg class="w-3 h-3 animate-spin text-accent-blue" fill="none" viewBox="0 0 24 24">
						<circle
							class="opacity-25"
							cx="12"
							cy="12"
							r="10"
							stroke="currentColor"
							stroke-width="4"
						/>
						<path
							class="opacity-75"
							fill="currentColor"
							d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
						/>
					</svg>
					<span>Syncing...</span>
				{:else}
					<span class="w-2 h-2 rounded-full bg-accent-green"></span>
					<span>Connected</span>
				{/if}
			</div>

			<div class="hidden sm:block">
				Last sync: {formattedSyncTime}
			</div>
		{/if}
	</div>

	<!-- Right: Quick Stats -->
	<div class="flex items-center gap-4">
		{#if $totalUnread > 0}
			<span>{$totalUnread} unread</span>
		{/if}
		<span class="hidden sm:block">⌘K for commands</span>
	</div>
</footer>
