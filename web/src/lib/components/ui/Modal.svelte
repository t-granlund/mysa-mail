<script lang="ts">
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { fade, scale } from 'svelte/transition';
	import {
		trapFocus,
		generateId,
		prefersReducedMotion,
		announceToScreenReader
	} from '$lib/utils/a11y';
	import type { FocusTrapResult } from '$lib/utils/a11y';

	export let open = false;
	export let title = '';
	export let danger = false;
	/** Optional description ID for aria-describedby */
	export let descriptionId: string | undefined = undefined;
	/** Allow closing with Escape key */
	export let closeOnEscape = true;
	/** Allow closing by clicking backdrop */
	export let closeOnBackdrop = true;

	const dispatch = createEventDispatcher<{ close: void }>();

	let modalElement: HTMLDivElement;
	let previousActiveElement: HTMLElement | null = null;
	let focusTrap: FocusTrapResult | null = null;

	// Generate unique IDs for ARIA relationships
	const titleId = generateId('modal-title');
	const contentDescriptionId = descriptionId ?? generateId('modal-desc');

	// Check for reduced motion preference
	$: reducedMotion = prefersReducedMotion();
	$: transitionDuration = reducedMotion ? 0 : 150;

	function close() {
		open = false;
		dispatch('close');
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape' && closeOnEscape) {
			event.preventDefault();
			close();
		}
	}

	function handleBackdropClick(event: MouseEvent) {
		if (closeOnBackdrop && event.target === event.currentTarget) {
			close();
		}
	}

	function handleBackdropKeydown(event: KeyboardEvent) {
		if (event.key === 'Enter' || event.key === ' ') {
			if (closeOnBackdrop) {
				event.preventDefault();
				close();
			}
		}
	}

	$: if (typeof document !== 'undefined') {
		if (open) {
			previousActiveElement = document.activeElement as HTMLElement;
			document.body.style.overflow = 'hidden';

			// Set up focus trap after modal renders
			setTimeout(() => {
				if (modalElement) {
					focusTrap = trapFocus(modalElement, {
						returnFocusTo: previousActiveElement,
						escapeDeactivates: closeOnEscape,
						onEscape: close
					});
				}

				// Announce modal opening to screen readers
				if (title) {
					announceToScreenReader(`${title} dialog opened`);
				} else {
					announceToScreenReader('Dialog opened');
				}
			}, 10);
		} else {
			// Cleanup focus trap
			if (focusTrap) {
				focusTrap.deactivate(true);
				focusTrap = null;
			}
			document.body.style.overflow = '';
		}
	}

	onMount(() => {
		return () => {
			document.body.style.overflow = '';
			if (focusTrap) {
				focusTrap.deactivate(false);
			}
		};
	});

	onDestroy(() => {
		if (focusTrap) {
			focusTrap.deactivate(false);
		}
	});
</script>

<svelte:window on:keydown={open ? handleKeydown : undefined} />

{#if open}
	<!-- Backdrop -->
	<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 dark:bg-black/70"
		transition:fade={{ duration: transitionDuration }}
		on:click={handleBackdropClick}
		on:keydown={handleBackdropKeydown}
		role="dialog"
		aria-modal="true"
		aria-labelledby={title ? titleId : undefined}
		aria-describedby={contentDescriptionId}
	>
		<!-- Modal content container -->
		<!-- svelte-ignore a11y-no-noninteractive-element-interactions -->
		<div
			bind:this={modalElement}
			role="document"
			class="bg-white dark:bg-spruce-deep-900 rounded-xl shadow-elevation-3 dark:shadow-dark-elevation-3 w-full max-w-md max-h-[90vh] overflow-hidden flex flex-col"
			transition:scale={{ duration: transitionDuration, start: 0.95 }}
			on:click|stopPropagation
			on:keydown|stopPropagation={handleKeydown}
		>
			<!-- Header -->
			{#if title}
				<div
					class="flex items-center justify-between px-6 py-4 border-b border-paper-cream-400 dark:border-spruce-deep-600"
				>
					<h2
						id={titleId}
						class="text-lg font-semibold {danger
							? 'text-ember-coral-600'
							: 'text-spruce-deep dark:text-paper-cream'}"
					>
						{title}
					</h2>
					<button
						on:click={close}
						class="p-2 rounded-lg text-spruce-deep-400 dark:text-spruce-deep-400
						       hover:text-spruce-deep dark:hover:text-paper-cream
						       hover:bg-paper-cream-200 dark:hover:bg-spruce-deep-800
						       focus:outline-none focus-visible:ring-2 focus-visible:ring-nordic-sage
						       transition-colors min-w-[44px] min-h-[44px] flex items-center justify-center"
						aria-label="Close dialog"
						type="button"
					>
						<svg
							class="w-5 h-5"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							aria-hidden="true"
						>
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

			<!-- Content -->
			<div id={contentDescriptionId} class="flex-1 overflow-y-auto px-6 py-4">
				<slot />
			</div>

			<!-- Footer -->
			{#if $$slots.footer}
				<div
					class="flex items-center justify-end gap-3 px-6 py-4 border-t border-paper-cream-400 dark:border-spruce-deep-600 bg-white dark:bg-spruce-deep-800"
				>
					<slot name="footer" />
				</div>
			{/if}
		</div>
	</div>
{/if}
