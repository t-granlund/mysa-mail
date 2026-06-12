<script lang="ts">
	/**
	 * ClassificationSummary - Top section of explainability panel
	 * Shows bucket badge, confidence meter, primary reason, and quick reclassify action
	 */
	import { createEventDispatcher } from 'svelte';
	import { Badge, ConfidenceMeter, Icon } from '$lib/components/ui';
	import type { Variant } from '$lib/components/ui/Badge.svelte';
	import type { Classification, StorageBucket } from '$lib/types/api';

	export let classification: Classification;

	const dispatch = createEventDispatcher<{
		reclassify: void;
	}>();

	// Bucket display config with colors and labels
	const bucketConfig: Record<StorageBucket, { label: string; variant: Variant }> = {
		work_primary: { label: 'Work Primary', variant: 'workPrimary' },
		work_brand_a: { label: 'Work Brand A', variant: 'work_brand_a' },
		work_brand_b: { label: 'Lash Lounge', variant: 'workBrandB' },
		work_brand_c: { label: 'Work Brand C', variant: 'work_brand_c' },
		subscriptions_review: { label: 'Subscriptions (Review)', variant: 'default' },
		subscriptions_kept: { label: 'Subscriptions (Kept)', variant: 'default' },
		automations_low_priority: { label: 'Automations (Low)', variant: 'automations' },
		automations_needs_review: { label: 'Automations (Review)', variant: 'automations' },
		receipts_invoices: { label: 'Receipts & Invoices', variant: 'receipts' },
		reference: { label: 'Reference', variant: 'default' },
		archive: { label: 'Archive', variant: 'default' }
	};

	$: config = bucketConfig[classification.bucket] || {
		label: classification.bucket,
		variant: 'default'
	};
	$: confidencePercent = Math.round(classification.confidence * 100);

	// Determine confidence level description
	$: confidenceLabel = getConfidenceLabel(confidencePercent);

	function getConfidenceLabel(percent: number): string {
		if (percent >= 95) return 'Very high confidence';
		if (percent >= 85) return 'High confidence';
		if (percent >= 70) return 'Moderate confidence';
		if (percent >= 50) return 'Low confidence';
		return 'Very low confidence';
	}
</script>

<div class="space-y-4">
	<!-- Bucket Badge -->
	<div class="flex items-center justify-between">
		<div class="flex items-center gap-2">
			<span class="text-2xl text-ink-secondary"
				><Icon name="Folder" size={26} strokeWidth={1.5} /></span
			>
			<Badge variant={config.variant} size="lg">
				{config.label}
			</Badge>
		</div>

		<!-- Quick reclassify link -->
		<button
			class="text-xs text-accent-blue hover:underline flex items-center gap-1 transition-colors"
			on:click={() => dispatch('reclassify')}
		>
			Reclassify
			<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
			</svg>
		</button>
	</div>

	<!-- Confidence Meter -->
	<div class="space-y-1.5">
		<div class="flex items-center justify-between">
			<span class="text-xs font-medium text-text-muted uppercase tracking-wider">Confidence</span>
			<span class="text-xs text-text-secondary">{confidenceLabel}</span>
		</div>
		<ConfidenceMeter confidence={confidencePercent} size="md" showLabel={true} />
	</div>

	<!-- Primary Reason -->
	{#if classification.reasonText}
		<div class="p-3 bg-bg-secondary rounded-lg">
			<div class="flex items-start gap-2">
				<span class="text-lg flex-shrink-0 text-ink-secondary"
					><Icon name="Lightbulb" size={20} strokeWidth={1.5} /></span
				>
				<div>
					<p class="text-sm text-text-primary font-medium">Why this classification?</p>
					<p class="text-sm text-text-secondary mt-1">{classification.reasonText}</p>
				</div>
			</div>
		</div>
	{/if}

	<!-- Disagree prompt -->
	<div class="flex items-center justify-between text-xs">
		<span class="text-text-muted">Think this is wrong?</span>
		<button
			class="text-accent-amber hover:text-accent-amber/80 font-medium flex items-center gap-1 transition-colors"
			on:click={() => dispatch('reclassify')}
		>
			<span>Disagree? Reclassify →</span>
		</button>
	</div>
</div>
