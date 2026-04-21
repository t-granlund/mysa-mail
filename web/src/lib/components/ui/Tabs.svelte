<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { Tab } from '$types';

	export let tabs: Tab[] = [];
	export let activeTab = '';

	const dispatch = createEventDispatcher<{
		change: string;
	}>();

	let tabElements: HTMLButtonElement[] = [];

	$: if (!activeTab && tabs.length > 0) {
		activeTab = tabs[0].id;
	}

	function selectTab(tab: Tab) {
		if (tab.disabled) return;
		activeTab = tab.id;
		dispatch('change', activeTab);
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
			case 'Home':
				event.preventDefault();
				nextIndex = 0;
				break;
			case 'End':
				event.preventDefault();
				nextIndex = tabs.length - 1;
				break;
			default:
				return;
		}

		// Skip disabled tabs
		while (tabs[nextIndex]?.disabled && nextIndex !== index) {
			if (event.key === 'ArrowLeft' || event.key === 'Home') {
				nextIndex = nextIndex > 0 ? nextIndex - 1 : tabs.length - 1;
			} else {
				nextIndex = nextIndex < tabs.length - 1 ? nextIndex + 1 : 0;
			}
		}

		tabElements[nextIndex]?.focus();
		selectTab(tabs[nextIndex]);
	}
</script>

<div class="flex flex-col">
	<!-- Tab list -->
	<div
		role="tablist"
		class="flex gap-1 border-b border-bg-tertiary dark:border-dark-border"
		aria-label="Tabs"
	>
		{#each tabs as tab, index}
			<button
				bind:this={tabElements[index]}
				role="tab"
				id="tab-{tab.id}"
				aria-selected={activeTab === tab.id}
				aria-controls="panel-{tab.id}"
				tabindex={activeTab === tab.id ? 0 : -1}
				disabled={tab.disabled}
				class="relative px-4 py-2.5 text-sm font-medium transition-colors
					   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-inset
					   {tab.disabled ? 'text-text-muted dark:text-dark-text-muted cursor-not-allowed' : ''}
					   {activeTab === tab.id
						? 'text-accent-blue'
						: 'text-text-secondary dark:text-dark-text-secondary hover:text-text-primary dark:hover:text-dark-text-primary'}"
				on:click={() => selectTab(tab)}
				on:keydown={(e) => handleKeydown(e, index)}
			>
				<span class="flex items-center gap-2">
					{#if tab.icon}
						<span aria-hidden="true">{tab.icon}</span>
					{/if}
					{tab.label}
					{#if tab.badge !== undefined}
						<span
							class="px-1.5 py-0.5 text-xs rounded-full
								   {activeTab === tab.id
									? 'bg-accent-blue/10 text-accent-blue'
									: 'bg-bg-tertiary dark:bg-dark-surface-tertiary text-text-muted dark:text-dark-text-muted'}"
						>
							{tab.badge}
						</span>
					{/if}
				</span>

				<!-- Active indicator -->
				{#if activeTab === tab.id}
					<span
						class="absolute bottom-0 left-0 right-0 h-0.5 bg-accent-blue rounded-t-full"
					></span>
				{/if}
			</button>
		{/each}
	</div>

	<!-- Tab panel (uses default slot with activeTab context) -->
	<div
		id="panel-{activeTab}"
		role="tabpanel"
		aria-labelledby="tab-{activeTab}"
		tabindex={0}
		class="mt-4 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-inset rounded-lg"
	>
		<slot {activeTab} />
	</div>
</div>
