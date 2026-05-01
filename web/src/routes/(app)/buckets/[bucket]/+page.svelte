<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { get } from 'svelte/store';
	import { goto } from '$app/navigation';
	import { browser } from '$app/environment';
	import { BucketHeader, EmailList, FilterBar } from '$lib/components/buckets';
	import { BulkSelectionBar, BulkActionModal, SelectAllCheckbox } from '$lib/components/shared';
	import {
		messagesStore,
		messagesLoading,
		unreadCounts,
		createSelectionStore,
		emailFilters,
		toast
	} from '$lib/stores';
	import { getDemoMessages } from '$lib/api/demoData';
	import type { ClassifiedMessage, StorageBucket, OverlayTag } from '$lib/types/api';

	export let data;

	// Local state
	let selectedIndex = 0;
	let showFilters = false;
	let messages: ClassifiedMessage[] = [];

	// Selection state for bulk operations
	const selectionStore = createSelectionStore<ClassifiedMessage>([], (m) => m.id);
	$: selectionStore.setItems(messages);

	// Bulk action modal state
	let bulkModalOpen = false;
	let bulkModalAction: 'archive' | 'move' | 'markRead' | 'markUnread' = 'archive';
	let bulkProgress = 0;
	let bulkComplete = false;
	let bulkErrorCount = 0;
	let bulkIsProcessing = false;

	// Filter state
	let statusFilter: 'all' | 'unread' | 'read' = 'all';
	let tagFilter: OverlayTag | 'all' = 'all';
	let dateFilter: 'all' | 'today' | 'week' | 'month' = 'all';
	let sortBy: 'newest' | 'oldest' | 'sender' = 'newest';

	// Derive values from page data
	$: bucket = data.bucket as StorageBucket;
	$: bucketName = data.name ?? 'Bucket';
	$: bucketIcon = data.icon ?? 'Folder';
	$: bucketColor = data.color ?? 'bg-bg-tertiary';
	$: bucketDescription = data.description ?? '';

	// Subscribe to messages store
	let unsubscribe: () => void;

	// -------------------------------------------------------------------------
	// CRITICAL: Validate that message data has actual content
	// -------------------------------------------------------------------------
	function isValidMessage(msg: ClassifiedMessage): boolean {
		// Must have valid sender info (at least name OR address)
		const hasSender = !!(msg.from?.emailAddress?.name || msg.from?.emailAddress?.address);
		if (!hasSender) return false;

		// Must have valid date
		if (!msg.receivedDateTime) return false;
		const dateObj = new Date(msg.receivedDateTime);
		if (isNaN(dateObj.getTime())) return false;

		return true;
	}

	onMount(async () => {
		// Set bucket filter and load messages
		if (bucket) {
			messagesStore.setBucket(bucket);
		}

		// Subscribe to store updates
		unsubscribe = messagesStore.subscribe((state) => {
			// CRITICAL FIX: Validate messages before using them
			const validMessages = state.messages.filter(isValidMessage);

			// CRITICAL: Fall back to demo data if:
			// 1. API returned empty data (state.messages.length === 0)
			// 2. API returned data but ALL of it is invalid
			// 3. Loading is complete and we still have nothing
			const shouldUseDemoData =
				!state.isLoading && (state.messages.length === 0 || validMessages.length === 0);

			if (shouldUseDemoData) {
				console.info(
					'[Bucket Page] Using demo data for bucket:',
					bucket,
					'- empty or invalid API response'
				);
				const demoResponse = getDemoMessages(bucket, 1, 50);
				messages = applyLocalFilters(demoResponse.items);
			} else if (!state.isLoading) {
				// Use valid messages
				messages = applyLocalFilters(validMessages);
			}
			// While loading, keep current messages to avoid flicker
		});

		// Add keyboard listener
		if (browser) {
			window.addEventListener('keydown', handleKeydown);
		}
	});

	onDestroy(() => {
		unsubscribe?.();
		messagesStore.clearFilters();
		if (browser) {
			window.removeEventListener('keydown', handleKeydown);
		}
	});

	// Apply local filters (status, tags, date, sort)
	function applyLocalFilters(msgs: ClassifiedMessage[]): ClassifiedMessage[] {
		let filtered = [...msgs];

		// Status filter
		if (statusFilter === 'unread') {
			filtered = filtered.filter((m) => !m.isRead);
		} else if (statusFilter === 'read') {
			filtered = filtered.filter((m) => m.isRead);
		}

		// Tag filter
		if (tagFilter !== 'all') {
			filtered = filtered.filter((m) =>
				m.classification?.overlayTags?.includes(tagFilter as OverlayTag)
			);
		}

		// Date filter
		const now = new Date();
		if (dateFilter === 'today') {
			const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
			filtered = filtered.filter((m) => new Date(m.receivedDateTime) >= today);
		} else if (dateFilter === 'week') {
			const weekAgo = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
			filtered = filtered.filter((m) => new Date(m.receivedDateTime) >= weekAgo);
		} else if (dateFilter === 'month') {
			const monthAgo = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
			filtered = filtered.filter((m) => new Date(m.receivedDateTime) >= monthAgo);
		}

		// Sort
		if (sortBy === 'newest') {
			filtered.sort(
				(a, b) => new Date(b.receivedDateTime).getTime() - new Date(a.receivedDateTime).getTime()
			);
		} else if (sortBy === 'oldest') {
			filtered.sort(
				(a, b) => new Date(a.receivedDateTime).getTime() - new Date(b.receivedDateTime).getTime()
			);
		} else if (sortBy === 'sender') {
			filtered.sort((a, b) => {
				const senderA = a.from?.emailAddress?.name || a.from?.emailAddress?.address || '';
				const senderB = b.from?.emailAddress?.name || b.from?.emailAddress?.address || '';
				return senderA.localeCompare(senderB);
			});
		}

		return filtered;
	}

	// Handle filter changes
	function handleFilterChange(
		e: CustomEvent<{
			status: typeof statusFilter;
			tag: typeof tagFilter;
			date: typeof dateFilter;
			sort: typeof sortBy;
		}>
	) {
		statusFilter = e.detail.status;
		tagFilter = e.detail.tag;
		dateFilter = e.detail.date;
		sortBy = e.detail.sort;

		// Use get() for synchronous state access instead of creating subscription
		const state = get(messagesStore);

		// Apply same validation as in subscription
		const validMessages = state.messages.filter(isValidMessage);
		if (state.messages.length > 0 && validMessages.length === 0) {
			const demoResponse = getDemoMessages(bucket, 1, 50);
			messages = applyLocalFilters(demoResponse.items);
		} else {
			messages = applyLocalFilters(validMessages.length > 0 ? validMessages : state.messages);
		}
	}

	// Handle message selection
	function handleSelect(e: CustomEvent<{ message: ClassifiedMessage; index: number }>) {
		selectedIndex = e.detail.index;
	}

	// Handle message open
	function handleOpen(e: CustomEvent<{ message: ClassifiedMessage }>) {
		goto(`/messages/${e.detail.message.id}`);
	}

	// Handle archive
	async function handleArchive(e: CustomEvent<{ message: ClassifiedMessage }>) {
		await messagesStore.archiveMessage(e.detail.message.id);
	}

	// Handle mark read
	async function handleMarkRead(e: CustomEvent<{ message: ClassifiedMessage }>) {
		await messagesStore.markAsRead(e.detail.message.id);
	}

	// Handle load more
	function handleLoadMore() {
		messagesStore.loadMore();
	}

	// Header actions
	async function handleMarkAllRead() {
		// Mark all visible messages as read
		for (const msg of messages.filter((m) => !m.isRead)) {
			await messagesStore.markAsRead(msg.id);
		}
	}

	function handleRefresh() {
		messagesStore.load();
	}

	function toggleFilters() {
		showFilters = !showFilters;
	}

	// Get unread count for this bucket
	$: unreadCount = $unreadCounts[bucket] ?? 0;
	$: totalCount = messages.length;

	// Selection derived stores
	$: checkedIds = $selectionStore.selectedIds;
	$: selectedCount = $selectionStore.selectedIds.size;
	$: isAllSelected = selectedCount === totalCount && totalCount > 0;
	$: isSomeSelected = selectedCount > 0 && selectedCount < totalCount;

	// Handle check/uncheck from row
	function handleCheck(e: CustomEvent<{ message: ClassifiedMessage; checked: boolean }>) {
		if (e.detail.checked) {
			selectionStore.select(e.detail.message.id);
		} else {
			selectionStore.deselect(e.detail.message.id);
		}
	}

	// Bulk selection handlers
	function handleSelectAll() {
		selectionStore.selectAll();
		toast.info(`Selected all ${totalCount} items`);
	}

	function handleSelectNone() {
		selectionStore.deselectAll();
	}

	function handleSelectRead() {
		selectionStore.selectWhere(emailFilters.read);
		toast.info('Selected read items');
	}

	function handleSelectUnread() {
		selectionStore.selectWhere(emailFilters.unread);
		toast.info('Selected unread items');
	}

	// Show bulk action modal
	function showBulkModal(action: typeof bulkModalAction) {
		bulkModalAction = action;
		bulkProgress = 0;
		bulkComplete = false;
		bulkErrorCount = 0;
		bulkIsProcessing = false;
		bulkModalOpen = true;
	}

	// Execute bulk action
	async function executeBulkAction() {
		bulkIsProcessing = true;
		bulkProgress = 0;
		bulkErrorCount = 0;

		const selectedMessages = messages.filter((m) => checkedIds.has(m.id));
		const total = selectedMessages.length;

		for (let i = 0; i < selectedMessages.length; i++) {
			try {
				const msg = selectedMessages[i];
				if (bulkModalAction === 'archive') {
					await messagesStore.archiveMessage(msg.id);
				} else if (bulkModalAction === 'markRead') {
					await messagesStore.markAsRead(msg.id);
				} else if (bulkModalAction === 'markUnread') {
					await messagesStore.markAsUnread(msg.id);
				}
				bulkProgress = i + 1;
			} catch {
				bulkErrorCount++;
				bulkProgress = i + 1;
			}
		}

		bulkComplete = true;
		if (bulkErrorCount === 0) {
			const actionNames = {
				archive: 'Archived',
				move: 'Moved',
				markRead: 'Marked as read',
				markUnread: 'Marked as unread'
			};
			toast.success(`${actionNames[bulkModalAction]} ${total} items`);
		}
	}

	function closeBulkModal() {
		bulkModalOpen = false;
		if (bulkComplete) {
			selectionStore.deselectAll();
		}
	}

	// Keyboard shortcuts
	function handleKeydown(event: KeyboardEvent) {
		// Ignore if typing in an input
		if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
			return;
		}

		// Ctrl/Cmd+A - Select all
		if ((event.ctrlKey || event.metaKey) && event.key === 'a') {
			event.preventDefault();
			handleSelectAll();
		}

		// Escape - Clear selection
		if (event.key === 'Escape' && selectedCount > 0) {
			event.preventDefault();
			handleSelectNone();
			toast.info('Selection cleared');
		}
	}
</script>

<svelte:head>
	<title>{bucketName} | Mysa Mail</title>
</svelte:head>

<div class="flex flex-col h-full bg-bg-secondary dark:bg-dark-surface">
	<!-- Bucket Header -->
	<BucketHeader
		name={bucketName}
		icon={bucketIcon}
		color={bucketColor}
		description={bucketDescription}
		{totalCount}
		{unreadCount}
		on:markAllRead={handleMarkAllRead}
		on:refresh={handleRefresh}
		on:filterToggle={toggleFilters}
	/>

	<!-- Filter Bar (collapsible) -->
	{#if showFilters}
		<FilterBar
			{statusFilter}
			{tagFilter}
			{dateFilter}
			{sortBy}
			on:filterChange={handleFilterChange}
		/>
	{/if}

	<!-- Email List -->
	<EmailList
		{messages}
		{bucket}
		{selectedIndex}
		isLoading={$messagesLoading}
		{checkedIds}
		on:select={handleSelect}
		on:open={handleOpen}
		on:archive={handleArchive}
		on:markRead={handleMarkRead}
		on:loadMore={handleLoadMore}
		on:check={handleCheck}
	/>
</div>

<!-- Bulk Selection Bar -->
<BulkSelectionBar
	{selectedCount}
	{totalCount}
	isProcessing={bulkIsProcessing}
	on:selectAllOnPage={handleSelectAll}
	on:selectAllTotal={handleSelectAll}
	on:clearSelection={handleSelectNone}
>
	<svelte:fragment slot="actions">
		<button
			on:click={() => showBulkModal('archive')}
			class="flex items-center gap-1.5 px-3 py-1.5 bg-white/20 hover:bg-white/30 rounded-lg transition-colors text-sm font-medium"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
				/>
			</svg>
			Archive
		</button>
		<button
			on:click={() => showBulkModal('markRead')}
			class="flex items-center gap-1.5 px-3 py-1.5 bg-white/20 hover:bg-white/30 rounded-lg transition-colors text-sm font-medium"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 19v-8.93a2 2 0 01.89-1.664l7-4.666a2 2 0 012.22 0l7 4.666A2 2 0 0121 10.07V19M3 19a2 2 0 002 2h14a2 2 0 002-2M3 19l6.75-4.5M21 19l-6.75-4.5"
				/>
			</svg>
			Mark Read
		</button>
		<button
			on:click={() => showBulkModal('markUnread')}
			class="flex items-center gap-1.5 px-3 py-1.5 bg-white/20 hover:bg-white/30 rounded-lg transition-colors text-sm font-medium"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
				/>
			</svg>
			Mark Unread
		</button>
	</svelte:fragment>
</BulkSelectionBar>

<!-- Bulk Action Modal -->
<BulkActionModal
	open={bulkModalOpen}
	actionName={bulkModalAction === 'archive'
		? 'Archive'
		: bulkModalAction === 'markRead'
			? 'Mark as Read'
			: bulkModalAction === 'markUnread'
				? 'Mark as Unread'
				: 'Move'}
	itemCount={selectedCount}
	itemPreviews={messages
		.filter((m) => checkedIds.has(m.id))
		.map((m) => m.subject || '(No subject)')}
	destructive={bulkModalAction === 'archive'}
	isProcessing={bulkIsProcessing}
	progress={bulkProgress}
	errorCount={bulkErrorCount}
	complete={bulkComplete}
	canUndo={false}
	on:close={closeBulkModal}
	on:confirm={executeBulkAction}
/>
