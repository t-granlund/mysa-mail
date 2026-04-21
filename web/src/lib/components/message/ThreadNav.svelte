<script lang="ts">
	/**
	 * ThreadNav.svelte - Navigation within a thread
	 *
	 * Features:
	 * - "Message X of Y" display
	 * - Previous/Next buttons
	 * - Keyboard shortcuts: n/p for next/prev
	 * - Jump to first/last
	 */

	import { createEventDispatcher, onMount, onDestroy } from 'svelte';

	export let currentIndex: number;
	export let totalMessages: number;
	export let enableKeyboard = true;

	const dispatch = createEventDispatcher<{
		navigate: { direction: 'prev' | 'next' | 'first' | 'last'; index: number };
	}>();

	function goToPrev() {
		if (currentIndex > 0) {
			dispatch('navigate', { direction: 'prev', index: currentIndex - 1 });
		}
	}

	function goToNext() {
		if (currentIndex < totalMessages - 1) {
			dispatch('navigate', { direction: 'next', index: currentIndex + 1 });
		}
	}

	function goToFirst() {
		if (currentIndex !== 0) {
			dispatch('navigate', { direction: 'first', index: 0 });
		}
	}

	function goToLast() {
		if (currentIndex !== totalMessages - 1) {
			dispatch('navigate', { direction: 'last', index: totalMessages - 1 });
		}
	}

	function handleKeydown(e: KeyboardEvent) {
		if (!enableKeyboard) return;

		// Don't capture if typing in an input
		const target = e.target as HTMLElement;
		if (
			target.tagName === 'INPUT' ||
			target.tagName === 'TEXTAREA' ||
			target.isContentEditable
		) {
			return;
		}

		switch (e.key) {
			case 'n':
				if (!e.ctrlKey && !e.metaKey && !e.altKey) {
					e.preventDefault();
					goToNext();
				}
				break;
			case 'p':
				if (!e.ctrlKey && !e.metaKey && !e.altKey) {
					e.preventDefault();
					goToPrev();
				}
				break;
			case 'Home':
				if (e.ctrlKey || e.metaKey) {
					e.preventDefault();
					goToFirst();
				}
				break;
			case 'End':
				if (e.ctrlKey || e.metaKey) {
					e.preventDefault();
					goToLast();
				}
				break;
		}
	}

	onMount(() => {
		if (enableKeyboard) {
			window.addEventListener('keydown', handleKeydown);
		}
	});

	onDestroy(() => {
		window.removeEventListener('keydown', handleKeydown);
	});

	$: canGoPrev = currentIndex > 0;
	$: canGoNext = currentIndex < totalMessages - 1;
	$: displayIndex = currentIndex + 1; // 1-based for display
</script>

<nav
	class="thread-nav flex items-center gap-2 p-2 rounded-lg
	       bg-bg-secondary dark:bg-dark-surface-secondary
	       border border-bg-tertiary dark:border-dark-border"
	aria-label="Thread navigation"
>
	<!-- Jump to first -->
	<button
		type="button"
		class="p-1.5 rounded text-text-muted dark:text-dark-text-muted
		       hover:text-text-primary dark:hover:text-dark-text-primary
		       hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary
		       disabled:opacity-40 disabled:cursor-not-allowed
		       transition-colors focus-visible:ring-2 focus-visible:ring-accent-blue"
		title="Jump to oldest (Ctrl+Home)"
		on:click={goToFirst}
		disabled={!canGoPrev}
	>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M11 19l-7-7 7-7m8 14l-7-7 7-7"
			/>
		</svg>
	</button>

	<!-- Previous -->
	<button
		type="button"
		class="p-1.5 rounded text-text-muted dark:text-dark-text-muted
		       hover:text-text-primary dark:hover:text-dark-text-primary
		       hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary
		       disabled:opacity-40 disabled:cursor-not-allowed
		       transition-colors focus-visible:ring-2 focus-visible:ring-accent-blue"
		title="Previous message (p)"
		on:click={goToPrev}
		disabled={!canGoPrev}
	>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
		</svg>
	</button>

	<!-- Position indicator -->
	<span class="text-sm text-text-secondary dark:text-dark-text-secondary min-w-[80px] text-center">
		<span class="font-medium text-text-primary dark:text-dark-text-primary">{displayIndex}</span>
		<span class="text-text-muted dark:text-dark-text-muted"> of {totalMessages}</span>
	</span>

	<!-- Next -->
	<button
		type="button"
		class="p-1.5 rounded text-text-muted dark:text-dark-text-muted
		       hover:text-text-primary dark:hover:text-dark-text-primary
		       hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary
		       disabled:opacity-40 disabled:cursor-not-allowed
		       transition-colors focus-visible:ring-2 focus-visible:ring-accent-blue"
		title="Next message (n)"
		on:click={goToNext}
		disabled={!canGoNext}
	>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
		</svg>
	</button>

	<!-- Jump to last -->
	<button
		type="button"
		class="p-1.5 rounded text-text-muted dark:text-dark-text-muted
		       hover:text-text-primary dark:hover:text-dark-text-primary
		       hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary
		       disabled:opacity-40 disabled:cursor-not-allowed
		       transition-colors focus-visible:ring-2 focus-visible:ring-accent-blue"
		title="Jump to newest (Ctrl+End)"
		on:click={goToLast}
		disabled={!canGoNext}
	>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M13 5l7 7-7 7M5 5l7 7-7 7"
			/>
		</svg>
	</button>

	<!-- Keyboard hint -->
	<div class="hidden sm:flex items-center gap-1 ml-2 text-xs text-text-muted dark:text-dark-text-muted">
		<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono">p</kbd>
		<span>/</span>
		<kbd class="px-1.5 py-0.5 rounded bg-bg-tertiary dark:bg-dark-surface-tertiary font-mono">n</kbd>
	</div>
</nav>
