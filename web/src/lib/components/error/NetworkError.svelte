<!--
  NetworkError.svelte - Specialized display for network/connection errors
  Auto-retries when connection is restored, manual retry button
-->
<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { Button } from '$lib/components/ui';
	import { isOnline, onOnlineChange } from '$lib/errors/handler';

	/** Callback to retry the failed operation */
	export let onRetry: (() => void) | undefined = undefined;

	/** Custom message to display */
	export let message: string = 'Taking a moment to reconnect';

	/** Auto-retry when back online */
	export let autoRetry: boolean = true;

	/** Compact mode for inline display */
	export let compact: boolean = false;

	let online = isOnline();
	let retrying = false;
	let unsubscribe: (() => void) | null = null;

	onMount(() => {
		online = isOnline();

		unsubscribe = onOnlineChange((isNowOnline) => {
			online = isNowOnline;

			// Auto-retry when connection is restored
			if (isNowOnline && autoRetry && onRetry) {
				handleRetry();
			}
		});
	});

	onDestroy(() => {
		if (unsubscribe) {
			unsubscribe();
		}
	});

	async function handleRetry() {
		if (!onRetry || retrying) return;

		retrying = true;
		try {
			await onRetry();
		} finally {
			retrying = false;
		}
	}
</script>

{#if compact}
	<!-- Compact inline version -->
	<div class="flex items-center gap-2 text-orange-600 dark:text-orange-400">
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M18.364 5.636a9 9 0 010 12.728m0 0l-2.829-2.829m2.829 2.829L21 21M15.536 8.464a5 5 0 010 7.072m0 0l-2.829-2.829m-4.243 2.829a4.978 4.978 0 01-1.414-2.83m-1.414 5.658a9 9 0 01-2.167-9.238m7.824 2.167a1 1 0 111.414 1.414m-1.414-1.414L3 3m8.293 8.293l1.414 1.414"
			/>
		</svg>
		<span class="text-sm">{online ? message : 'No internet connection'}</span>
		{#if onRetry}
			<button
				type="button"
				on:click={handleRetry}
				disabled={retrying}
				class="text-sm underline hover:no-underline disabled:opacity-50"
			>
				{retrying ? 'Retrying...' : 'Retry'}
			</button>
		{/if}
	</div>
{:else}
	<!-- Full display -->
	<div
		class="rounded-lg border border-coral-200 dark:border-sage-700 bg-cream-100 dark:bg-sage-900/30 p-8"
		role="alert"
		aria-live="polite"
	>
		<div class="flex flex-col items-center text-center">
			<!-- Animated WiFi Icon -->
			<div class="relative mb-4">
				<svg
					class="w-16 h-16 text-orange-500 {!online ? 'animate-pulse' : ''}"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					{#if online}
						<!-- Server error icon -->
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2m-2-4h.01M17 16h.01"
						/>
					{:else}
						<!-- No WiFi icon -->
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M18.364 5.636a9 9 0 010 12.728m0 0l-2.829-2.829m2.829 2.829L21 21M15.536 8.464a5 5 0 010 7.072m0 0l-2.829-2.829m-4.243 2.829a4.978 4.978 0 01-1.414-2.83m-1.414 5.658a9 9 0 01-2.167-9.238m7.824 2.167a1 1 0 111.414 1.414m-1.414-1.414L3 3m8.293 8.293l1.414 1.414"
						/>
					{/if}
				</svg>

				{#if !online}
					<!-- Offline indicator -->
					<div class="absolute -top-1 -right-1 w-4 h-4 bg-red-500 rounded-full animate-pulse" />
				{/if}
			</div>

			<!-- Title -->
			<h3 class="text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-2">
				{#if !online}
					Let's get you reconnected
				{:else}
					Taking a moment to reconnect
				{/if}
			</h3>

			<!-- Message -->
			<p class="text-sage-600 dark:text-sage-400 mb-4 max-w-md">
				{#if !online}
					No worries — we'll automatically reconnect when you're back online. Take your time.
				{:else}
					{message}. These things happen sometimes — we'll keep trying.
				{/if}
			</p>

			<!-- Status indicator -->
			<div class="flex items-center gap-2 text-sm mb-4">
				<div
					class="w-2 h-2 rounded-full {online ? 'bg-coral-400' : 'bg-coral-500'}"
					aria-hidden="true"
				/>
				<span class="text-sage-500">
					{#if !online}
						Waiting for connection...
					{:else if retrying}
						Reconnecting gently...
					{:else}
						Server taking a breather
					{/if}
				</span>
			</div>

			<!-- Retry button -->
			{#if onRetry}
				<Button variant="primary" on:click={handleRetry} disabled={retrying || !online}>
					{#if retrying}
						<svg class="w-4 h-4 mr-2 animate-spin" viewBox="0 0 24 24">
							<circle
								class="opacity-25"
								cx="12"
								cy="12"
								r="10"
								stroke="currentColor"
								stroke-width="4"
								fill="none"
							/>
							<path
								class="opacity-75"
								fill="currentColor"
								d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
							/>
						</svg>
						Retrying...
					{:else}
						Try Again
					{/if}
				</Button>
			{/if}

			{#if !online && autoRetry}
				<p class="text-xs text-sage-500 mt-3">🌿 We'll quietly reconnect when you're back online</p>
			{/if}
		</div>
	</div>
{/if}
