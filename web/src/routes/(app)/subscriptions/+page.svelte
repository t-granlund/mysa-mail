<script lang="ts">
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import {
		SubscriptionTabs,
		SubscriptionStats,
		SubscriptionGrid,
		BulkActions,
		UnsubscribeConfirm
	} from '$lib/components/subscriptions';
	import {
		keepSubscription,
		unsubscribe,
		bulkUpdateSubscriptions
	} from '$lib/api/endpoints/subscriptions';
	import type { SubscriptionCard, SubscriptionStatus } from '$lib/types/api';
	import type { SubscriptionsPageData } from './+page';
	import { toast } from '$lib/stores/toasts';
	import { Icon } from '$lib/components/ui';

	export let data: SubscriptionsPageData;

	// State
	let activeTab: SubscriptionStatus = 'pending';
	let selectedIds: Set<string> = new Set();
	let unsubscribeModalOpen = false;
	let subscriptionToUnsubscribe: SubscriptionCard | null = null;
	let loading = false;
	let bulkLoading = false;

	// Compute filtered subscriptions based on active tab
	$: filteredSubscriptions = data.subscriptions.filter((sub) => {
		if (activeTab === 'pending') {
			return sub.status === 'pending' || sub.status === 'review';
		}
		return sub.status === activeTab;
	});

	// Compute counts for tabs
	$: counts = {
		pending: data.subscriptions.filter((s) => s.status === 'pending' || s.status === 'review')
			.length,
		kept: data.subscriptions.filter((s) => s.status === 'kept').length,
		unsubscribed: data.subscriptions.filter((s) => s.status === 'unsubscribed').length
	};

	// Calculate stats
	$: totalSubscriptions = data.subscriptions.length;
	$: emailsPerWeek = Math.round(
		data.subscriptions.reduce((sum, sub) => sum + (sub.messageCount ?? 0), 0) / 4
	);
	// Assume 30 seconds per email read - potential time saved by unsubscribing high-frequency senders
	$: potentialTimeSaved = Math.round(
		data.subscriptions
			.filter((s) => s.suggestedAction === 'unsubscribe')
			.reduce((sum, sub) => sum + (sub.messageCount ?? 0) * 0.5, 0)
	);

	// Handlers
	function handleTabChange(event: CustomEvent<SubscriptionStatus>) {
		activeTab = event.detail;
		selectedIds = new Set(); // Clear selection on tab change
	}

	function handleSelectionChange(event: CustomEvent<{ selectedIds: Set<string> }>) {
		selectedIds = event.detail.selectedIds;
	}

	async function handleKeep(event: CustomEvent<{ subscription: SubscriptionCard }>) {
		const sub = event.detail.subscription;
		try {
			loading = true;
			await keepSubscription(sub.id);
			// Update local state
			data.subscriptions = data.subscriptions.map((s) =>
				s.id === sub.id ? { ...s, status: 'kept' as SubscriptionStatus } : s
			);
			selectedIds.delete(sub.id);
			selectedIds = new Set(selectedIds);
			toast.success(`Kept: ${sub.sender}`, {
				description: 'You will continue to receive emails from this sender'
			});
		} catch (error) {
			console.error('Failed to keep subscription:', error);
			toast.error('Failed to keep subscription');
		} finally {
			loading = false;
		}
	}

	function handleUnsubscribe(event: CustomEvent<{ subscription: SubscriptionCard }>) {
		subscriptionToUnsubscribe = event.detail.subscription;
		unsubscribeModalOpen = true;
	}

	async function confirmUnsubscribe() {
		if (!subscriptionToUnsubscribe) return;

		const senderName = subscriptionToUnsubscribe.sender;
		try {
			loading = true;
			await unsubscribe(subscriptionToUnsubscribe.id);
			// Update local state
			data.subscriptions = data.subscriptions.map((s) =>
				s.id === subscriptionToUnsubscribe!.id
					? { ...s, status: 'unsubscribed' as SubscriptionStatus }
					: s
			);
			selectedIds.delete(subscriptionToUnsubscribe.id);
			selectedIds = new Set(selectedIds);
			unsubscribeModalOpen = false;
			subscriptionToUnsubscribe = null;
			toast.success(`Unsubscribed from ${senderName}`, {
				description: "You won't receive emails from this sender anymore"
			});
		} catch (error) {
			console.error('Failed to unsubscribe:', error);
			toast.error('Failed to unsubscribe', {
				description: 'Please try again later'
			});
		} finally {
			loading = false;
		}
	}

	function handleCreateRule(event: CustomEvent<{ subscription: SubscriptionCard }>) {
		const sub = event.detail.subscription;
		// Navigate to rules page with pre-filled subscription data
		const params = new URLSearchParams({
			new: 'true',
			sender: sub.senderEmail ?? '',
			domain: sub.domain ?? ''
		});
		goto(`/rules?${params.toString()}`);
	}

	async function handleBulkUnsubscribe() {
		if (selectedIds.size === 0) return;

		const count = selectedIds.size;
		try {
			bulkLoading = true;
			await bulkUpdateSubscriptions(Array.from(selectedIds), 'unsubscribed');
			// Update local state
			data.subscriptions = data.subscriptions.map((s) =>
				selectedIds.has(s.id) ? { ...s, status: 'unsubscribed' as SubscriptionStatus } : s
			);
			selectedIds = new Set();
			toast.success(`Unsubscribed from ${count} sender${count !== 1 ? 's' : ''}`, {
				description: 'Your inbox will be cleaner now'
			});
		} catch (error) {
			console.error('Failed to bulk unsubscribe:', error);
			toast.error('Failed to unsubscribe', {
				description: 'Some subscriptions may not have been updated'
			});
		} finally {
			bulkLoading = false;
		}
	}

	async function handleBulkKeep() {
		if (selectedIds.size === 0) return;

		const count = selectedIds.size;
		try {
			bulkLoading = true;
			await bulkUpdateSubscriptions(Array.from(selectedIds), 'kept');
			// Update local state
			data.subscriptions = data.subscriptions.map((s) =>
				selectedIds.has(s.id) ? { ...s, status: 'kept' as SubscriptionStatus } : s
			);
			selectedIds = new Set();
			toast.success(`Kept ${count} subscription${count !== 1 ? 's' : ''}`);
		} catch (error) {
			console.error('Failed to bulk keep:', error);
			toast.error('Failed to keep subscriptions');
		} finally {
			bulkLoading = false;
		}
	}

	function handleClearSelection() {
		selectedIds = new Set();
	}
</script>

<svelte:head>
	<title>Subscriptions | Mysa Mail</title>
</svelte:head>

<div class="p-6 space-y-6">
	<!-- Page Header -->
	<div class="flex items-center justify-between">
		<div>
			<h1 class="text-2xl font-bold text-text-primary">Subscriptions</h1>
			<p class="text-text-secondary mt-1">
				Review and manage your newsletter subscriptions. Clean up your inbox!
			</p>
		</div>
		<Icon name="Newspaper" size={48} class="text-ink-muted" />
	</div>

	<!-- Stats Overview -->
	<SubscriptionStats {totalSubscriptions} {emailsPerWeek} {potentialTimeSaved} />

	<!-- Tabs -->
	<SubscriptionTabs {activeTab} {counts} on:change={handleTabChange} />

	<!-- Subscription Grid -->
	<SubscriptionGrid
		subscriptions={filteredSubscriptions}
		{selectedIds}
		showActions={activeTab !== 'unsubscribed'}
		on:keep={handleKeep}
		on:unsubscribe={handleUnsubscribe}
		on:createRule={handleCreateRule}
		on:selectionChange={handleSelectionChange}
	/>

	<!-- Bulk Actions -->
	{#if activeTab !== 'unsubscribed'}
		<BulkActions
			selectedCount={selectedIds.size}
			loading={bulkLoading}
			on:unsubscribe={handleBulkUnsubscribe}
			on:keep={handleBulkKeep}
			on:clear={handleClearSelection}
		/>
	{/if}
</div>

<!-- Unsubscribe Confirmation Modal -->
<UnsubscribeConfirm
	bind:open={unsubscribeModalOpen}
	subscription={subscriptionToUnsubscribe}
	{loading}
	on:confirm={confirmUnsubscribe}
	on:cancel={() => (subscriptionToUnsubscribe = null)}
/>
