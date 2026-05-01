<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import Modal from '$lib/components/ui/Modal.svelte';
	import type { Rule } from '$lib/types/api';

	export let open = false;
	export let rule: Rule | null = null;
	export let isDeleting = false;

	const dispatch = createEventDispatcher<{
		close: void;
		confirm: Rule;
	}>();

	function handleClose() {
		if (!isDeleting) {
			dispatch('close');
		}
	}

	function handleConfirm() {
		if (rule && !isDeleting) {
			dispatch('confirm', rule);
		}
	}
</script>

<Modal {open} title="Delete Rule" danger on:close={handleClose}>
	{#if rule}
		<div class="space-y-4">
			<!-- Warning icon -->
			<div class="flex justify-center">
				<div
					class="w-16 h-16 rounded-full bg-ember-coral-100 dark:bg-ember-coral-900/30 flex items-center justify-center"
				>
					<svg
						class="w-8 h-8 text-ember-coral-600"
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
				</div>
			</div>

			<!-- Message -->
			<div class="text-center">
				<p class="text-text-primary mb-2">
					Are you sure you want to delete the rule
					<strong class="font-semibold">"{rule.name}"</strong>?
				</p>

				{#if rule.matchCount > 0}
					<div class="p-3 bg-accent-yellow/10 border border-accent-yellow/30 rounded-lg mt-3">
						<p class="text-sm text-text-secondary">
							<span class="text-accent-yellow font-medium">⚠️ Heads up:</span>
							This rule has matched
							<strong class="font-semibold text-text-primary">
								{rule.matchCount.toLocaleString()}
							</strong>
							emails. Future emails matching this criteria won't be auto-sorted.
						</p>
					</div>
				{/if}

				<p class="text-sm text-text-muted mt-3">This action cannot be undone.</p>
			</div>
		</div>
	{/if}

	<svelte:fragment slot="footer">
		<button
			on:click={handleClose}
			disabled={isDeleting}
			class="px-4 py-2 text-spruce-deep-700 dark:text-spruce-deep-300 hover:text-spruce-deep dark:hover:text-paper-cream
				   hover:bg-paper-cream-200 dark:hover:bg-spruce-deep-800 rounded-lg transition-colors
				   disabled:opacity-50 disabled:cursor-not-allowed"
		>
			Cancel
		</button>
		<button
			on:click={handleConfirm}
			disabled={isDeleting}
			class="px-4 py-2 bg-ember-coral-600 text-white font-medium rounded-lg
				   hover:bg-ember-coral-700 transition-colors
				   disabled:opacity-50 disabled:cursor-not-allowed
				   flex items-center gap-2"
		>
			{#if isDeleting}
				<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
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
				Deleting...
			{:else}
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
					/>
				</svg>
				Delete Rule
			{/if}
		</button>
	</svelte:fragment>
</Modal>
