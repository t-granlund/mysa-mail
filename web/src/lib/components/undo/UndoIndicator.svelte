<script lang="ts">
	import { fade, fly } from 'svelte/transition';
	import { onMount, onDestroy } from 'svelte';
	import {
		undoManager,
		lastAction,
		canUndo,
		canRedo,
		isUndoProcessing,
		getActionTypeIcon,
		type UndoableAction
	} from '$lib/undo';
	import { browser } from '$app/environment';

	// ============================================================================
	// Props
	// ============================================================================

	/** Position of the indicator */
	export let position: 'bottom-left' | 'bottom-right' | 'bottom-center' = 'bottom-left';

	/** How long to show the indicator after an action (ms) */
	export let displayDuration: number = 5000;

	/** Whether to show keyboard hint */
	export let showKeyboardHint: boolean = true;

	// ============================================================================
	// State
	// ============================================================================

	let isVisible = false;
	let displayTimer: ReturnType<typeof setTimeout> | null = null;
	let currentAction: UndoableAction | null = null;
	let isMac = false;

	// Detect Mac for keyboard hints
	onMount(() => {
		if (browser) {
			isMac = navigator.platform.toUpperCase().indexOf('MAC') >= 0;
		}
	});

	// ============================================================================
	// Reactive
	// ============================================================================

	// Watch for new actions
	$: if ($lastAction && $lastAction !== currentAction) {
		currentAction = $lastAction;
		showIndicator();
	}

	// ============================================================================
	// Methods
	// ============================================================================

	function showIndicator() {
		isVisible = true;

		// Clear existing timer
		if (displayTimer) {
			clearTimeout(displayTimer);
		}

		// Set new timer to hide
		displayTimer = setTimeout(() => {
			isVisible = false;
		}, displayDuration);
	}

	function hideIndicator() {
		isVisible = false;
		if (displayTimer) {
			clearTimeout(displayTimer);
			displayTimer = null;
		}
	}

	async function handleUndo() {
		if ($isUndoProcessing) return;
		await undoManager.undo();
		hideIndicator();
	}

	async function handleRedo() {
		if ($isUndoProcessing) return;
		await undoManager.redo();
	}

	onDestroy(() => {
		if (displayTimer) {
			clearTimeout(displayTimer);
		}
	});

	// ============================================================================
	// Computed
	// ============================================================================

	$: positionClasses = {
		'bottom-left': 'bottom-4 left-4',
		'bottom-right': 'bottom-4 right-4',
		'bottom-center': 'bottom-4 left-1/2 -translate-x-1/2'
	}[position];

	$: modifierKey = isMac ? '⌘' : 'Ctrl';
</script>

{#if isVisible && $canUndo && currentAction}
	<div
		class="fixed z-50 {positionClasses}"
		in:fly={{ y: 20, duration: 200 }}
		out:fade={{ duration: 150 }}
	>
		<div
			class="flex items-center gap-3 bg-gray-900 text-white rounded-lg shadow-lg
			       px-4 py-3 border border-gray-700 max-w-sm"
		>
			<!-- Action icon -->
			<span class="text-lg">{getActionTypeIcon(currentAction.type)}</span>

			<!-- Action description -->
			<div class="flex-1 min-w-0">
				<p class="text-sm font-medium truncate">
					{currentAction.description}
				</p>
				{#if showKeyboardHint}
					<p class="text-xs text-gray-400 mt-0.5">
						Press <kbd class="px-1.5 py-0.5 bg-gray-700 rounded text-gray-300 font-mono text-xs"
							>{modifierKey}+Z</kbd
						> to undo
					</p>
				{/if}
			</div>

			<!-- Undo button -->
			<button
				on:click={handleUndo}
				disabled={$isUndoProcessing}
				class="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium
				       rounded-md transition-colors disabled:opacity-50 disabled:cursor-not-allowed
				       focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
				       focus:ring-offset-gray-900"
			>
				{#if $isUndoProcessing}
					<svg class="animate-spin h-4 w-4" viewBox="0 0 24 24">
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
				{:else}
					Undo
				{/if}
			</button>

			<!-- Dismiss button -->
			<button
				on:click={hideIndicator}
				class="text-gray-400 hover:text-white transition-colors
				       focus:outline-none focus:ring-2 focus:ring-gray-500 rounded"
				aria-label="Dismiss"
			>
				<svg class="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
					<path
						fill-rule="evenodd"
						d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z"
						clip-rule="evenodd"
					/>
				</svg>
			</button>
		</div>
	</div>
{/if}
