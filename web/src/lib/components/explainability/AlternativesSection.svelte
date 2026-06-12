<script lang="ts">
	/**
	 * AlternativesSection - Shows alternative possible classifications
	 * Displays top 3 alternatives with confidence and "Apply" button
	 */
	import { createEventDispatcher } from 'svelte';
	import { slide } from 'svelte/transition';
	import { Badge, Icon } from '$lib/components/ui';
	import type { Variant } from '$lib/components/ui/Badge.svelte';
	import type { AlternativeBucket, StorageBucket } from '$lib/types/api';

	export let alternatives: AlternativeBucket[] = [];
	export let currentBucket: StorageBucket;
	export let defaultExpanded = false;

	const dispatch = createEventDispatcher<{
		apply: StorageBucket;
	}>();

	let isExpanded = defaultExpanded;

	// Bucket display configuration
	const bucketConfig: Record<StorageBucket, { label: string; variant: Variant; icon: string }> = {
		work_primary: { label: 'Work Primary', variant: 'workPrimary', icon: 'Building2' },
		work_brand_a: { label: 'Work Brand A', variant: 'work_brand_a', icon: 'Store' },
		work_brand_b: { label: 'Lash Lounge', variant: 'workBrandB', icon: 'Eye' },
		work_brand_c: { label: 'Work Brand C', variant: 'work_brand_c', icon: 'Scissors' },
		subscriptions_review: { label: 'Subscriptions (Review)', variant: 'default', icon: 'Mail' },
		subscriptions_kept: { label: 'Subscriptions (Kept)', variant: 'default', icon: 'MailCheck' },
		automations_low_priority: { label: 'Automations (Low)', variant: 'automations', icon: 'Bot' },
		automations_needs_review: {
			label: 'Automations (Review)',
			variant: 'automations',
			icon: 'RefreshCw'
		},
		receipts_invoices: { label: 'Receipts & Invoices', variant: 'receipts', icon: 'Receipt' },
		reference: { label: 'Reference', variant: 'default', icon: 'BookOpen' },
		archive: { label: 'Archive', variant: 'default', icon: 'Archive' }
	};

	// Get confidence color based on percentage
	function getConfidenceColor(confidence: number): string {
		if (confidence >= 70) return 'text-accent-green';
		if (confidence >= 40) return 'text-accent-amber';
		return 'text-text-muted';
	}

	// Only show top 3 alternatives (excluding current bucket)
	$: filteredAlternatives = alternatives.filter((alt) => alt.bucket !== currentBucket).slice(0, 3);
</script>

{#if filteredAlternatives.length > 0}
	<div class="border border-bg-tertiary rounded-lg overflow-hidden">
		<!-- Header (clickable to toggle) -->
		<button
			class="w-full flex items-center justify-between p-3 bg-bg-secondary hover:bg-bg-tertiary/50 transition-colors text-left"
			on:click={() => (isExpanded = !isExpanded)}
			aria-expanded={isExpanded}
		>
			<div class="flex items-center gap-2">
				<Icon name="ArrowLeftRight" size={16} />
				<span class="text-sm font-medium text-text-primary">Alternative Classifications</span>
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
					{#each filteredAlternatives as alt}
						{@const config = bucketConfig[alt.bucket] || {
							label: alt.bucket,
							variant: 'default',
							icon: 'Folder'
						}}
						<li class="p-3">
							<div class="flex items-center justify-between gap-3">
								<div class="flex items-center gap-2 min-w-0">
									<span class="text-lg flex-shrink-0 text-ink-secondary"
										><Icon name={config.icon} size={20} strokeWidth={1.5} /></span
									>
									<div class="min-w-0">
										<div class="flex items-center gap-2">
											<Badge variant={config.variant} size="sm">
												{config.label}
											</Badge>
											<span
												class="text-xs font-medium tabular-nums {getConfidenceColor(
													alt.confidence
												)}"
											>
												{alt.confidence}%
											</span>
										</div>
										{#if alt.reason}
											<p class="text-xs text-text-secondary mt-1 line-clamp-1">
												{alt.reason}
											</p>
										{/if}
									</div>
								</div>

								<!-- Apply button -->
								<button
									class="flex-shrink-0 px-3 py-1.5 text-xs font-medium rounded-lg
										   bg-accent-blue/10 text-accent-blue hover:bg-accent-blue/20
										   transition-colors"
									on:click={() => dispatch('apply', alt.bucket)}
								>
									Apply
								</button>
							</div>

							<!-- Confidence bar -->
							<div class="mt-2 ml-8">
								<div class="h-1 bg-bg-tertiary rounded-full overflow-hidden">
									<div
										class="h-full rounded-full transition-all duration-300 bg-accent-blue/60"
										style="width: {alt.confidence}%"
									></div>
								</div>
							</div>
						</li>
					{/each}
				</ul>

				<!-- Footer hint -->
				<div class="p-3 bg-bg-primary border-t border-bg-tertiary">
					<p class="text-xs text-text-muted">
						<Icon name="Lightbulb" size={14} class="inline-block mr-1" /> Click "Apply" to reclassify
						this email to a different bucket.
					</p>
				</div>
			</div>
		{/if}
	</div>
{/if}
