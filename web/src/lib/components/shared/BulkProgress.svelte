<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade } from 'svelte/transition';
	import { tweened } from 'svelte/motion';
	import { cubicOut } from 'svelte/easing';

	/** Current progress (0 to total) */
	export let current = 0;
	/** Total items to process */
	export let total = 0;
	/** Number of errors encountered */
	export let errorCount = 0;
	/** Whether operation can be cancelled */
	export let cancellable = true;
	/** Whether operation is complete */
	export let complete = false;
	/** Custom label for the operation */
	export let label = 'Processing';
	/** Show as compact inline version */
	export let compact = false;

	const dispatch = createEventDispatcher<{
		cancel: void;
	}>();

	// Smooth progress animation
	const progress = tweened(0, {
		duration: 300,
		easing: cubicOut
	});

	$: percentage = total > 0 ? (current / total) * 100 : 0;
	$: $progress = percentage;
	$: statusText = complete
		? errorCount > 0
			? `Completed with ${errorCount} error${errorCount !== 1 ? 's' : ''}`
			: 'Complete!'
		: `${current} of ${total}`;
</script>

{#if total > 0}
	{#if compact}
		<!-- Compact inline version -->
		<div class="flex items-center gap-3" transition:fade={{ duration: 150 }}>
			<!-- Mini progress bar -->
			<div
				class="flex-1 h-1.5 bg-bg-tertiary dark:bg-dark-surface-tertiary rounded-full overflow-hidden min-w-[80px]"
			>
				<div
					class="h-full rounded-full transition-all duration-300
						   {complete && errorCount === 0 ? 'bg-accent-green' : ''}
						   {complete && errorCount > 0 ? 'bg-accent-orange' : ''}
						   {!complete ? 'bg-accent-blue' : ''}"
					style="width: {$progress}%"
				></div>
			</div>

			<!-- Status -->
			<span class="text-xs text-text-secondary dark:text-dark-text-secondary whitespace-nowrap">
				{statusText}
			</span>

			<!-- Cancel button -->
			{#if cancellable && !complete}
				<button
					on:click={() => dispatch('cancel')}
					class="p-0.5 rounded text-text-muted dark:text-dark-text-muted hover:text-accent-red transition-colors"
					title="Cancel operation"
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
			{/if}
		</div>
	{:else}
		<!-- Full version -->
		<div class="space-y-2" transition:fade={{ duration: 150 }}>
			<!-- Header with label and counter -->
			<div class="flex items-center justify-between">
				<div class="flex items-center gap-2">
					{#if !complete}
						<svg class="w-4 h-4 text-accent-blue animate-spin" fill="none" viewBox="0 0 24 24">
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
					{:else if errorCount === 0}
						<svg
							class="w-4 h-4 text-accent-green"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M5 13l4 4L19 7"
							/>
						</svg>
					{:else}
						<svg
							class="w-4 h-4 text-accent-orange"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
							/>
						</svg>
					{/if}

					<span class="text-sm font-medium text-text-primary dark:text-dark-text-primary">
						{label}
					</span>
				</div>

				<div class="flex items-center gap-3">
					<span class="text-sm text-text-secondary dark:text-dark-text-secondary">
						{statusText}
					</span>

					{#if cancellable && !complete}
						<button
							on:click={() => dispatch('cancel')}
							class="px-2 py-1 text-xs rounded border border-text-muted dark:border-dark-text-muted
								   text-text-secondary dark:text-dark-text-secondary
								   hover:border-accent-red hover:text-accent-red transition-colors"
						>
							Cancel
						</button>
					{/if}
				</div>
			</div>

			<!-- Progress bar -->
			<div class="h-2 bg-bg-tertiary dark:bg-dark-surface-tertiary rounded-full overflow-hidden">
				<div
					class="h-full rounded-full transition-all duration-300
						   {complete && errorCount === 0 ? 'bg-accent-green' : ''}
						   {complete && errorCount > 0 ? 'bg-accent-orange' : ''}
						   {!complete ? 'bg-accent-blue' : ''}"
					style="width: {$progress}%"
				></div>
			</div>

			<!-- Error count (if any) -->
			{#if errorCount > 0}
				<p class="text-xs text-accent-red">
					{errorCount} item{errorCount !== 1 ? 's' : ''} failed to process
				</p>
			{/if}
		</div>
	{/if}
{/if}
