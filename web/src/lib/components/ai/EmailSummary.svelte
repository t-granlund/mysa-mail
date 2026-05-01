<script lang="ts">
	import { slide } from 'svelte/transition';
	import { prefersReducedMotion } from '$lib/utils/a11y';

	import type { EmailSummary as EmailSummaryData } from '$lib/api/endpoints/ai';

	export let data: EmailSummaryData | null = null;
	export let loading = false;
	export let compact = false;

	$: reducedMotion = prefersReducedMotion();
	$: transitionDuration = reducedMotion ? 0 : 150;

	const sentimentConfig: Record<string, { icon: string; color: string; bg: string }> = {
		positive: {
			icon: '😊',
			color: 'text-green-600 dark:text-green-400',
			bg: 'bg-green-100 dark:bg-green-900/30'
		},
		neutral: {
			icon: '😐',
			color: 'text-gray-600 dark:text-gray-400',
			bg: 'bg-gray-100 dark:bg-gray-900/30'
		},
		negative: {
			icon: '😟',
			color: 'text-red-600 dark:text-red-400',
			bg: 'bg-red-100 dark:bg-red-900/30'
		}
	};

	const urgencyConfig: Record<string, { label: string; color: string; bg: string }> = {
		high: {
			label: 'High Priority',
			color: 'text-ember-coral-600 dark:text-ember-coral-400',
			bg: 'bg-ember-coral-100 dark:bg-ember-coral-900/30'
		},
		medium: {
			label: 'Normal',
			color: 'text-amber-600 dark:text-amber-400',
			bg: 'bg-amber-100 dark:bg-amber-900/30'
		},
		low: {
			label: 'Low Priority',
			color: 'text-green-600 dark:text-green-400',
			bg: 'bg-green-100 dark:bg-green-900/30'
		}
	};

	// Computed values for the current data
	$: sentimentInfo = data
		? sentimentConfig[data.sentiment] || sentimentConfig.neutral
		: sentimentConfig.neutral;
	$: urgencyInfo = data
		? urgencyConfig[data.urgency] || urgencyConfig.medium
		: urgencyConfig.medium;
</script>

<div class="rounded-lg border border-paper-cream-200 dark:border-spruce-deep-700 overflow-hidden">
	<!-- Header -->
	<div
		class="px-4 py-3 bg-paper-cream-50 dark:bg-spruce-deep-800 border-b border-paper-cream-200 dark:border-spruce-deep-700"
	>
		<div class="flex items-center gap-2">
			<svg
				class="w-5 h-5 text-nordic-sage-500"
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
			<span class="text-sm font-medium text-spruce-deep dark:text-paper-cream">AI Summary</span>
		</div>
	</div>

	<!-- Content -->
	<div class="p-4">
		{#if loading}
			<div class="flex items-center gap-3">
				<div
					class="w-5 h-5 border-2 border-nordic-sage-200 border-t-nordic-sage-500 rounded-full animate-spin"
				/>
				<span class="text-sm text-spruce-deep-500 dark:text-spruce-deep-400"
					>Analyzing email...</span
				>
			</div>
		{:else if data}
			<div class="space-y-4" transition:slide={{ duration: transitionDuration }}>
				<!-- Summary -->
				<p class="text-sm text-spruce-deep dark:text-paper-cream leading-relaxed">
					{data.summary}
				</p>

				<!-- Badges -->
				<div class="flex flex-wrap gap-2">
					<span
						class="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs {urgencyInfo.color} {urgencyInfo.bg}"
					>
						{urgencyInfo.label}
					</span>

					<span
						class="inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs {sentimentInfo.color} {sentimentInfo.bg}"
					>
						{sentimentInfo.icon}
						{data.sentiment}
					</span>

					{#each data.topics.slice(0, 3) as topic}
						<span
							class="inline-flex px-2 py-1 rounded-full text-xs bg-paper-cream-200 dark:bg-spruce-deep-700 text-spruce-deep-600 dark:text-spruce-deep-300"
						>
							{topic}
						</span>
					{/each}
				</div>

				{#if !compact}
					<!-- Key Points -->
					{#if data.keyPoints.length > 0}
						<div>
							<h4
								class="text-xs font-medium text-spruce-deep-500 dark:text-spruce-deep-400 uppercase tracking-wider mb-2"
							>
								Key Points
							</h4>
							<ul class="space-y-1">
								{#each data.keyPoints as point}
									<li class="flex items-start gap-2 text-sm text-spruce-deep dark:text-paper-cream">
										<span class="text-nordic-sage-500 mt-1">•</span>
										{point}
									</li>
								{/each}
							</ul>
						</div>
					{/if}

					<!-- Action Items -->
					{#if data.actionItems.length > 0}
						<div>
							<h4
								class="text-xs font-medium text-spruce-deep-500 dark:text-spruce-deep-400 uppercase tracking-wider mb-2"
							>
								Action Items
							</h4>
							<ul class="space-y-1">
								{#each data.actionItems as item}
									<li class="flex items-start gap-2 text-sm text-spruce-deep dark:text-paper-cream">
										<span class="text-ember-coral-500 mt-1">☐</span>
										{item}
									</li>
								{/each}
							</ul>
						</div>
					{/if}
				{/if}
			</div>
		{:else}
			<p class="text-sm text-spruce-deep-500 dark:text-spruce-deep-400 italic">
				No summary available
			</p>
		{/if}
	</div>
</div>
