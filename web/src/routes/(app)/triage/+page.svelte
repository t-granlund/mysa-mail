<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { browser } from '$app/environment';
	import { goto } from '$app/navigation';
	import {
		triageStore,
		triageQueue,
		triageLoading,
		triageError,
		triageStats,
		triageProgress,
		selectedTriageIndex,
		selectedTriageItem,
		checkedTriageIds,
		canUndo,
		shortcutsModalOpen,
		keyboardStore,
		toast,
		isMobile,
		isTablet,
		isAuthenticated
	} from '$lib/stores';
	import { isDemoMode } from '$lib/api/client';
	import { demoTriageQueue } from '$lib/api/demoData';
	import {
		TriageHeader,
		TriageList,
		TriageSidebar,
		TriageKeyboardHints,
		BulkActionsBar,
		TriageProgress,
		BucketPickerModal
	} from '$lib/components/triage';
	import { BulkActionModal } from '$lib/components/shared';

	import type { TriageItem, StorageBucket } from '$lib/types/api';

	// Filter state
	type FilterOption = 'all' | 'high' | 'low';
	let filter: FilterOption = 'all';

	// Bulk action modal state
	let bulkModalOpen = false;
	let bulkModalAction: 'accept' | 'archive' | 'move' = 'accept';
	let bucketPickerOpen = false;
	let bulkProgress = 0;
	let bulkComplete = false;
	let bulkErrorCount = 0;
	let bulkIsProcessing = false;

	// Preview panel state - hidden on mobile by default
	let showPreviewPanel = true;
	let showMobileDetail = false;

	// On mobile, when an item is selected, show detail modal
	$: if ($isMobile && $selectedTriageItem) {
		// Only show mobile detail when explicitly opened
	}

	// Filtered queue based on confidence
	$: filteredQueue = $triageQueue.filter((item) => {
		if (filter === 'all') return true;
		const confidence = item.message.classification?.confidence ?? 0;
		if (filter === 'high') return confidence >= 90;
		if (filter === 'low') return confidence < 90;
		return true;
	});

	// -------------------------------------------------------------------------
	// Data Selection Logic
	// -------------------------------------------------------------------------
	// When authenticated: show REAL data (even if empty)
	// When in demo mode (not authenticated): show demo data
	// -------------------------------------------------------------------------

	// Determine if we should use demo data
	$: shouldUseDemoData = $isDemoMode || !$isAuthenticated;

	// Apply filter to demo data when in demo mode
	$: filteredDemoQueue = demoTriageQueue.filter((item) => {
		if (filter === 'all') return true;
		const confidence = item.message.classification?.confidence ?? 0;
		if (filter === 'high') return confidence >= 0.9;
		if (filter === 'low') return confidence < 0.9;
		return true;
	});

	// Use real data when authenticated, demo data otherwise
	$: displayQueue = shouldUseDemoData ? filteredDemoQueue : filteredQueue;

	// Keyboard navigation
	function handleKeydown(event: KeyboardEvent) {
		// Ignore if in input or modal open
		const target = event.target as HTMLElement;
		if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA') return;
		if ($shortcutsModalOpen) return;

		switch (event.key) {
			case 'j': // Next
				event.preventDefault();
				triageStore.selectNext();
				break;

			case 'k': // Previous
				event.preventDefault();
				triageStore.selectPrev();
				break;

			case 's': // Skip/defer
				event.preventDefault();
				handleSkip();
				break;

			case 'x': // Toggle selection
				if (event.shiftKey) {
					// Shift+X = select all
					event.preventDefault();
					triageStore.checkAll();
					toast.info(`Selected all ${displayQueue.length} items`);
				} else if ($selectedTriageItem) {
					// x = toggle current selection
					event.preventDefault();
					triageStore.toggleCheck($selectedTriageItem.message.id);
				}
				break;

			case 'a': // Select all with Ctrl/Cmd
				if (event.ctrlKey || event.metaKey) {
					event.preventDefault();
					triageStore.checkAll();
					toast.info(`Selected all ${displayQueue.length} items`);
				} else if ($selectedTriageItem) {
					// a without modifier = accept current
					event.preventDefault();
					handleAccept();
				}
				break;

			case 'Escape': // Deselect all
				event.preventDefault();
				if ($checkedTriageIds.size > 0) {
					triageStore.uncheckAll();
					toast.info('Selection cleared');
				}
				break;

			case 'Enter': // Open message detail
				if ($selectedTriageItem) {
					event.preventDefault();
					goto(`/messages/${$selectedTriageItem.message.id}`);
				}
				break;

			case ' ': // Toggle preview panel
				event.preventDefault();
				if ($isMobile) {
					showMobileDetail = !showMobileDetail;
				} else {
					showPreviewPanel = !showPreviewPanel;
				}
				break;

			case 'u': // Undo last action
				if ($canUndo) {
					event.preventDefault();
					handleUndo();
				}
				break;

			case 'd': // Defer
				if ($selectedTriageItem) {
					event.preventDefault();
					handleDefer();
				}
				break;

			case '?': // Show help
				event.preventDefault();
				keyboardStore.openShortcutsModal();
				break;
		}
	}

	// Event handlers
	function handleSelect(e: CustomEvent<{ item: TriageItem; index: number }>) {
		triageStore.selectItem(e.detail.index);
		// On mobile, open detail view
		if ($isMobile) {
			showMobileDetail = true;
		}
	}

	function closeMobileDetail() {
		showMobileDetail = false;
	}

	function handleCheck(e: CustomEvent<{ id: string; checked: boolean }>) {
		triageStore.toggleCheck(e.detail.id);
	}

	async function handleAccept() {
		const result = await triageStore.acceptCurrent();
		if (result.success && result.item) {
			const subject = result.item.message.subject || '(No subject)';
			const truncated = subject.length > 40 ? subject.slice(0, 40) + '...' : subject;
			toast.undo(`✓ Accepted: ${truncated}`, handleUndo, {
				description: `Moved to ${result.item.message.classification?.bucket ?? 'bucket'}`
			});
		}
	}

	async function handleReclassify(bucket: StorageBucket) {
		const result = await triageStore.reclassify(bucket);
		if (result.success && result.item) {
			const subject = result.item.message.subject || '(No subject)';
			const truncated = subject.length > 40 ? subject.slice(0, 40) + '...' : subject;
			toast.undo(`↪ Moved to ${bucket}`, handleUndo, {
				description: truncated
			});
		}
	}

	function handleSkip() {
		const result = triageStore.skipCurrent();
		if (result.success && result.item) {
			// Just a subtle feedback, no toast for skip
		}
	}

	async function handleDefer() {
		const result = await triageStore.defer();
		if (result.success && result.item) {
			const subject = result.item.message.subject || '(No subject)';
			const truncated = subject.length > 40 ? subject.slice(0, 40) + '...' : subject;
			toast.info(`⏸ Deferred: ${truncated}`);
		}
	}

	async function handleUndo() {
		const result = await triageStore.undoLast();
		if (result.success && result.action) {
			toast.success(`↩ Undid ${result.action.type}`, {
				description: result.action.item.message.subject?.slice(0, 50)
			});
		}
	}

	function handleSelectAll() {
		triageStore.checkAll();
		toast.info(`Selected all ${displayQueue.length} items`);
	}

	function handleClearSelection() {
		triageStore.uncheckAll();
	}

	// Show bulk action confirmation modal
	function showBulkConfirmModal(action: 'accept' | 'archive' | 'move') {
		bulkModalAction = action;
		bulkProgress = 0;
		bulkComplete = false;
		bulkErrorCount = 0;
		bulkIsProcessing = false;
		bulkModalOpen = true;
	}

	// Execute bulk action with progress tracking
	async function executeBulkAction() {
		bulkIsProcessing = true;
		bulkProgress = 0;
		bulkErrorCount = 0;

		const checkedItems = displayQueue.filter((item) => $checkedTriageIds.has(item.message.id));
		const total = checkedItems.length;

		if (bulkModalAction === 'accept') {
			// Process one at a time for progress tracking
			for (let i = 0; i < checkedItems.length; i++) {
				try {
					await triageStore.acceptCurrent();
					bulkProgress = i + 1;
				} catch {
					bulkErrorCount++;
					bulkProgress = i + 1;
				}
			}
			bulkComplete = true;
			if (bulkErrorCount === 0) {
				toast.success(`✓ Accepted ${total} items`);
			}
		} else if (bulkModalAction === 'archive') {
			const result = await triageStore.bulkArchive();
			bulkProgress = total;
			bulkComplete = true;
			if (result.success) {
				toast.success(`Archived ${result.count} items`);
			}
		} else if (bulkModalAction === 'move') {
			// Move is handled via bucket picker modal, close this modal
			bulkModalOpen = false;
			bucketPickerOpen = true;
		}
	}

	function closeBulkModal() {
		bulkModalOpen = false;
		if (bulkComplete) {
			triageStore.uncheckAll();
		}
	}

	async function handleBulkAccept() {
		const result = await triageStore.bulkAccept();
		if (result.success) {
			toast.success(`✓ Accepted ${result.count} items`);
		}
	}

	async function handleBulkArchive() {
		const result = await triageStore.bulkArchive();
		if (result.success) {
			toast.success(`Archived ${result.count} items`);
		}
	}

	function handleBulkMove() {
		bucketPickerOpen = true;
	}

	async function handleBucketSelect(event: CustomEvent<StorageBucket>) {
		const bucket = event.detail;
		bucketPickerOpen = false;

		const result = await triageStore.bulkMove(bucket);
		if (result.success) {
			const bucketLabel = getBucketLabel(bucket);
			toast.success(`↪ Moved ${result.count} items to ${bucketLabel}`);
		} else if (result.failed && result.failed > 0) {
			toast.error(`Failed to move ${result.failed} items`);
		}
	}

	// Helper to get human-readable bucket label
	function getBucketLabel(bucket: StorageBucket): string {
		const labels: Record<StorageBucket, string> = {
			work_primary: 'Work Primary',
			work_brand_a: 'Work Brand A',
			work_brand_b: 'Lash Lounge',
			work_brand_c: 'Work Brand C',
			subscriptions_review: 'Subscriptions',
			subscriptions_kept: 'Kept Subscriptions',
			automations_low_priority: 'Low Priority',
			automations_needs_review: 'Automations',
			receipts_invoices: 'Receipts',
			reference: 'Reference',
			archive: 'Archive'
		};
		return labels[bucket] || bucket;
	}

	async function handleApplyAllSuggestions() {
		const result = await triageStore.bulkAccept();
		if (result.success) {
			toast.success(`Applied all ${result.count} suggestions`);
		}
	}

	function handleFilterChange(newFilter: FilterOption) {
		filter = newFilter;
	}

	onMount(() => {
		triageStore.load();
		if (browser) {
			window.addEventListener('keydown', handleKeydown);
		}
	});

	onDestroy(() => {
		if (browser) {
			window.removeEventListener('keydown', handleKeydown);
		}
	});
</script>

<svelte:head>
	<title>Needs Attention | Mysa Mail</title>
</svelte:head>

<div class="flex flex-col lg:flex-row h-full">
	<!-- Main List Area -->
	<div class="flex-1 flex flex-col min-w-0 overflow-hidden">
		<!-- Header with progress -->
		<div class="p-3 md:p-4 border-b border-border-default">
			<div class="mb-3">
				<TriageProgress
					total={$triageProgress.total}
					processed={$triageProgress.processed}
					isComplete={$triageProgress.isComplete}
				/>
			</div>
			<TriageHeader
				selectedCount={$checkedTriageIds.size}
				{filter}
				onSelectAll={handleSelectAll}
				onClearSelection={handleClearSelection}
				onApplyAllSuggestions={handleApplyAllSuggestions}
				onFilterChange={handleFilterChange}
			/>
		</div>

		{#if $triageLoading}
			<div class="flex-1 flex items-center justify-center">
				<div class="text-center">
					<svg
						class="animate-spin h-8 w-8 text-nordic-sage-500 mx-auto mb-4"
						fill="none"
						viewBox="0 0 24 24"
					>
						<circle
							class="opacity-25"
							cx="12"
							cy="12"
							r="10"
							stroke="currentColor"
							stroke-width="4"
						/>
						<path
							class="opacity-75"
							fill="currentColor"
							d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
						/>
					</svg>
					<p class="text-nordic-sage-600 dark:text-nordic-sage-400">Preparing your calm space...</p>
					<p class="text-sm text-text-muted mt-1">Finding items that need your attention</p>
				</div>
			</div>
		{:else if $triageError}
			<div class="flex-1 flex items-center justify-center">
				<div class="text-center">
					<span class="text-4xl block mb-4">🌿</span>
					<p class="text-spruce-deep-700 dark:text-spruce-deep-300 font-medium">
						We hit a small bump
					</p>
					<p class="text-text-muted text-sm mt-1 max-w-sm">{$triageError}</p>
					<p class="text-nordic-sage-500 text-sm mt-3">Don't worry — try refreshing in a moment</p>
				</div>
			</div>
		{:else}
			<TriageList
				items={displayQueue}
				selectedIndex={$selectedTriageIndex}
				checkedIds={$checkedTriageIds}
				stats={$triageStats}
				on:select={handleSelect}
				on:check={handleCheck}
				on:accept={() => handleAccept()}
				on:skip={() => handleSkip()}
			/>
		{/if}
	</div>

	<!-- Detail Sidebar (desktop) -->
	{#if showPreviewPanel && !$isMobile}
		<TriageSidebar
			item={$selectedTriageIndex >= 0 ? displayQueue[$selectedTriageIndex] : null}
			on:accept={handleAccept}
			on:reclassify={(e) => handleReclassify(e.detail)}
			on:skip={handleSkip}
			on:defer={handleDefer}
		/>
	{/if}
</div>

<!-- Mobile Detail Modal -->
{#if $isMobile && showMobileDetail && $selectedTriageItem}
	<div
		class="fixed inset-0 z-50 bg-bg-primary dark:bg-dark-surface overflow-auto"
		role="dialog"
		aria-modal="true"
		aria-label="Message detail"
	>
		<!-- Mobile header -->
		<div
			class="sticky top-0 z-10 flex items-center gap-2 p-3 bg-bg-primary dark:bg-dark-surface border-b border-bg-tertiary dark:border-dark-border"
		>
			<button
				class="p-2 -ml-2 rounded-lg text-text-secondary dark:text-dark-text-secondary hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary"
				on:click={closeMobileDetail}
				aria-label="Back to list"
			>
				<svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15 19l-7-7 7-7"
					/>
				</svg>
			</button>
			<span
				class="flex-1 text-sm font-medium text-text-primary dark:text-dark-text-primary truncate"
			>
				Review Email
			</span>
		</div>

		<!-- Detail content -->
		<div class="p-4">
			<TriageSidebar
				item={$selectedTriageItem}
				isMobile={true}
				on:accept={() => {
					handleAccept();
					closeMobileDetail();
				}}
				on:reclassify={(e) => {
					handleReclassify(e.detail);
					closeMobileDetail();
				}}
				on:skip={() => {
					handleSkip();
					closeMobileDetail();
				}}
				on:defer={() => {
					handleDefer();
					closeMobileDetail();
				}}
			/>
		</div>
	</div>
{/if}

<!-- Keyboard hints bar (hidden on mobile) -->
{#if !$isMobile}
	<TriageKeyboardHints visible={true} hasSelection={$checkedTriageIds.size > 0} />
{/if}

<!-- Bulk actions bar -->
<BulkActionsBar
	selectedCount={$checkedTriageIds.size}
	totalCount={displayQueue.length}
	isSubmitting={bulkIsProcessing}
	progress={bulkProgress}
	complete={bulkComplete}
	errorCount={bulkErrorCount}
	on:acceptAll={handleBulkAccept}
	on:archiveAll={handleBulkArchive}
	on:moveAll={handleBulkMove}
	on:clearSelection={handleClearSelection}
	on:selectAll={handleSelectAll}
	on:showConfirmModal={(e) => showBulkConfirmModal(e.detail.action)}
/>

<!-- Bulk action confirmation modal -->
<BulkActionModal
	open={bulkModalOpen}
	actionName={bulkModalAction === 'accept'
		? 'Accept'
		: bulkModalAction === 'archive'
			? 'Archive'
			: 'Move'}
	itemCount={$checkedTriageIds.size}
	itemPreviews={displayQueue
		.filter((item) => $checkedTriageIds.has(item.message.id))
		.map((item) => item.message.subject || '(No subject)')}
	destructive={bulkModalAction === 'archive'}
	isProcessing={bulkIsProcessing}
	progress={bulkProgress}
	errorCount={bulkErrorCount}
	complete={bulkComplete}
	canUndo={bulkComplete && bulkErrorCount === 0}
	on:close={closeBulkModal}
	on:confirm={executeBulkAction}
	on:undo={handleUndo}
/>

<!-- Bucket Picker Modal for bulk move -->
<BucketPickerModal
	open={bucketPickerOpen}
	itemCount={$checkedTriageIds.size}
	on:select={handleBucketSelect}
	on:close={() => (bucketPickerOpen = false)}
/>

<!-- Toasts are now handled globally by ToastProvider -->
