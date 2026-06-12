<script lang="ts">
	import { Icon } from '$lib/components/ui';
	import type { SubscriptionFrequency } from '$lib/types/api';

	export let frequency: SubscriptionFrequency;
	export let messageCount: number = 0;

	// Determine intensity based on monthly message count
	function getIntensity(count: number): 'low' | 'medium' | 'high' {
		if (count < 5) return 'low';
		if (count <= 15) return 'medium';
		return 'high';
	}

	const intensityClasses = {
		low: 'bg-accent-green/10 text-accent-green border-accent-green/20',
		medium: 'bg-accent-amber/10 text-accent-amber border-accent-amber/20',
		high: 'bg-accent-red/10 text-accent-red border-accent-red/20'
	};

	const frequencyLabels: Record<SubscriptionFrequency, string> = {
		daily: 'Daily',
		weekly: 'Weekly',
		monthly: 'Monthly',
		sporadic: 'Sporadic',
		unknown: 'Unknown'
	};

	const frequencyIcons: Record<SubscriptionFrequency, string> = {
		daily: 'Mail',
		weekly: 'Mailbox',
		monthly: 'Calendar',
		sporadic: 'MailQuestion',
		unknown: 'HelpCircle'
	};

	$: intensity = getIntensity(messageCount);
	$: label = messageCount > 0 ? `${messageCount}/mo` : frequencyLabels[frequency];
</script>

<span
	class="inline-flex items-center gap-1.5 px-2 py-0.5 text-xs font-medium rounded-full border {intensityClasses[
		intensity
	]}"
	title="{messageCount} emails in last 30 days"
>
	<span aria-hidden="true" class="text-ink-secondary"
		><Icon name={frequencyIcons[frequency]} size={12} strokeWidth={1.5} /></span
	>
	{label}
</span>
