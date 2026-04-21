<!--
  LoadingTimeout.svelte - Loading state with timeout awareness
  Shows "taking longer than usual" message and allows cancellation/retry
-->
<script lang="ts">
	import { onMount, onDestroy, createEventDispatcher } from 'svelte';
	import { Button, Icon } from '$lib/components/ui';

	/** Whether currently loading */
	export let loading: boolean = false;

	/** Threshold in ms before showing slow message */
	export let slowThreshold: number = 10000;

	/** Custom loading message */
	export let loadingMessage: string = 'Preparing your calm space...';

	/** Custom slow message */
	export let slowMessage: string = 'Still working on it — thanks for your patience...';

	/** Show cancel button */
	export let showCancel: boolean = true;

	/** Show retry button when slow */
	export let showRetry: boolean = true;

	const dispatch = createEventDispatcher<{
		cancel: void;
		retry: void;
	}>();

	let isSlow = false;
	let slowTimer: ReturnType<typeof setTimeout> | null = null;
	let elapsedSeconds = 0;
	let elapsedTimer: ReturnType<typeof setInterval> | null = null;

	function startTimers() {
		// Reset state
		isSlow = false;
		elapsedSeconds = 0;

		// Clear any existing timers
		clearTimers();

		// Start slow detection timer
		slowTimer = setTimeout(() => {
			isSlow = true;
		}, slowThreshold);

		// Start elapsed time counter
		elapsedTimer = setInterval(() => {
			elapsedSeconds++;
		}, 1000);
	}

	function clearTimers() {
		if (slowTimer) {
			clearTimeout(slowTimer);
			slowTimer = null;
		}
		if (elapsedTimer) {
			clearInterval(elapsedTimer);
			elapsedTimer = null;
		}
	}

	function handleCancel() {
		dispatch('cancel');
	}

	function handleRetry() {
		dispatch('retry');
	}

	// Watch loading state
	$: if (loading) {
		startTimers();
	} else {
		clearTimers();
		isSlow = false;
	}

	onDestroy(() => {
		clearTimers();
	});

	// Format elapsed time
	$: elapsedDisplay = elapsedSeconds < 60
		? `${elapsedSeconds}s`
		: `${Math.floor(elapsedSeconds / 60)}m ${elapsedSeconds % 60}s`;
</script>

{#if loading}
	<div class="flex flex-col items-center justify-center p-8" role="status" aria-live="polite">
		<!-- Spinner -->
		<div class="relative mb-4">
			<svg
				class="w-12 h-12 animate-spin text-primary-500"
				viewBox="0 0 24 24"
				fill="none"
			>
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

			{#if isSlow}
				<!-- Warning indicator -->
				<div class="absolute -top-1 -right-1 w-4 h-4 bg-yellow-500 rounded-full flex items-center justify-center text-white text-xs font-bold">
					!
				</div>
			{/if}
		</div>

		<!-- Message -->
		<p class="text-text-secondary dark:text-dark-text-secondary font-medium mb-1">
			{isSlow ? slowMessage : loadingMessage}
		</p>

		<!-- Elapsed time (show after a few seconds) -->
		{#if elapsedSeconds > 3}
			<p class="text-sm text-text-muted mb-4">
				Elapsed: {elapsedDisplay}
			</p>
		{:else}
			<p class="text-sm text-text-muted mb-4">&nbsp;</p>
		{/if}

		<!-- Actions when slow -->
		{#if isSlow}
			<div class="flex gap-3">
				{#if showRetry}
					<Button variant="primary" size="sm" on:click={handleRetry}>
						<Icon name="RotateCw" size={14} class="inline-block mr-1" /> Retry
					</Button>
				{/if}
				{#if showCancel}
					<Button variant="ghost" size="sm" on:click={handleCancel}>
						✕ Cancel
					</Button>
				{/if}
			</div>
		{:else if showCancel}
			<Button variant="ghost" size="sm" on:click={handleCancel}>
				✕ Cancel
			</Button>
		{/if}

		<!-- Helpful tip when slow -->
		{#if isSlow}
			<p class="text-xs text-sage-500 mt-4 max-w-xs text-center">
				<Icon name="Lightbulb" size={14} class="inline-block mr-1" /> 🌿 Take a breath. The server is doing its best. You can retry or wait peacefully.
			</p>
		{/if}
	</div>
{:else}
	<slot />
{/if}
