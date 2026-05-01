<!--
  RetryState.svelte - Visual display of retry progress
  Shows current retry attempt and countdown to next retry
-->
<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import type { RetryState } from '$lib/errors/types';

	/** Current retry state */
	export let state: RetryState;

	/** Compact display mode */
	export let compact: boolean = false;

	let countdown: number | null = null;
	let countdownTimer: ReturnType<typeof setInterval> | null = null;

	// Start countdown when nextRetryIn changes
	$: if (state.nextRetryIn !== null) {
		startCountdown(state.nextRetryIn);
	} else {
		stopCountdown();
	}

	function startCountdown(ms: number) {
		stopCountdown();
		countdown = Math.ceil(ms / 1000);

		countdownTimer = setInterval(() => {
			if (countdown !== null && countdown > 0) {
				countdown--;
			} else {
				stopCountdown();
			}
		}, 1000);
	}

	function stopCountdown() {
		if (countdownTimer) {
			clearInterval(countdownTimer);
			countdownTimer = null;
		}
		countdown = null;
	}

	onDestroy(() => {
		stopCountdown();
	});

	$: progress = (state.attempt / state.maxAttempts) * 100;
</script>

{#if compact}
	<!-- Compact inline retry indicator -->
	<div class="flex items-center gap-2 text-sm text-orange-600 dark:text-orange-400">
		<svg class="w-4 h-4 animate-spin" viewBox="0 0 24 24" fill="none">
			<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
			<path
				class="opacity-75"
				fill="currentColor"
				d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
			/>
		</svg>
		<span>
			Retrying ({state.attempt}/{state.maxAttempts})
			{#if countdown !== null}
				in {countdown}s
			{/if}
		</span>
	</div>
{:else}
	<!-- Full retry display -->
	<div
		class="rounded-lg border border-orange-200 dark:border-orange-800 bg-orange-50 dark:bg-orange-900/20 p-4"
	>
		<div class="flex items-start gap-3">
			<!-- Spinning retry icon -->
			<div class="flex-shrink-0">
				<svg class="w-6 h-6 text-orange-500 animate-spin" viewBox="0 0 24 24" fill="none">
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
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
					/>
				</svg>
			</div>

			<!-- Content -->
			<div class="flex-1">
				<h4 class="font-medium text-text-primary dark:text-dark-text-primary">Retrying...</h4>

				<p class="text-sm text-text-secondary dark:text-dark-text-muted mt-1">
					Attempt {state.attempt} of {state.maxAttempts}
					{#if countdown !== null}
						• Next retry in {countdown}s
					{/if}
				</p>

				<!-- Progress bar -->
				<div class="mt-3 h-1.5 bg-orange-200 dark:bg-orange-800 rounded-full overflow-hidden">
					<div
						class="h-full bg-orange-500 transition-all duration-300"
						style="width: {progress}%"
					/>
				</div>

				{#if state.lastError}
					<p class="text-xs text-text-muted mt-2">
						Last error: {state.lastError.message}
					</p>
				{/if}
			</div>
		</div>
	</div>
{/if}
