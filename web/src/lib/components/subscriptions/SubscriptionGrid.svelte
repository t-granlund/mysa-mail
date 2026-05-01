<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import SubscriptionCard from './SubscriptionCard.svelte';
	import { Icon } from '$lib/components/ui';
	import type { SubscriptionCard as SubscriptionCardType } from '$lib/types/api';

	export let subscriptions: SubscriptionCardType[] = [];
	export let selectedIds: Set<string> = new Set();
	export let showActions = true;

	const dispatch = createEventDispatcher<{
		keep: { subscription: SubscriptionCardType };
		unsubscribe: { subscription: SubscriptionCardType };
		createRule: { subscription: SubscriptionCardType };
		selectionChange: { selectedIds: Set<string> };
	}>();

	function handleSelect(subscription: SubscriptionCardType, selected: boolean) {
		const newSet = new Set(selectedIds);
		if (selected) {
			newSet.add(subscription.id);
		} else {
			newSet.delete(subscription.id);
		}
		selectedIds = newSet;
		dispatch('selectionChange', { selectedIds: newSet });
	}

	function handleKeep(subscription: SubscriptionCardType) {
		dispatch('keep', { subscription });
	}

	function handleUnsubscribe(subscription: SubscriptionCardType) {
		dispatch('unsubscribe', { subscription });
	}

	function handleCreateRule(subscription: SubscriptionCardType) {
		dispatch('createRule', { subscription });
	}
</script>

{#if subscriptions.length === 0}
	<div class="flex flex-col items-center justify-center py-16 text-center">
		<Icon name="Inbox" size={56} class="text-ink-muted mb-4" />
		<h3 class="text-lg font-medium text-text-primary mb-2">No subscriptions here</h3>
		<p class="text-text-secondary max-w-sm">
			Looks like this tab is empty. Check out the other tabs or wait for new subscriptions to be
			detected.
		</p>
	</div>
{:else}
	<div class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
		{#each subscriptions as subscription (subscription.id)}
			<SubscriptionCard
				{subscription}
				selected={selectedIds.has(subscription.id)}
				{showActions}
				on:select={(e) => handleSelect(subscription, e.detail.selected)}
				on:keep={() => handleKeep(subscription)}
				on:unsubscribe={() => handleUnsubscribe(subscription)}
				on:createRule={() => handleCreateRule(subscription)}
			/>
		{/each}
	</div>
{/if}
