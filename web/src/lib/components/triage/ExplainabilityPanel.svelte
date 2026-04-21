<script lang="ts">
	import { Icon } from '$lib/components/ui';
	import type { Classification } from '$lib/types/api';

	export let classification: Classification;

	// Format signal names nicely
	function formatSignalName(key: string): string {
		return key
			.replace(/([A-Z])/g, ' $1')
			.replace(/_/g, ' ')
			.replace(/^./, (s) => s.toUpperCase())
			.trim();
	}

	$: signals = classification.signals || {};
	$: signalEntries = Object.entries(signals).filter(([_, v]) => v !== undefined && v !== null);
	$: matchedRules = classification.matchedRules || [];
</script>

<div class="space-y-4">
	<!-- Reason -->
	{#if classification.reasonText}
		<div>
			<h4 class="text-xs font-medium text-text-muted uppercase tracking-wider mb-2">
				Why this classification?
			</h4>
			<p class="text-sm text-text-primary">{classification.reasonText}</p>
		</div>
	{/if}

	<!-- Matched Rules -->
	{#if matchedRules.length > 0}
		<div>
			<h4 class="text-xs font-medium text-text-muted uppercase tracking-wider mb-2">
				Matched Rules
			</h4>
			<ul class="space-y-1">
				{#each matchedRules as rule}
					<li class="flex items-center gap-2 text-sm">
						<span class="text-accent-blue"><Icon name="FileText" size={16} /></span>
						<span class="text-text-primary">{rule}</span>
						<a href="/rules" class="text-xs text-accent-blue hover:underline ml-auto">
							Edit
						</a>
					</li>
				{/each}
			</ul>
		</div>
	{/if}

	<!-- Signals -->
	{#if signalEntries.length > 0}
		<div>
			<h4 class="text-xs font-medium text-text-muted uppercase tracking-wider mb-2">
				Signals Detected
			</h4>
			<div class="space-y-1.5">
				{#each signalEntries as [key, value]}
					<div class="flex items-center justify-between text-sm">
						<span class="text-text-secondary">{formatSignalName(key)}</span>
						<span class="text-text-primary font-mono text-xs">
							{#if Array.isArray(value)}
								{value.join(', ')}
							{:else if typeof value === 'boolean'}
								{value ? '✓' : '✗'}
							{:else}
								{value}
							{/if}
						</span>
					</div>
				{/each}
			</div>
		</div>
	{/if}

	<!-- Reason Code -->
	{#if classification.reasonCode}
		<div class="pt-2 border-t border-bg-tertiary">
			<span class="text-xs text-text-muted">
				Classification method: 
				<span class="font-mono">{classification.reasonCode}</span>
			</span>
		</div>
	{/if}
</div>
