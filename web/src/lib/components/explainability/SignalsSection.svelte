<script lang="ts">
	/**
	 * SignalsSection - Collapsible section showing all classification signals
	 * Displays signal scores with visual bars and tooltips
	 */
	import { slide } from 'svelte/transition';
	import { Icon } from '$lib/components/ui';
	import SignalBar from './SignalBar.svelte';
	import type { ClassificationSignals } from '$lib/types/api';

	export let signals: ClassificationSignals = {};
	export let defaultExpanded = true;

	let isExpanded = defaultExpanded;

	// Convert raw signals to displayable format
	function parseSignals(raw: ClassificationSignals): Array<{
		key: string;
		label: string;
		score: number;
		description: string;
	}> {
		const result: Array<{ key: string; label: string; score: number; description: string }> = [];

		// Extract domain signal
		if (raw.senderDomain) {
			result.push({
				key: 'domainMatch',
				label: 'Domain Signal',
				score: 1.0, // Domain match is typically high confidence
				description: `Matched domain: ${raw.senderDomain}`
			});
		}

		// Extract actionability from keywords
		const actionWords = ['review', 'approve', 'action', 'request', 'need', 'please'];
		const bodyKeywords = raw.bodyKeywords || [];
		const subjectKeywords = raw.subjectKeywords || [];
		const allKeywords = [...bodyKeywords, ...subjectKeywords];
		const actionKeywordCount = allKeywords.filter((k) =>
			actionWords.some((a) => k.toLowerCase().includes(a))
		).length;
		if (actionKeywordCount > 0 || allKeywords.length > 0) {
			result.push({
				key: 'actionability',
				label: 'Actionability',
				score: Math.min(1, actionKeywordCount * 0.3 + 0.2),
				description: actionKeywordCount > 0
					? `Contains ${actionKeywordCount} action-requesting keyword(s)`
					: 'No strong action indicators'
			});
		}

		// Check for automation indicators
		const automationIndicators = ['noreply', 'no-reply', 'automated', 'notification'];
		const senderEmail = raw.senderEmail?.toLowerCase() || '';
		const isAutomated = automationIndicators.some((i) => senderEmail.includes(i));
		result.push({
			key: 'automation',
			label: 'Automation',
			score: isAutomated ? 0.9 : 0.1,
			description: isAutomated
				? 'Sender appears to be automated'
				: 'No automation indicators detected'
		});

		// Receipt patterns
		const receiptWords = ['receipt', 'invoice', 'order', 'confirmation', 'payment'];
		const hasReceiptPattern = allKeywords.some((k) =>
			receiptWords.some((r) => k.toLowerCase().includes(r))
		);
		result.push({
			key: 'receipt',
			label: 'Receipt',
			score: hasReceiptPattern ? 0.85 : 0.0,
			description: hasReceiptPattern
				? 'Contains receipt/invoice patterns'
				: 'No receipt patterns detected'
		});

		// Thread context
		if (raw.isReply || raw.isForward || (raw.threadLength && raw.threadLength > 1)) {
			result.push({
				key: 'threadContext',
				label: 'Thread Context',
				score: 0.7,
				description: raw.isReply
					? 'Part of an ongoing conversation'
					: raw.isForward
						? 'Forwarded message'
						: `Thread with ${raw.threadLength} messages`
			});
		}

		// Attachments signal
		if (raw.hasAttachments) {
			result.push({
				key: 'attachments',
				label: 'Has Attachments',
				score: 0.6,
				description: 'Email contains attachments'
			});
		}

		return result;
	}

	$: parsedSignals = parseSignals(signals);
	$: signalCount = parsedSignals.length;
</script>

<div class="border border-bg-tertiary rounded-lg overflow-hidden">
	<!-- Header (clickable to toggle) -->
	<button
		class="w-full flex items-center justify-between p-3 bg-bg-secondary hover:bg-bg-tertiary/50 transition-colors text-left"
		on:click={() => (isExpanded = !isExpanded)}
		aria-expanded={isExpanded}
	>
		<div class="flex items-center gap-2">
			<Icon name="BarChart2" size={16} />
			<span class="text-sm font-medium text-text-primary">Signals</span>
			<span class="text-xs bg-bg-tertiary text-text-secondary px-1.5 py-0.5 rounded-full">
				{signalCount}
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
		<div transition:slide={{ duration: 200 }} class="border-t border-bg-tertiary p-3">
			{#if parsedSignals.length === 0}
				<p class="text-sm text-text-muted text-center py-2">
					No signals extracted for this email.
				</p>
			{:else}
				<div class="space-y-3">
					{#each parsedSignals as signal}
						<SignalBar
							name={signal.label}
							score={signal.score}
							description={signal.description}
						/>
					{/each}
				</div>

				<!-- Legend -->
				<div class="mt-4 pt-3 border-t border-bg-tertiary">
					<p class="text-xs text-text-muted">
						<Icon name="Lightbulb" size={14} class="inline-block mr-1" /> Hover over a signal bar to see what it means.
					</p>
				</div>
			{/if}
		</div>
	{/if}
</div>
