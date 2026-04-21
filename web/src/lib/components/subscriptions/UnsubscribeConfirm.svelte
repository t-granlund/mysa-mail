<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Modal, Button, Icon } from '$lib/components/ui';
	import type { SubscriptionCard } from '$lib/types/api';

	export let open = false;
	export let subscription: SubscriptionCard | null = null;
	export let loading = false;

	const dispatch = createEventDispatcher<{
		confirm: void;
		cancel: void;
	}>();

	// Determine unsubscribe method
	function getUnsubscribeMethod(sub: SubscriptionCard | null): { method: string; description: string; icon: string } {
		if (!sub) {
			return { method: 'unknown', description: 'Unknown method', icon: '❓' };
		}

		if (sub.unsubscribeLink) {
			return {
				method: 'link',
				description: 'We\'ll click the unsubscribe link in the email',
				icon: 'Link'
			};
		}

		return {
			method: 'manual',
			description: 'Manual unsubscribe required - no automated link found',
			icon: '✋'
		};
	}

	// Get risk warnings
	function getRiskWarnings(sub: SubscriptionCard | null): string[] {
		const warnings: string[] = [];
		if (!sub) return warnings;

		if (!sub.unsubscribeLink) {
			warnings.push('No unsubscribe link found - you may need to unsubscribe manually');
		}
		if (sub.frequency === 'daily' && sub.messageCount > 20) {
			warnings.push('This is a high-volume sender - are you sure you want to unsubscribe?');
		}
		if (sub.suggestedAction === 'keep') {
			warnings.push('AI suggests keeping this subscription - you might find it valuable');
		}
		return warnings;
	}

	$: unsubMethod = getUnsubscribeMethod(subscription);
	$: riskWarnings = getRiskWarnings(subscription);

	function handleConfirm() {
		dispatch('confirm');
	}

	function handleCancel() {
		open = false;
		dispatch('cancel');
	}
</script>

<Modal {open} title="Unsubscribe Confirmation" danger on:close={handleCancel}>
	{#if subscription}
		<div class="space-y-4">
			<!-- Subscription info -->
			<div class="flex items-start gap-3 p-3 bg-bg-secondary rounded-lg">
				<Icon name="Newspaper" size={28} />
				<div class="flex-1 min-w-0">
					<p class="font-semibold text-text-primary truncate">{subscription.sender}</p>
					<p class="text-sm text-text-secondary truncate">{subscription.senderEmail}</p>
					<p class="text-xs text-text-muted mt-1">
						{subscription.messageCount} emails in the last 30 days
					</p>
				</div>
			</div>

			<!-- Unsubscribe method -->
			<div class="p-3 bg-accent-blue/5 border border-accent-blue/20 rounded-lg">
				<div class="flex items-center gap-2">
					<span class="text-lg" aria-hidden="true">{unsubMethod.icon}</span>
					<div>
						<p class="font-medium text-text-primary">Unsubscribe Method</p>
						<p class="text-sm text-text-secondary">{unsubMethod.description}</p>
					</div>
				</div>
			</div>

			<!-- Risk warnings -->
			{#if riskWarnings.length > 0}
				<div class="p-3 bg-accent-amber/5 border border-accent-amber/20 rounded-lg space-y-2">
					<p class="font-medium text-accent-amber flex items-center gap-1.5">
						<span aria-hidden="true">⚠️</span>
						Things to consider
					</p>
					<ul class="space-y-1">
						{#each riskWarnings as warning}
							<li class="text-sm text-text-secondary flex items-start gap-2">
								<span class="text-accent-amber">•</span>
								{warning}
							</li>
						{/each}
					</ul>
				</div>
			{/if}

			<!-- Confirmation text -->
			<p class="text-sm text-text-secondary">
				Are you sure you want to unsubscribe from <strong>{subscription.sender}</strong>?
				This action cannot be easily undone.
			</p>
		</div>
	{/if}

	<svelte:fragment slot="footer">
		<Button variant="ghost" on:click={handleCancel} disabled={loading}>
			Cancel
		</Button>
		<Button variant="danger" on:click={handleConfirm} {loading}>
			Unsubscribe
		</Button>
	</svelte:fragment>
</Modal>
