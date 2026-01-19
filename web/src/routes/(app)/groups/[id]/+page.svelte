<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/stores';
	import { Card, Icon } from '$lib/components/ui';
	import { GroupHeader, ConversationTimeline } from '$lib/components/groups';
	import { groupsStore, groupMessagesLoading } from '$lib/stores/groups';
	import { toast } from '$lib/stores/toasts';
	import type { PageData } from './$types';

	export let data: PageData;

	// Track if we're doing any async operations
	let isProcessing = false;

	// Get current message ID from URL hash if present
	$: currentMessageId = $page.url.hash ? $page.url.hash.slice(1) : null;

	async function handleMarkAllRead() {
		if (!data.group || isProcessing) return;
		
		isProcessing = true;
		try {
			// API call would go here
			// await markGroupAsRead(data.group.id);
			toast.success('All messages marked as read!');
		} catch (error) {
			toast.error('Failed to mark messages as read');
		} finally {
			isProcessing = false;
		}
	}

	async function handleArchiveGroup() {
		if (!data.group || isProcessing) return;
		
		isProcessing = true;
		try {
			// API call would go here
			// await archiveGroup(data.group.id);
			toast.success('Group archived');
			goto('/groups');
		} catch (error) {
			toast.error('Failed to archive group');
		} finally {
			isProcessing = false;
		}
	}

	function handleBack() {
		goto('/groups');
	}
</script>

<svelte:head>
	{#if data.group}
		<title>{data.group.name || data.group.subject || 'Group'} | Mysa Mail</title>
	{:else}
		<title>Group Not Found | Mysa Mail</title>
	{/if}
</svelte:head>

{#if data.error || !data.group}
	<!-- Error state -->
	<div class="p-6 max-w-4xl mx-auto">
		<Card padding="lg">
			<div class="text-center py-12">
				<div class="w-16 h-16 mx-auto mb-4 bg-accent-red/10 rounded-full flex items-center justify-center">
					<Icon name="AlertCircle" size={32} />
				</div>
				<h2 class="text-xl font-semibold text-text-primary mb-2">Group not found</h2>
				<p class="text-text-secondary mb-4">
					{data.error || "We couldn't find that group. It might have been deleted."}
				</p>
				<button
					on:click={() => goto('/groups')}
					class="px-4 py-2 text-sm font-medium rounded-lg bg-accent-blue text-white hover:bg-accent-blue/90 transition-colors"
				>
					← Back to groups
				</button>
			</div>
		</Card>
	</div>
{:else}
	<div class="h-full flex flex-col">
		<!-- Group header -->
		<GroupHeader 
			group={data.group}
			participants={data.participants}
			isLoading={isProcessing}
			on:markAllRead={handleMarkAllRead}
			on:archiveGroup={handleArchiveGroup}
			on:back={handleBack}
		/>

		<!-- Conversation timeline -->
		<main class="flex-1 overflow-hidden p-6">
			<Card padding="lg" class="h-full">
				<ConversationTimeline
					messages={data.messages}
					currentMessageId={currentMessageId}
					isLoading={$groupMessagesLoading}
					scrollToNewest={!currentMessageId}
				/>
			</Card>
		</main>

		<!-- Footer with quick navigation -->
		<footer class="flex items-center justify-between px-6 py-3 border-t border-bg-tertiary bg-bg-primary">
			<div class="text-sm text-text-muted">
				{data.messages.length} message{data.messages.length !== 1 ? 's' : ''} in this conversation
			</div>
			<div class="flex items-center gap-4 text-sm text-text-muted">
				<span>Keyboard:</span>
				<span>
					<kbd class="px-1.5 py-0.5 text-xs font-mono bg-bg-secondary rounded">j</kbd> /
					<kbd class="px-1.5 py-0.5 text-xs font-mono bg-bg-secondary rounded">k</kbd>
					nav
				</span>
				<span>
					<kbd class="px-1.5 py-0.5 text-xs font-mono bg-bg-secondary rounded">Esc</kbd>
					back
				</span>
			</div>
		</footer>
	</div>
{/if}

<style>
	/* Full height layout for conversation view */
	:global(.h-full) {
		height: 100%;
	}
</style>
