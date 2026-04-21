<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Icon } from '$lib/components/ui';
	import type { SubscriptionStatus } from '$lib/types/api';

	export let activeTab: SubscriptionStatus = 'pending';
	export let counts: { pending: number; kept: number; unsubscribed: number } = {
		pending: 0,
		kept: 0,
		unsubscribed: 0
	};

	const dispatch = createEventDispatcher<{ change: SubscriptionStatus }>();

	type TabConfig = {
		id: SubscriptionStatus;
		label: string;
		icon: string;
	};

	const tabs: TabConfig[] = [
		{ id: 'pending', label: 'Pending Review', icon: 'Clock' },
		{ id: 'kept', label: 'Kept', icon: 'Check' },
		{ id: 'unsubscribed', label: 'Unsubscribed', icon: 'Trash2' }
	];

	function selectTab(tabId: SubscriptionStatus) {
		activeTab = tabId;
		dispatch('change', tabId);
	}

	function getCount(tabId: SubscriptionStatus): number {
		return counts[tabId as keyof typeof counts] ?? 0;
	}

	function handleKeydown(event: KeyboardEvent, index: number) {
		let nextIndex = index;

		switch (event.key) {
			case 'ArrowLeft':
				event.preventDefault();
				nextIndex = index > 0 ? index - 1 : tabs.length - 1;
				break;
			case 'ArrowRight':
				event.preventDefault();
				nextIndex = index < tabs.length - 1 ? index + 1 : 0;
				break;
			default:
				return;
		}

		selectTab(tabs[nextIndex].id);
	}
</script>

<div role="tablist" class="flex gap-1 border-b border-bg-tertiary" aria-label="Subscription status tabs">
	{#each tabs as tab, index}
		{@const count = getCount(tab.id)}
		{@const isActive = activeTab === tab.id}
		<button
			role="tab"
			id="tab-{tab.id}"
			aria-selected={isActive}
			aria-controls="panel-{tab.id}"
			tabindex={isActive ? 0 : -1}
			class="relative px-4 py-2.5 text-sm font-medium transition-colors
				   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-inset
				   {isActive ? 'text-accent-blue' : 'text-text-secondary hover:text-text-primary'}"
			on:click={() => selectTab(tab.id)}
			on:keydown={(e) => handleKeydown(e, index)}
		>
			<span class="flex items-center gap-2">
				<Icon name={tab.icon} size={16} />
				{tab.label}
				<span
					class="px-1.5 py-0.5 text-xs rounded-full
						   {isActive
							? 'bg-accent-blue/10 text-accent-blue'
							: 'bg-bg-tertiary text-text-muted'}"
				>
					{count}
				</span>
			</span>

			<!-- Active indicator -->
			{#if isActive}
				<span class="absolute bottom-0 left-0 right-0 h-0.5 bg-accent-blue rounded-t-full"></span>
			{/if}
		</button>
	{/each}
</div>
