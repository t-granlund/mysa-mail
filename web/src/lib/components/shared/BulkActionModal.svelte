<script lang="ts">
	import { createEventDispatcher, onMount } from 'svelte';
	import { fade, scale } from 'svelte/transition';
	import BulkProgress from './BulkProgress.svelte';

	/** Whether the modal is open */
	export let open = false;
	/** Action name for display */
	export let actionName = 'Process';
	/** Number of items to be affected */
	export let itemCount = 0;
	/** Preview of items (subject lines or similar) */
	export let itemPreviews: string[] = [];
	/** Whether this is a destructive action */
	export let destructive = false;
	/** Custom confirm button text */
	export let confirmText = '';
	/** Whether operation is in progress */
	export let isProcessing = false;
	/** Current progress (for progress bar) */
	export let progress = 0;
	/** Error count during processing */
	export let errorCount = 0;
	/** Whether operation is complete */
	export let complete = false;
	/** Summary message after completion */
	export let completionSummary = '';
	/** Whether undo is available */
	export let canUndo = false;

	const dispatch = createEventDispatcher<{
		close: void;
		confirm: void;
		cancel: void;
		undo: void;
	}>();

	let modalElement: HTMLDivElement;
	let previousActiveElement: HTMLElement | null = null;

	// Computed
	$: displayConfirmText =
		confirmText || `${actionName} ${itemCount} item${itemCount !== 1 ? 's' : ''}`;
	$: maxPreviews = 5;
	$: displayPreviews = itemPreviews.slice(0, maxPreviews);
	$: hiddenCount = Math.max(0, itemPreviews.length - maxPreviews);

	function close() {
		if (isProcessing && !complete) return; // Can't close while processing
		open = false;
		dispatch('close');
	}

	function handleConfirm() {
		dispatch('confirm');
	}

	function handleCancel() {
		dispatch('cancel');
	}

	function handleUndo() {
		dispatch('undo');
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape' && !isProcessing) {
			event.preventDefault();
			close();
		}

		// Focus trap
		if (event.key === 'Tab' && modalElement) {
			const focusable = modalElement.querySelectorAll<HTMLElement>(
				'button:not([disabled]), [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
			);
			const first = focusable[0];
			const last = focusable[focusable.length - 1];

			if (event.shiftKey && document.activeElement === first) {
				event.preventDefault();
				last?.focus();
			} else if (!event.shiftKey && document.activeElement === last) {
				event.preventDefault();
				first?.focus();
			}
		}
	}

	function handleBackdropClick(event: MouseEvent) {
		if (event.target === event.currentTarget && !isProcessing) {
			close();
		}
	}

	$: if (open) {
		previousActiveElement = document.activeElement as HTMLElement;
		document.body.style.overflow = 'hidden';
		setTimeout(() => {
			const focusable = modalElement?.querySelector<HTMLElement>(
				'button:not([disabled]), [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
			);
			focusable?.focus();
		}, 10);
	} else {
		document.body.style.overflow = '';
		previousActiveElement?.focus();
	}

	onMount(() => {
		return () => {
			document.body.style.overflow = '';
		};
	});
</script>

<svelte:window on:keydown={open ? handleKeydown : undefined} />

{#if open}
	<!-- Backdrop -->
	<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 dark:bg-black/70"
		transition:fade={{ duration: 150 }}
		on:click={handleBackdropClick}
		on:keydown={handleKeydown}
		role="dialog"
		aria-modal="true"
		aria-labelledby="bulk-action-title"
	>
		<!-- Modal -->
		<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
		<div
			bind:this={modalElement}
			class="bg-white dark:bg-spruce-deep-900 rounded-xl shadow-elevation-3 dark:shadow-dark-elevation-3
				   w-full max-w-md max-h-[90vh] overflow-hidden flex flex-col"
			role="document"
			transition:scale={{ duration: 150, start: 0.95 }}
			on:click|stopPropagation
			on:keydown|stopPropagation
		>
			<!-- Header -->
			<div
				class="flex items-center justify-between px-6 py-4 border-b border-paper-cream-400 dark:border-spruce-deep-600"
			>
				<div class="flex items-center gap-3">
					{#if destructive}
						<span
							class="w-10 h-10 rounded-full bg-ember-coral-100 dark:bg-ember-coral-900/30 flex items-center justify-center"
						>
							<svg
								class="w-5 h-5 text-ember-coral-600"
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
						</span>
					{:else}
						<span
							class="w-10 h-10 rounded-full bg-nordic-sage-100 dark:bg-nordic-sage-900/30 flex items-center justify-center"
						>
							<svg
								class="w-5 h-5 text-nordic-sage-600"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
							>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"
								/>
							</svg>
						</span>
					{/if}

					<div>
						<h2
							id="bulk-action-title"
							class="text-lg font-semibold {destructive
								? 'text-ember-coral-600'
								: 'text-spruce-deep dark:text-paper-cream'}"
						>
							{complete ? 'Complete' : `${actionName} Items`}
						</h2>
						<p class="text-sm text-spruce-deep-700 dark:text-spruce-deep-300">
							{complete
								? completionSummary || `${itemCount} items processed`
								: `${itemCount} item${itemCount !== 1 ? 's' : ''} selected`}
						</p>
					</div>
				</div>

				{#if !isProcessing}
					<button
						on:click={close}
						class="p-1 rounded-lg text-spruce-deep-400 dark:text-spruce-deep-400
							   hover:text-spruce-deep dark:hover:text-paper-cream
							   hover:bg-paper-cream-200 dark:hover:bg-spruce-deep-800 transition-colors"
						aria-label="Close modal"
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
				{/if}
			</div>

			<!-- Content -->
			<div class="flex-1 overflow-y-auto px-6 py-4">
				{#if isProcessing}
					<!-- Progress state -->
					<BulkProgress
						current={progress}
						total={itemCount}
						{errorCount}
						{complete}
						label={actionName}
						cancellable={!complete}
						on:cancel={handleCancel}
					/>
				{:else}
					<!-- Confirmation state -->
					{#if displayPreviews.length > 0}
						<div class="space-y-2">
							<p class="text-sm font-medium text-spruce-deep-700 dark:text-spruce-deep-300">
								Affected items:
							</p>
							<ul class="space-y-1.5">
								{#each displayPreviews as preview}
									<li class="flex items-start gap-2 text-sm text-spruce-deep dark:text-paper-cream">
										<svg
											class="w-4 h-4 mt-0.5 shrink-0 text-spruce-deep-400 dark:text-spruce-deep-400"
											fill="none"
											stroke="currentColor"
											viewBox="0 0 24 24"
										>
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												stroke-width="2"
												d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
											/>
										</svg>
										<span class="line-clamp-1">{preview}</span>
									</li>
								{/each}
							</ul>
							{#if hiddenCount > 0}
								<p class="text-xs text-spruce-deep-400 dark:text-spruce-deep-400 pl-6">
									...and {hiddenCount} more
								</p>
							{/if}
						</div>
					{/if}

					{#if destructive}
						<div
							class="mt-4 p-3 bg-red-50 dark:bg-red-900/20 rounded-lg border border-red-200 dark:border-red-800"
						>
							<p class="text-sm text-red-700 dark:text-red-300">
								⚠️ This action cannot be easily undone. Please confirm you want to proceed.
							</p>
						</div>
					{/if}

					<!-- Custom content slot -->
					<slot />
				{/if}
			</div>

			<!-- Footer -->
			<div
				class="flex items-center justify-end gap-3 px-6 py-4 border-t border-paper-cream-400 dark:border-spruce-deep-600 bg-white dark:bg-spruce-deep-800"
			>
				{#if complete}
					{#if canUndo}
						<button
							on:click={handleUndo}
							class="px-4 py-2 text-sm font-medium rounded-lg border
								   border-spruce-deep-400 dark:border-spruce-deep-500
								   text-spruce-deep-700 dark:text-spruce-deep-300
								   hover:bg-paper-cream-200 dark:hover:bg-spruce-deep-700 transition-colors"
						>
							↩ Undo All
						</button>
					{/if}
					<button
						on:click={close}
						class="px-4 py-2 text-sm font-medium rounded-lg
							   bg-nordic-sage-500 text-white hover:bg-nordic-sage-600 transition-colors"
					>
						Done
					</button>
				{:else if isProcessing}
					<button
						on:click={handleCancel}
						class="px-4 py-2 text-sm font-medium rounded-lg border
							   border-ember-coral-600 text-ember-coral-600
							   hover:bg-ember-coral-50 dark:hover:bg-ember-coral-900/20 transition-colors"
					>
						Cancel
					</button>
				{:else}
					<button
						on:click={close}
						class="px-4 py-2 text-sm font-medium rounded-lg border
							   border-paper-cream-400 dark:border-spruce-deep-600
							   text-spruce-deep-700 dark:text-spruce-deep-300
							   hover:bg-paper-cream-200 dark:hover:bg-spruce-deep-700 transition-colors"
					>
						Cancel
					</button>
					<button
						on:click={handleConfirm}
						class="px-4 py-2 text-sm font-medium rounded-lg transition-colors
							   {destructive
							? 'bg-ember-coral-600 text-white hover:bg-ember-coral-700'
							: 'bg-nordic-sage-500 text-white hover:bg-nordic-sage-600'}"
					>
						{displayConfirmText}
					</button>
				{/if}
			</div>
		</div>
	</div>
{/if}
