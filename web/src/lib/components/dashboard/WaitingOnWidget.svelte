<script lang="ts">
	import { goto } from '$app/navigation';
	import { Card, Button, Icon } from '$lib/components/ui';
	import { toast } from '$lib/stores';
	import type { ClassifiedMessage } from '$lib/types/api';

	export let messages: ClassifiedMessage[] = [];
	export let maxItems = 5;

	$: displayMessages = messages.slice(0, maxItems);
	$: hasMore = messages.length > maxItems;

	function getDaysWaiting(dateStr: string): number {
		const date = new Date(dateStr);
		const now = new Date();
		const diffMs = now.getTime() - date.getTime();
		return Math.floor(diffMs / (1000 * 60 * 60 * 24));
	}

	// Get urgency indicator based on days waiting
	function getUrgencyClass(days: number): string {
		if (days >= 7) return 'text-accent-red';
		if (days >= 3) return 'text-accent-amber';
		return 'text-text-muted';
	}

	// Handle nudge - navigate to message with reply intent
	function handleNudge(message: ClassifiedMessage) {
		const recipients =
			message.toRecipients
				?.map((r) => r.emailAddress?.name || r.emailAddress?.address)
				.join(', ') || 'recipient';

		// Navigate to message page with reply intent
		goto(`/messages/${message.id}?action=reply`);

		// Show a helpful toast
		toast.info(`Nudging ${recipients}`, {
			description: 'Opening message to send a follow-up'
		});
	}

	// View message without reply intent
	function handleViewMessage(message: ClassifiedMessage) {
		goto(`/messages/${message.id}`);
	}
</script>

<Card padding="none">
	<div class="p-4 border-b border-bg-tertiary dark:border-dark-border">
		<div class="flex items-center justify-between">
			<h2
				class="font-semibold text-text-primary dark:text-dark-text-primary flex items-center gap-2"
			>
				<Icon name="Clock" size={16} class="text-accent-blue" />
				<span>Waiting On</span>
				{#if messages.length > 0}
					<span class="px-1.5 py-0.5 text-xs rounded-full bg-accent-blue/10 text-accent-blue">
						{messages.length}
					</span>
				{/if}
			</h2>
			{#if hasMore}
				<a href="/search?tag=waiting_on" class="text-sm text-accent-blue hover:underline">
					View all
				</a>
			{/if}
		</div>
	</div>

	{#if displayMessages.length === 0}
		<div class="p-8 text-center">
			<Icon
				name="MailOpen"
				size={32}
				class="text-text-muted dark:text-dark-text-muted mx-auto mb-2"
			/>
			<p class="text-text-muted dark:text-dark-text-muted text-sm">Not waiting on anything</p>
		</div>
	{:else}
		<div class="divide-y divide-bg-tertiary dark:divide-dark-border">
			{#each displayMessages as message (message.id)}
				{@const daysWaiting = getDaysWaiting(message.receivedDateTime)}
				{@const recipients =
					message.toRecipients
						?.map((r) => r.emailAddress?.name || r.emailAddress?.address)
						.join(', ') || 'Unknown'}
				{@const urgencyClass = getUrgencyClass(daysWaiting)}
				<div
					class="p-3 flex items-center gap-3 hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors group"
				>
					<button class="flex-1 min-w-0 text-left" on:click={() => handleViewMessage(message)}>
						<p class="text-sm font-medium text-text-primary dark:text-dark-text-primary truncate">
							{recipients}
						</p>
						<p class="text-xs text-text-secondary dark:text-dark-text-secondary truncate">
							{message.subject}
						</p>
						<p class="text-xs mt-0.5 {urgencyClass}">
							{#if daysWaiting === 0}
								Sent today
							{:else if daysWaiting === 1}
								1 day ago
							{:else}
								{daysWaiting} days ago
								{#if daysWaiting >= 7}
									<span class="text-accent-red">⚠️</span>
								{/if}
							{/if}
						</p>
					</button>
					<Button
						variant="ghost"
						size="sm"
						class="opacity-0 group-hover:opacity-100 transition-opacity"
						on:click={() => handleNudge(message)}
					>
						<Icon name="Reply" size={14} class="mr-1" />
						Nudge
					</Button>
				</div>
			{/each}
		</div>
	{/if}
</Card>
