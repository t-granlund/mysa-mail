<script lang="ts">
	import { Card } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import EmailListItem from './EmailListItem.svelte';
	import type { ClassifiedMessage } from '$lib/types/api';

	export let messages: ClassifiedMessage[] = [];
	export let maxItems = 5;

	$: displayMessages = messages.slice(0, maxItems);
	$: hasMore = messages.length > maxItems;
</script>

<Card padding="none">
	<div class="p-4 border-b border-bg-tertiary">
		<div class="flex items-center justify-between">
			<h2 class="font-semibold text-text-primary flex items-center gap-2">
				<Icon name="Target" size={16} class="text-semantic-warning" />
				<span>Action Required</span>
				{#if messages.length > 0}
					<span class="px-1.5 py-0.5 text-xs rounded-full bg-accent-amber/10 text-accent-amber">
						{messages.length}
					</span>
				{/if}
			</h2>
			{#if hasMore}
				<a href="/inbox?tag=action_required" class="text-sm text-accent-blue hover:underline">
					View all
				</a>
			{/if}
		</div>
	</div>

	{#if displayMessages.length === 0}
		<div class="p-8 text-center">
			<Icon name="CheckCircle" size={32} class="text-ink-muted block mb-2" />
			<p class="text-text-muted text-sm">No action items</p>
		</div>
	{:else}
		<div class="divide-y divide-bg-tertiary">
			{#each displayMessages as message (message.id)}
				<EmailListItem {message} />
			{/each}
		</div>
	{/if}
</Card>
