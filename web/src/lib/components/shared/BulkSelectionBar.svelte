<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, fly } from 'svelte/transition';

	/** Number of items currently selected */
	export let selectedCount = 0;
	/** Total number of items available */
	export let totalCount = 0;
	/** Whether bulk operation is in progress */
	export let isProcessing = false;
	/** Position: 'bottom' (floating) or 'inline' */
	export let position: 'bottom' | 'inline' = 'bottom';
	/** Custom background color class */
	export let bgClass = 'bg-accent-blue';

	const dispatch = createEventDispatcher<{
		selectAllOnPage: void;
		selectAllTotal: void;
		clearSelection: void;
	}>();

	$: showBar = selectedCount > 0;
	$: allOnPageSelected = selectedCount === totalCount && totalCount > 0;
</script>

{#if showBar}
	{#if position === 'bottom'}
		<!-- Floating bottom bar -->
		<div
			class="fixed bottom-20 md:bottom-8 left-1/2 -translate-x-1/2 z-50 max-w-[95vw]"
			in:fly={{ y: 20, duration: 200 }}
			out:fade={{ duration: 150 }}
		>
			<div
				class="{bgClass} text-white rounded-xl shadow-hard px-4 py-3 flex items-center gap-3 md:gap-4 flex-wrap md:flex-nowrap"
			>
				<!-- Selection count -->
				<div class="flex items-center gap-2 shrink-0">
					<span class="text-lg md:text-2xl">☑</span>
					<span class="font-semibold text-sm md:text-base">
						{selectedCount} selected
					</span>
				</div>

				<!-- Select all / page controls -->
				<div class="flex items-center gap-1.5 text-xs md:text-sm">
					{#if !allOnPageSelected}
						<button
							on:click={() => dispatch('selectAllOnPage')}
							class="px-2 py-1 rounded bg-white/20 hover:bg-white/30 transition-colors whitespace-nowrap"
							disabled={isProcessing}
						>
							Select all on page
						</button>
					{:else if totalCount > 0}
						<button
							on:click={() => dispatch('selectAllTotal')}
							class="px-2 py-1 rounded bg-white/20 hover:bg-white/30 transition-colors whitespace-nowrap"
							disabled={isProcessing}
						>
							Select all {totalCount}
						</button>
					{/if}
				</div>

				<!-- Divider -->
				<div class="hidden md:block w-px h-6 bg-white/30"></div>

				<!-- Action buttons slot -->
				<div class="flex items-center gap-2 flex-wrap md:flex-nowrap">
					<slot name="actions" />
				</div>

				<!-- Divider -->
				<div class="hidden md:block w-px h-6 bg-white/30"></div>

				<!-- Clear selection -->
				<button
					on:click={() => dispatch('clearSelection')}
					class="flex items-center gap-1.5 text-white/70 hover:text-white transition-colors shrink-0"
					disabled={isProcessing}
				>
					<kbd class="text-xs font-mono bg-white/20 px-1.5 py-0.5 rounded hidden md:inline">Esc</kbd
					>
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
	{:else}
		<!-- Inline bar -->
		<div
			class="{bgClass} text-white rounded-lg px-4 py-2.5 flex items-center gap-4 flex-wrap"
			transition:fade={{ duration: 150 }}
		>
			<!-- Selection count -->
			<div class="flex items-center gap-2">
				<span class="text-lg">☑</span>
				<span class="font-medium">
					{selectedCount} selected
				</span>
			</div>

			<!-- Select all controls -->
			<div class="flex items-center gap-2 text-sm">
				{#if !allOnPageSelected}
					<button
						on:click={() => dispatch('selectAllOnPage')}
						class="underline underline-offset-2 opacity-80 hover:opacity-100 transition-opacity"
						disabled={isProcessing}
					>
						Select all {totalCount}
					</button>
				{/if}
			</div>

			<!-- Spacer -->
			<div class="flex-1"></div>

			<!-- Action buttons slot -->
			<div class="flex items-center gap-2">
				<slot name="actions" />
			</div>

			<!-- Clear selection -->
			<button
				on:click={() => dispatch('clearSelection')}
				class="p-1 rounded hover:bg-white/20 transition-colors"
				title="Clear selection (Esc)"
				disabled={isProcessing}
			>
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M6 18L18 6M6 6l12 12"
					/>
				</svg>
			</button>
		</div>
	{/if}
{/if}
