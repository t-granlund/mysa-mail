<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, fly } from 'svelte/transition';
	import { BulkProgress } from '$lib/components/shared';

	export let selectedCount = 0;
	export let totalCount = 0;
	export let isSubmitting = false;
	/** Current progress during bulk operations */
	export let progress = 0;
	/** Whether a bulk operation is complete */
	export let complete = false;
	/** Error count during bulk operation */
	export let errorCount = 0;

	const dispatch = createEventDispatcher<{
		acceptAll: void;
		archiveAll: void;
		moveAll: void;
		clearSelection: void;
		selectAll: void;
		showConfirmModal: { action: 'accept' | 'archive' | 'move' };
	}>();

	$: showBar = selectedCount > 0;
	$: showProgress = isSubmitting || complete;
	$: allSelected = selectedCount === totalCount && totalCount > 0;
</script>

{#if showBar}
	<div
		class="fixed bottom-20 md:bottom-8 left-1/2 -translate-x-1/2 z-50 max-w-[95vw]"
		in:fly={{ y: 20, duration: 200 }}
		out:fade={{ duration: 150 }}
	>
		<div
			class="bg-accent-blue text-white rounded-xl shadow-hard px-4 py-3 flex items-center gap-3 md:gap-4 flex-wrap md:flex-nowrap"
		>
			<!-- Selection count -->
			<div class="flex items-center gap-2 shrink-0">
				<span class="text-lg md:text-2xl">☑</span>
				<span class="font-semibold text-sm md:text-base">
					{selectedCount} selected
				</span>
			</div>

			<!-- Select all option -->
			{#if !allSelected && totalCount > selectedCount}
				<button
					on:click={() => dispatch('selectAll')}
					class="text-xs md:text-sm px-2 py-1 rounded bg-white/20 hover:bg-white/30 transition-colors whitespace-nowrap"
					disabled={isSubmitting}
				>
					Select all {totalCount}
				</button>
			{/if}

			<!-- Progress indicator (when processing) -->
			{#if showProgress}
				<div class="flex-1 min-w-[120px]">
					<BulkProgress
						current={progress}
						total={selectedCount}
						{errorCount}
						{complete}
						compact={true}
						cancellable={false}
					/>
				</div>
			{:else}
				<!-- Divider -->
				<div class="hidden md:block w-px h-6 bg-white/30"></div>

				<!-- Actions -->
				<div class="flex items-center gap-2">
					<button
						on:click={() => dispatch('showConfirmModal', { action: 'accept' })}
						class="flex items-center gap-1.5 px-3 py-1.5 bg-white/20 hover:bg-white/30 rounded-lg transition-colors disabled:opacity-50"
						disabled={isSubmitting}
						title="Accept all selected (confirm first)"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M5 13l4 4L19 7"
							/>
						</svg>
						<span class="text-sm font-medium">Accept All</span>
					</button>

					<button
						on:click={() => dispatch('showConfirmModal', { action: 'archive' })}
						class="flex items-center gap-1.5 px-3 py-1.5 bg-white/20 hover:bg-white/30 rounded-lg transition-colors disabled:opacity-50"
						disabled={isSubmitting}
						title="Archive all selected"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
							/>
						</svg>
						<span class="text-sm font-medium hidden sm:inline">Archive</span>
					</button>

					<button
						on:click={() => dispatch('showConfirmModal', { action: 'move' })}
						class="flex items-center gap-1.5 px-3 py-1.5 bg-white/20 hover:bg-white/30 rounded-lg transition-colors disabled:opacity-50"
						disabled={isSubmitting}
						title="Move to bucket"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
							/>
						</svg>
						<span class="text-sm font-medium hidden sm:inline">Move</span>
					</button>
				</div>
			{/if}

			<!-- Divider -->
			<div class="hidden md:block w-px h-6 bg-white/30"></div>

			<!-- Clear selection hint -->
			<button
				on:click={() => dispatch('clearSelection')}
				class="flex items-center gap-1.5 text-white/70 hover:text-white transition-colors shrink-0"
				disabled={isSubmitting && !complete}
			>
				<kbd class="text-xs font-mono bg-white/20 px-1.5 py-0.5 rounded hidden md:inline">Esc</kbd>
				<span class="text-xs md:text-sm">clear</span>
				<svg class="w-4 h-4 md:hidden" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M6 18L18 6M6 6l12 12"
					/>
				</svg>
			</button>
		</div>
	</div>
{/if}
