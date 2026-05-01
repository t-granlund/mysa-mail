<script lang="ts">
	/**
	 * ExplainabilitySidebar - Full sidebar component showing classification reasoning
	 * Composed of collapsible sections for a rich "Why this classification?" experience
	 * Used in both triage and message detail views
	 */
	import { createEventDispatcher } from 'svelte';
	import { fade } from 'svelte/transition';

	import { Icon } from '$lib/components/ui';
	import ClassificationSummary from './ClassificationSummary.svelte';
	import MatchedRulesSection from './MatchedRulesSection.svelte';
	import SignalsSection from './SignalsSection.svelte';
	import OverlayTagsSection from './OverlayTagsSection.svelte';
	import AlternativesSection from './AlternativesSection.svelte';
	import FeedbackSection from './FeedbackSection.svelte';

	import type {
		Classification,
		AlternativeBucket,
		StorageBucket,
		OverlayTag
	} from '$lib/types/api';

	// Props
	export let classification: Classification;
	export let messageId: string;
	export let alternatives: AlternativeBucket[] = [];
	export let showHeader = true;
	export let collapsible = false;

	const dispatch = createEventDispatcher<{
		reclassify: StorageBucket;
		removeTag: OverlayTag;
		feedback: { messageId: string; isCorrect: boolean; comment: string };
		close: void;
	}>();

	// Sidebar state
	let isCollapsed = false;

	// Event handlers
	function handleReclassify() {
		dispatch('reclassify', classification.bucket);
	}

	function handleApplyAlternative(event: CustomEvent<StorageBucket>) {
		dispatch('reclassify', event.detail);
	}

	function handleRemoveTag(event: CustomEvent<OverlayTag>) {
		dispatch('removeTag', event.detail);
	}

	function handleFeedback(
		event: CustomEvent<{ messageId: string; isCorrect: boolean; comment: string }>
	) {
		dispatch('feedback', event.detail);
	}

	function toggleCollapsed() {
		isCollapsed = !isCollapsed;
	}
</script>

<aside
	class="bg-white border-l border-bg-tertiary flex flex-col h-full overflow-hidden transition-all duration-300
		   {isCollapsed ? 'w-12' : 'w-96'}"
	aria-label="Classification explainability"
>
	{#if isCollapsed}
		<!-- Collapsed state -->
		<button
			class="flex-1 flex items-center justify-center p-2 hover:bg-bg-secondary transition-colors"
			on:click={toggleCollapsed}
			aria-label="Expand explainability panel"
		>
			<div class="flex flex-col items-center gap-2 text-text-muted">
				<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15 19l-7-7 7-7"
					/>
				</svg>
				<span class="text-xs writing-mode-vertical">Why?</span>
			</div>
		</button>
	{:else}
		<!-- Expanded state -->
		<div transition:fade={{ duration: 150 }} class="flex flex-col h-full">
			<!-- Header -->
			{#if showHeader}
				<header class="p-4 border-b border-bg-tertiary flex items-center justify-between">
					<div class="flex items-center gap-2">
						<span class="text-xl text-ink-secondary"
							><Icon name="Brain" size={22} strokeWidth={1.5} /></span
						>
						<h2 class="text-sm font-semibold text-text-primary">Why this classification?</h2>
					</div>

					<div class="flex items-center gap-1">
						{#if collapsible}
							<button
								class="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-secondary transition-colors"
								on:click={toggleCollapsed}
								aria-label="Collapse panel"
							>
								<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M9 5l7 7-7 7"
									/>
								</svg>
							</button>
						{/if}

						<button
							class="p-1.5 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-secondary transition-colors"
							on:click={() => dispatch('close')}
							aria-label="Close panel"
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
					</div>
				</header>
			{/if}

			<!-- Content (scrollable) -->
			<div class="flex-1 overflow-y-auto">
				<div class="p-4 space-y-4">
					<!-- Classification Summary -->
					<ClassificationSummary {classification} on:reclassify={handleReclassify} />

					<!-- Matched Rules -->
					<MatchedRulesSection
						matchedRules={classification.matchedRules || []}
						defaultExpanded={true}
					/>

					<!-- Signals -->
					<SignalsSection signals={classification.signals || {}} defaultExpanded={true} />

					<!-- Overlay Tags -->
					<OverlayTagsSection
						overlayTags={classification.overlayTags || []}
						signals={classification.signals || {}}
						defaultExpanded={true}
						on:removeTag={handleRemoveTag}
					/>

					<!-- Alternatives -->
					<AlternativesSection
						{alternatives}
						currentBucket={classification.bucket}
						defaultExpanded={false}
						on:apply={handleApplyAlternative}
					/>

					<!-- Divider -->
					<div class="border-t border-bg-tertiary"></div>

					<!-- Feedback -->
					<FeedbackSection {messageId} on:feedback={handleFeedback} />
				</div>
			</div>

			<!-- Footer -->
			<footer class="p-3 border-t border-bg-tertiary bg-bg-primary">
				<p class="text-xs text-text-muted text-center">
					<a href="/rules" class="text-accent-blue hover:underline">Manage rules</a>
					<span class="mx-2">•</span>
					<a href="#help" class="text-accent-blue hover:underline">Learn more</a>
				</p>
			</footer>
		</div>
	{/if}
</aside>

<style>
	.writing-mode-vertical {
		writing-mode: vertical-rl;
		text-orientation: mixed;
	}
</style>
