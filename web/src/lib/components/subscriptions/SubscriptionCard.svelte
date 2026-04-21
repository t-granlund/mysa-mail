<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Card, Checkbox, Icon } from '$lib/components/ui';
	import FrequencyBadge from './FrequencyBadge.svelte';
	import SuggestedAction from './SuggestedAction.svelte';
	import type { SubscriptionCard as SubscriptionCardType } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let subscription: SubscriptionCardType;
	export let selected = false;
	export let showActions = true;

	const dispatch = createEventDispatcher<{
		keep: void;
		unsubscribe: void;
		createRule: void;
		select: { selected: boolean };
	}>();

	// Risk indicators for unsubscribing
	function getRiskNotes(sub: SubscriptionCardType): string[] {
		const notes: string[] = [];
		if (!sub.unsubscribeLink) {
			notes.push('No unsubscribe link found - may require manual action');
		}
		if (sub.frequency === 'daily' && sub.messageCount > 20) {
			notes.push('High volume sender - might be important');
		}
		return notes;
	}

	$: domain = subscription.domain || extractDomain(subscription.senderEmail);
	$: timeAgo = formatRelativeTime(new Date(subscription.lastReceived));
	$: riskNotes = getRiskNotes(subscription);

	function extractDomain(email: string): string {
		const match = email.match(/@([^@]+)$/);
		return match ? match[1] : email;
	}

	function handleCheckChange(e: CustomEvent<boolean>) {
		dispatch('select', { selected: e.detail });
	}
</script>

<Card hoverable={false} padding="none" selected={selected}>
	<div class="p-4">
		<!-- Header: Checkbox + Sender Info -->
		<div class="flex items-start gap-3">
			{#if showActions}
				<!-- svelte-ignore a11y-click-events-have-key-events -->
				<!-- svelte-ignore a11y-no-static-element-interactions -->
				<div class="pt-0.5" on:click|stopPropagation>
					<Checkbox checked={selected} on:change={handleCheckChange} />
				</div>
			{/if}

			<div class="flex-1 min-w-0">
				<!-- Sender Name & Domain -->
				<div class="flex items-center gap-2 flex-wrap">
					<h3 class="font-semibold text-text-primary truncate">
						{subscription.sender}
					</h3>
					<span class="text-xs text-text-muted bg-bg-secondary px-1.5 py-0.5 rounded">
						{domain}
					</span>
				</div>

				<!-- Email address -->
				<p class="text-sm text-text-secondary truncate" title={subscription.senderEmail}>
					{subscription.senderEmail}
				</p>
			</div>
		</div>

		<!-- Stats Row -->
		<div class="flex items-center gap-3 mt-3 flex-wrap">
			<FrequencyBadge 
				frequency={subscription.frequency} 
				messageCount={subscription.messageCount} 
			/>
			<span class="text-xs text-text-muted">Last received: {timeAgo}</span>
		</div>

		<!-- Example Subjects -->
		<div class="mt-3 space-y-1">
			<p class="text-xs text-text-muted uppercase tracking-wide">Recent emails:</p>
			<ul class="space-y-1">
				{#each subscription.exampleSubjects.slice(0, 3) as subject}
					<li class="text-sm text-text-secondary truncate pl-2 border-l-2 border-bg-tertiary" title={subject}>
						{subject}
					</li>
				{/each}
			</ul>
		</div>

		<!-- AI Suggestion -->
		<div class="mt-3">
			<SuggestedAction action={subscription.suggestedAction} />
		</div>

		<!-- Risk Notes -->
		{#if riskNotes.length > 0}
			<div class="mt-3 p-2 bg-accent-amber/5 border border-accent-amber/20 rounded-lg">
				{#each riskNotes as note}
					<p class="text-xs text-accent-amber flex items-start gap-1.5">
						<span aria-hidden="true">⚠️</span>
						{note}
					</p>
				{/each}
			</div>
		{/if}

		<!-- Actions -->
		{#if showActions}
			<div class="flex items-center gap-2 mt-4 pt-3 border-t border-bg-tertiary">
				<button
					on:click={() => dispatch('keep')}
					class="flex-1 px-3 py-2.5 min-h-[44px] text-sm font-medium rounded-lg
						   bg-accent-green/10 text-accent-green hover:bg-accent-green/20
						   transition-colors flex items-center justify-center"
				>
					Keep
				</button>
				<button
					on:click={() => dispatch('unsubscribe')}
					class="flex-1 px-3 py-2.5 min-h-[44px] text-sm font-medium rounded-lg
						   bg-accent-red/10 text-accent-red hover:bg-accent-red/20
						   transition-colors flex items-center justify-center"
				>
					Unsubscribe
				</button>
				<button
					on:click={() => dispatch('createRule')}
					class="px-3 min-w-[44px] min-h-[44px] text-sm font-medium rounded-lg
						   bg-bg-secondary text-text-secondary hover:bg-bg-tertiary hover:text-text-primary
						   transition-colors flex items-center justify-center"
					title="Create custom rule"
					aria-label="Create custom rule"
				>
					<Icon name="Settings" size={18} strokeWidth={1.5} />
				</button>
			</div>
		{/if}
	</div>
</Card>
