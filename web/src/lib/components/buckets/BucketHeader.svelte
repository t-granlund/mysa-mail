<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Button, Icon } from '$lib/components/ui';

	export let name: string;
	export let icon: string;
	export let color: string;
	export let description: string = '';
	export let totalCount: number = 0;
	export let unreadCount: number = 0;

	const dispatch = createEventDispatcher<{
		markAllRead: void;
		refresh: void;
		filterToggle: void;
	}>();
</script>

<div
	class="bg-white dark:bg-dark-surface-secondary border-b border-bg-tertiary dark:border-dark-border"
>
	<div class="px-6 py-4">
		<div class="flex items-start gap-4">
			<!-- Color bar + Icon -->
			<div class="flex items-center gap-3">
				<div class="w-1.5 h-12 rounded-full {color}"></div>
				<span class="text-4xl text-ink-secondary"
					><Icon name={icon} size={40} strokeWidth={1.5} /></span
				>
			</div>

			<!-- Title & Meta -->
			<div class="flex-1">
				<div class="flex items-center gap-3">
					<h1 class="text-2xl font-bold text-text-primary">{name}</h1>
					{#if unreadCount > 0}
						<span class="px-2.5 py-0.5 text-sm font-medium rounded-full bg-accent-blue text-white">
							{unreadCount} unread
						</span>
					{/if}
				</div>

				{#if description}
					<p class="text-text-muted mt-1">{description}</p>
				{/if}

				<p class="text-sm text-text-secondary mt-1">
					{totalCount.toLocaleString()}
					{totalCount === 1 ? 'message' : 'messages'}
				</p>
			</div>

			<!-- Actions -->
			<div class="flex items-center gap-2">
				<!-- Filter toggle -->
				<button
					on:click={() => dispatch('filterToggle')}
					class="p-2 rounded-lg text-text-secondary hover:text-text-primary hover:bg-bg-secondary transition-colors"
					title="Toggle filters"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
						/>
					</svg>
				</button>

				<!-- Refresh -->
				<button
					on:click={() => dispatch('refresh')}
					class="p-2 rounded-lg text-text-secondary hover:text-text-primary hover:bg-bg-secondary transition-colors"
					title="Refresh (r)"
				>
					<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
						/>
					</svg>
				</button>

				<!-- Mark all read -->
				{#if unreadCount > 0}
					<Button variant="ghost" size="sm" on:click={() => dispatch('markAllRead')}>
						✓ Mark all read
					</Button>
				{/if}
			</div>
		</div>
	</div>
</div>
