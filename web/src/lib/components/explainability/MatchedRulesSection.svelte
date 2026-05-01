<script lang="ts">
	/**
	 * MatchedRulesSection - Collapsible section showing matched classification rules
	 * Displays rule name, type, match details, and confidence contribution
	 */
	import { slide } from 'svelte/transition';
	import { Icon } from '$lib/components/ui';

	export let matchedRules: string[] = [];
	export let defaultExpanded = true;

	let isExpanded = defaultExpanded;

	// Rule type icons and colors
	const ruleTypeConfig: Record<string, { icon: string; color: string }> = {
		domain: { icon: 'Globe', color: 'text-accent-blue' },
		header: { icon: 'FileText', color: 'text-accent-purple' },
		subject: { icon: 'Type', color: 'text-accent-amber' },
		body: { icon: 'FileText', color: 'text-accent-green' },
		sender: { icon: 'User', color: 'text-accent-pink' },
		attachment: { icon: 'Paperclip', color: 'text-accent-red' },
		default: { icon: 'FileText', color: 'text-text-secondary' }
	};

	// Parse rule string to extract details (mock implementation)
	function parseRule(rule: string): {
		name: string;
		type: string;
		detail: string;
		confidence: number;
	} {
		// Try to infer rule type from the rule name
		let type = 'default';
		let detail = rule;

		if (rule.toLowerCase().includes('domain')) {
			type = 'domain';
			const domainMatch = rule.match(/[a-zA-Z0-9-]+\.[a-zA-Z]{2,}/);
			if (domainMatch) {
				detail = `Sender domain matches ${domainMatch[0]}`;
			}
		} else if (rule.toLowerCase().includes('subject')) {
			type = 'subject';
			detail = 'Subject line pattern matched';
		} else if (rule.toLowerCase().includes('sender') || rule.toLowerCase().includes('from')) {
			type = 'sender';
			detail = 'Sender address matched';
		} else if (rule.toLowerCase().includes('header')) {
			type = 'header';
			detail = 'Email header matched';
		} else if (rule.toLowerCase().includes('attachment')) {
			type = 'attachment';
			detail = 'Attachment criteria matched';
		}

		return {
			name: rule,
			type,
			detail,
			confidence: 0.9 + Math.random() * 0.1 // Mock confidence contribution
		};
	}

	$: parsedRules = matchedRules.map(parseRule);
</script>

<div class="border border-bg-tertiary rounded-lg overflow-hidden">
	<!-- Header (clickable to toggle) -->
	<button
		class="w-full flex items-center justify-between p-3 bg-bg-secondary hover:bg-bg-tertiary/50 transition-colors text-left"
		on:click={() => (isExpanded = !isExpanded)}
		aria-expanded={isExpanded}
	>
		<div class="flex items-center gap-2">
			<Icon name="FileText" size={16} />
			<span class="text-sm font-medium text-text-primary">Matched Rules</span>
			<span class="text-xs bg-bg-tertiary text-text-secondary px-1.5 py-0.5 rounded-full">
				{matchedRules.length}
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
			{#if parsedRules.length === 0}
				<div class="p-4 text-sm text-text-muted text-center">
					No specific rules matched — using default classification.
				</div>
			{:else}
				<ul class="divide-y divide-bg-tertiary">
					{#each parsedRules as rule}
						<li class="p-3 hover:bg-bg-primary/50 transition-colors">
							<div class="flex items-start gap-3">
								<!-- Rule Type Icon -->
								<span
									class="flex-shrink-0 {ruleTypeConfig[rule.type]?.color ||
										ruleTypeConfig.default.color}"
									title="{rule.type} rule"
								>
									<Icon
										name={ruleTypeConfig[rule.type]?.icon || ruleTypeConfig.default.icon}
										size={18}
									/>
								</span>

								<div class="flex-1 min-w-0">
									<!-- Rule Name -->
									<p class="text-sm font-medium text-text-primary truncate">
										{rule.name}
									</p>

									<!-- Match Detail -->
									<p class="text-xs text-text-secondary mt-0.5">
										{rule.detail}
									</p>

									<!-- Confidence contribution -->
									<div class="flex items-center gap-2 mt-2">
										<div class="flex-1 h-1 bg-bg-tertiary rounded-full overflow-hidden max-w-24">
											<div
												class="h-full bg-accent-green rounded-full"
												style="width: {rule.confidence * 100}%"
											></div>
										</div>
										<span class="text-xs text-text-muted">
											+{(rule.confidence * 100).toFixed(0)}% confidence
										</span>
									</div>
								</div>

								<!-- Edit Rule Link -->
								<a href="/rules" class="text-xs text-accent-blue hover:underline flex-shrink-0">
									Edit
								</a>
							</div>
						</li>
					{/each}
				</ul>
			{/if}
		</div>
	{/if}
</div>
