<script lang="ts">
	/**
	 * OverlayTagsSection - Shows why overlay tags were applied
	 * Displays each tag with its reason and a remove button
	 */
	import { createEventDispatcher } from 'svelte';
	import { slide } from 'svelte/transition';
	import { Badge, Icon } from '$lib/components/ui';
	import type { OverlayTag, ClassificationSignals } from '$lib/types/api';

	export let overlayTags: OverlayTag[] = [];
	export let signals: ClassificationSignals = {};
	export let defaultExpanded = true;

	const dispatch = createEventDispatcher<{
		removeTag: OverlayTag;
	}>();

	let isExpanded = defaultExpanded;

	// Tag configuration with display info and reason generation
	const tagConfig: Partial<
		Record<
			OverlayTag,
			{ label: string; variant: 'urgent' | 'action' | 'fyi' | 'waiting' | 'default'; icon: string }
		>
	> = {
		urgent: { label: 'Urgent', variant: 'urgent', icon: 'AlertTriangle' },
		action_required: { label: 'Action', variant: 'action', icon: 'Target' },
		waiting_on: { label: 'Waiting', variant: 'waiting', icon: 'Clock' },
		delegate: { label: 'Delegate', variant: 'default', icon: 'Users' },
		read_later: { label: 'Read Later', variant: 'default', icon: 'BookOpen' },
		fyi: { label: 'FYI', variant: 'fyi', icon: 'Info' }
	};

	// Generate reason for each tag based on signals
	function getTagReason(tag: OverlayTag, sigs: ClassificationSignals): string {
		const subjectKeywords = sigs.subjectKeywords || [];
		const bodyKeywords = sigs.bodyKeywords || [];
		const allKeywords = [...subjectKeywords, ...bodyKeywords];

		switch (tag) {
			case 'urgent':
				if (subjectKeywords.some((k) => k.toLowerCase().includes('urgent'))) {
					return "Contains 'URGENT' in subject";
				}
				if (allKeywords.some((k) => k.toLowerCase().includes('asap'))) {
					return "Contains 'ASAP' request";
				}
				return 'Marked as high importance by sender';

			case 'action_required':
				if (allKeywords.some((k) => k.toLowerCase().includes('action required'))) {
					return "Contains 'action required' phrase";
				}
				if (allKeywords.some((k) => k.toLowerCase().includes('please review'))) {
					return "Contains 'please review' request";
				}
				return 'Contains action-requesting language';

			case 'waiting_on':
				if (sigs.isReply) {
					return 'Reply expected based on thread context';
				}
				return 'Waiting for response based on content';

			case 'delegate':
				return 'Content suggests delegating to team member';

			case 'read_later':
				return 'Long-form content suitable for later reading';

			case 'fyi':
				if (allKeywords.some((k) => k.toLowerCase().includes('fyi'))) {
					return "Explicitly marked as 'FYI'";
				}
				return 'Informational content, no action needed';

			default:
				return 'Applied based on content analysis';
		}
	}

	const fallbackConfig = { label: 'Tag', variant: 'default' as const, icon: 'Tag' };

	$: tagDetails = overlayTags.map((tag) => ({
		tag,
		config: tagConfig[tag] ?? fallbackConfig,
		reason: getTagReason(tag, signals)
	}));
</script>

{#if overlayTags.length > 0}
	<div class="border border-bg-tertiary rounded-lg overflow-hidden">
		<!-- Header (clickable to toggle) -->
		<button
			class="w-full flex items-center justify-between p-3 bg-bg-secondary hover:bg-bg-tertiary/50 transition-colors text-left"
			on:click={() => (isExpanded = !isExpanded)}
			aria-expanded={isExpanded}
		>
			<div class="flex items-center gap-2">
				<Icon name="Tag" size={16} />
				<span class="text-sm font-medium text-text-primary">Overlay Tags</span>
				<span class="text-xs bg-bg-tertiary text-text-secondary px-1.5 py-0.5 rounded-full">
					{overlayTags.length}
				</span>
			</div>

			<svg
				class="w-4 h-4 text-text-muted transition-transform duration-200"
				class:rotate-180={isExpanded}
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
			</svg>
		</button>

		<!-- Content -->
		{#if isExpanded}
			<div transition:slide={{ duration: 200 }} class="border-t border-bg-tertiary">
				<ul class="divide-y divide-bg-tertiary">
					{#each tagDetails as { tag, config, reason }}
						<li class="p-3 flex items-start justify-between gap-3">
							<div class="flex items-start gap-2 min-w-0">
								<Icon name={config.icon} size={18} class="flex-shrink-0 text-text-secondary" />
								<div class="min-w-0">
									<Badge variant={config.variant} size="sm">
										{config.label}
									</Badge>
									<p class="text-xs text-text-secondary mt-1">{reason}</p>
								</div>
							</div>

							<!-- Remove tag button -->
							<button
								class="flex-shrink-0 p-1 rounded hover:bg-bg-tertiary text-text-muted hover:text-accent-red transition-colors"
								title="Remove tag"
								on:click={() => dispatch('removeTag', tag)}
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
						</li>
					{/each}
				</ul>
			</div>
		{/if}
	</div>
{/if}
