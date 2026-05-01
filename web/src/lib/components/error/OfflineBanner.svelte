<!--
  OfflineBanner.svelte - Persistent offline notification banner
  Shows at top of page when user loses internet connection
-->
<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { fly } from 'svelte/transition';
	import { isOnline, onOnlineChange } from '$lib/errors/handler';

	/** Show sync message */
	export let showSyncMessage: boolean = true;

	/** Custom offline message */
	export let offlineMessage: string = "You're offline";

	/** Custom sync message */
	export let syncMessage: string = 'Changes will sync when reconnected';

	/** Position: top or bottom */
	export let position: 'top' | 'bottom' = 'top';

	let online = true; // Assume online initially
	let wasOffline = false;
	let showReconnected = false;
	let reconnectedTimer: ReturnType<typeof setTimeout> | null = null;
	let unsubscribe: (() => void) | null = null;

	onMount(() => {
		online = isOnline();
		wasOffline = !online;

		unsubscribe = onOnlineChange((isNowOnline) => {
			const wasJustOffline = !online;
			online = isNowOnline;

			if (isNowOnline && wasJustOffline) {
				// Just came back online - show reconnected message briefly
				showReconnected = true;
				wasOffline = false;

				// Hide reconnected message after 3 seconds
				if (reconnectedTimer) clearTimeout(reconnectedTimer);
				reconnectedTimer = setTimeout(() => {
					showReconnected = false;
				}, 3000);
			} else if (!isNowOnline) {
				wasOffline = true;
				showReconnected = false;
			}
		});
	});

	onDestroy(() => {
		if (unsubscribe) unsubscribe();
		if (reconnectedTimer) clearTimeout(reconnectedTimer);
	});

	$: positionClass = position === 'top' ? 'top-0' : 'bottom-0';
	$: transitionY = position === 'top' ? -100 : 100;
</script>

{#if !online}
	<!-- Offline Banner -->
	<div
		class="fixed {positionClass} left-0 right-0 z-50"
		transition:fly={{ y: transitionY, duration: 300 }}
		role="alert"
		aria-live="assertive"
	>
		<div class="bg-orange-500 text-white px-4 py-2 shadow-lg">
			<div class="max-w-7xl mx-auto flex items-center justify-center gap-3">
				<!-- Offline icon -->
				<svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M18.364 5.636a9 9 0 010 12.728m0 0l-2.829-2.829m2.829 2.829L21 21M15.536 8.464a5 5 0 010 7.072m0 0l-2.829-2.829m-4.243 2.829a4.978 4.978 0 01-1.414-2.83m-1.414 5.658a9 9 0 01-2.167-9.238m7.824 2.167a1 1 0 111.414 1.414m-1.414-1.414L3 3m8.293 8.293l1.414 1.414"
					/>
				</svg>

				<!-- Message -->
				<span class="font-medium">{offlineMessage}</span>

				{#if showSyncMessage}
					<span class="text-orange-100">•</span>
					<span class="text-orange-100 text-sm">{syncMessage}</span>
				{/if}

				<!-- Pulsing indicator -->
				<div class="w-2 h-2 bg-orange-300 rounded-full animate-pulse" aria-hidden="true" />
			</div>
		</div>
	</div>
{:else if showReconnected}
	<!-- Reconnected Banner -->
	<div
		class="fixed {positionClass} left-0 right-0 z-50"
		transition:fly={{ y: transitionY, duration: 300 }}
		role="status"
		aria-live="polite"
	>
		<div class="bg-green-500 text-white px-4 py-2 shadow-lg">
			<div class="max-w-7xl mx-auto flex items-center justify-center gap-3">
				<!-- Online icon -->
				<svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M8.111 16.404a5.5 5.5 0 017.778 0M12 20h.01m-7.08-7.071c3.904-3.905 10.236-3.905 14.14 0M1.394 9.393c5.857-5.857 15.355-5.857 21.213 0"
					/>
				</svg>

				<!-- Message -->
				<span class="font-medium">You're back online!</span>
				<span class="text-green-100 text-sm">Syncing changes...</span>

				<!-- Checkmark -->
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M5 13l4 4L19 7"
					/>
				</svg>
			</div>
		</div>
	</div>
{/if}

<!-- Spacer to prevent content from being hidden behind banner -->
{#if !online || showReconnected}
	<div class={position === 'top' ? 'pt-10' : 'pb-10'} aria-hidden="true" />
{/if}
