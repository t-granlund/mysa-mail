<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { fade, slide } from 'svelte/transition';
	import Modal from '$lib/components/ui/Modal.svelte';
	import Button from '$lib/components/ui/Button.svelte';
	import { prefersReducedMotion } from '$lib/utils/a11y';
	import type { ReplySuggestion } from '$lib/api/endpoints/ai';

	export let open = false;
	export let suggestions: Array<ReplySuggestion> = [];
	export let loading = false;
	export let error = '';
	export let recipientName = '';
	export let subject = '';

	const dispatch = createEventDispatcher<{
		close: void;
		select: { suggestion: ReplySuggestion };
		regenerate: void;
		edit: { content: string };
	}>();

	let selectedId: string | null = null;
	let editedContent = '';
	let isEditing = false;

	$: reducedMotion = prefersReducedMotion();
	$: transitionDuration = reducedMotion ? 0 : 150;
	$: selectedSuggestion = suggestions.find((s) => s.id === selectedId) || null;

	const toneLabels: Record<string, { label: string; icon: string; color: string }> = {
		professional: {
			label: 'Professional',
			icon: '💼',
			color: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300'
		},
		friendly: {
			label: 'Friendly',
			icon: '😊',
			color: 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300'
		},
		formal: {
			label: 'Formal',
			icon: '🎩',
			color: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300'
		},
		casual: {
			label: 'Casual',
			icon: '👋',
			color: 'bg-orange-100 text-orange-700 dark:bg-orange-900/30 dark:text-orange-300'
		},
		brief: {
			label: 'Brief',
			icon: '⚡',
			color: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-300'
		},
		detailed: {
			label: 'Detailed',
			icon: '📝',
			color: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-300'
		}
	};

	function handleClose() {
		selectedId = null;
		isEditing = false;
		editedContent = '';
		open = false;
		dispatch('close');
	}

	function selectSuggestion(suggestion: ReplySuggestion) {
		selectedId = suggestion.id;
		editedContent = suggestion.content;
		isEditing = false;
	}

	function startEditing() {
		if (selectedSuggestion) {
			editedContent = selectedSuggestion.content;
			isEditing = true;
		}
	}

	function cancelEditing() {
		if (selectedSuggestion) {
			editedContent = selectedSuggestion.content;
		}
		isEditing = false;
	}

	function useSuggestion() {
		if (selectedSuggestion) {
			if (isEditing) {
				dispatch('edit', { content: editedContent });
			} else {
				dispatch('select', { suggestion: selectedSuggestion });
			}
			handleClose();
		}
	}

	function regenerate() {
		dispatch('regenerate');
	}

	function getToneInfo(tone: string) {
		return toneLabels[tone] || { label: tone, icon: '💬', color: 'bg-gray-100 text-gray-700' };
	}
</script>

<Modal {open} title="Smart Reply" on:close={handleClose}>
	<!-- Context -->
	{#if recipientName || subject}
		<div class="p-3 mb-4 rounded-lg bg-bg-secondary dark:bg-dark-surface-secondary">
			<p class="text-sm text-text-secondary dark:text-dark-text-secondary">
				Replying to <strong class="text-text-primary dark:text-dark-text-primary"
					>{recipientName || 'sender'}</strong
				>
				{#if subject}
					re: {subject}
				{/if}
			</p>
		</div>
	{/if}

	<!-- Loading State -->
	{#if loading}
		<div class="flex flex-col items-center justify-center py-8">
			<div
				class="w-10 h-10 border-4 border-bg-tertiary border-t-accent-blue rounded-full animate-spin"
			/>
			<p class="mt-4 text-sm text-text-secondary dark:text-dark-text-secondary">
				Generating reply suggestions...
			</p>
		</div>
	{:else if error}
		<!-- Error State -->
		<div
			class="p-4 rounded-lg bg-accent-red/5 border border-accent-red/20 dark:border-accent-red/30"
		>
			<p class="text-sm text-accent-red">{error}</p>
			<Button variant="secondary" size="sm" on:click={regenerate} class="mt-3">Try Again</Button>
		</div>
	{:else if suggestions.length === 0}
		<!-- Empty State -->
		<div class="text-center py-8">
			<svg
				class="w-12 h-12 mx-auto text-text-muted dark:text-dark-text-muted"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
				/>
			</svg>
			<p class="mt-3 text-sm text-text-secondary dark:text-dark-text-secondary">
				No suggestions available
			</p>
			<Button variant="secondary" size="sm" on:click={regenerate} class="mt-3">
				Generate Suggestions
			</Button>
		</div>
	{:else}
		<!-- Suggestions List -->
		<div class="space-y-2">
			{#each suggestions as suggestion (suggestion.id)}
				<button
					on:click={() => selectSuggestion(suggestion)}
					class="w-full text-left p-4 rounded-lg border-2 transition-all
					       {selectedId === suggestion.id
						? 'border-accent-blue bg-accent-blue/5 dark:bg-accent-blue/10'
						: 'border-bg-tertiary dark:border-dark-border hover:border-text-muted dark:hover:border-dark-text-muted'}
					       focus:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue"
					transition:slide={{ duration: transitionDuration }}
				>
					<!-- Header -->
					<div class="flex items-center justify-between mb-2">
						<span
							class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium {getToneInfo(
								suggestion.tone
							).color}"
						>
							<span>{getToneInfo(suggestion.tone).icon}</span>
							{getToneInfo(suggestion.tone).label}
						</span>
						{#if suggestion.includesActionItems}
							<span class="text-xs text-text-muted dark:text-dark-text-muted">
								✓ Addresses action items
							</span>
						{/if}
					</div>

					<!-- Content Preview -->
					<p
						class="text-sm text-text-primary dark:text-dark-text-primary line-clamp-3 whitespace-pre-wrap"
					>
						{suggestion.content}
					</p>

					<!-- Selected indicator -->
					{#if selectedId === suggestion.id}
						<div class="mt-2 flex items-center gap-1 text-xs text-accent-blue">
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M5 13l4 4L19 7"
								/>
							</svg>
							Selected
						</div>
					{/if}
				</button>
			{/each}
		</div>

		<!-- Edit Selected -->
		{#if selectedSuggestion && isEditing}
			<div class="mt-4 space-y-2" transition:slide={{ duration: transitionDuration }}>
				<label
					for="edit-reply"
					class="block text-sm font-medium text-text-primary dark:text-dark-text-primary"
				>
					Edit Reply
				</label>
				<textarea
					id="edit-reply"
					bind:value={editedContent}
					rows="6"
					class="w-full px-3 py-2 rounded-lg border border-bg-tertiary dark:border-dark-border
					       bg-bg-primary dark:bg-dark-surface text-text-primary dark:text-dark-text-primary
					       focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent
					       resize-none"
				/>
				<div class="flex justify-end">
					<Button variant="ghost" size="sm" on:click={cancelEditing}>Cancel Edit</Button>
				</div>
			</div>
		{/if}

		<!-- Regenerate -->
		<div class="flex justify-center pt-4">
			<button
				on:click={regenerate}
				class="flex items-center gap-1 text-sm text-text-secondary dark:text-dark-text-secondary
				       hover:text-accent-blue dark:hover:text-accent-blue transition-colors"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
					/>
				</svg>
				Generate new suggestions
			</button>
		</div>

		<!-- Footer buttons -->
		<div
			class="flex items-center justify-end gap-3 pt-4 mt-4 border-t border-bg-tertiary dark:border-dark-border"
		>
			<Button variant="secondary" on:click={handleClose}>Cancel</Button>
			{#if selectedSuggestion && !isEditing}
				<Button variant="ghost" on:click={startEditing}>Edit</Button>
			{/if}
			<Button variant="primary" disabled={!selectedSuggestion} on:click={useSuggestion}>
				{isEditing ? 'Use Edited Reply' : 'Use This Reply'}
			</Button>
		</div>
	{/if}
</Modal>
