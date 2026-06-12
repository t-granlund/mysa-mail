<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import {
		MessageHeader,
		MessageMeta,
		MessageBody,
		MessageActions,
		MessageSidebar,
		ThreadView,
		AttachmentList,
		ThreadIndicator
	} from '$lib/components/message';
	import { SmartReplyButton, SmartReplyModal, GPCNotice } from '$lib/components/ai';
	import { SkeletonMessage } from '$lib/components/shared';
	import { Modal, Button } from '$lib/components/ui';

	import { messagesStore, isMobile, changelogStore, isAuthenticated } from '$lib/stores';
	import {
		aiStore,
		isAIAvailable,
		isAIBlockedByGPC,
		suggestionsLoading,
		suggestionsError,
		selectedSuggestion
	} from '$lib/stores/ai';
	import { isDemoMode } from '$lib/api/client';
	import {
		getDemoMessageForDetail,
		getDemoAttachments,
		getDemoThreadMessages
	} from '$lib/api/demoData';
	import { deleteMessage, getAttachments, getThreadMessages } from '$lib/api/endpoints/messages';
	import { createMessageDeleteUndo } from '$lib/undo';
	import type { ClassifiedMessage, StorageBucket, OverlayTag, Attachment } from '$lib/types/api';
	import type { ReplySuggestion } from '$lib/api/endpoints/ai';
	import type { MessagePageData } from './+page';

	export let data: MessagePageData;

	let isLoading = true;
	let isLoadingThread = false;
	let error: string | null = data.errorMessage || null;
	let message: ClassifiedMessage | null = data.initialMessage || null;
	let threadMessages: ClassifiedMessage[] = [];
	let attachments: Attachment[] = [];
	let showDeleteConfirmModal = false;

	// Smart Reply state
	let showSmartReplyModal = false;
	let smartReplySuggestions: ReplySuggestion[] = [];
	let isGeneratingReplies = false;
	let smartReplyError = '';

	// View mode: 'single' shows just this message, 'thread' shows full conversation
	let viewMode: 'single' | 'thread' = 'thread';

	// Reactive: Check if this message should show smart reply
	$: shouldShowSmartReply =
		data.shouldShowSmartReply ||
		message?.classification?.overlayTags?.includes('action_required') ||
		message?.classification?.overlayTags?.includes('smart_reply') ||
		message?.classification?.overlayTags?.includes('meeting_request') ||
		false;

	// Reactive: AI availability (includes GPC check)
	$: aiAvailability = data.aiStatus ??
		$aiStore.aiStatus ?? { available: true, blockedByGPC: false };
	$: isSmartReplyAvailable = aiAvailability.available && shouldShowSmartReply;

	// -------------------------------------------------------------------------
	// Data Selection Logic
	// -------------------------------------------------------------------------
	// When authenticated: show REAL data from API
	// When in demo mode (not authenticated): show demo data from demoData.ts
	// -------------------------------------------------------------------------

	// Determine if we should use demo data
	$: shouldUseDemoData = $isDemoMode || !$isAuthenticated;

	// Check if message is part of a thread
	$: hasThread = threadMessages.length > 1;
	$: threadUnreadCount = threadMessages.filter((m) => !m.isRead).length;

	// Toggle view mode
	function toggleViewMode() {
		viewMode = viewMode === 'single' ? 'thread' : 'single';
	}

	// Determine back navigation based on referrer
	$: backHref = '/inbox';
	$: backLabel = 'Inbox';

	// Event handlers
	async function handleArchive() {
		if (message) {
			await messagesStore.archiveMessage(message.id);
			goto(backHref);
		}
	}

	async function handleMove(event: CustomEvent<StorageBucket>) {
		if (message) {
			await messagesStore.moveMessage(message.id, event.detail);
		}
	}

	async function handleToggleRead() {
		if (message) {
			if (message.isRead) {
				// Mark as unread - update local state
				message = { ...message, isRead: false };
			} else {
				await messagesStore.markAsRead(message.id);
				message = { ...message, isRead: true };
			}
		}
	}

	function handleAddTag(tag: OverlayTag) {
		if (message && message.classification) {
			const currentTags = message.classification.overlayTags || [];
			if (!currentTags.includes(tag)) {
				message = {
					...message,
					classification: {
						...message.classification,
						overlayTags: [...currentTags, tag]
					}
				};
			}
		}
	}

	function handleRemoveTag(tag: OverlayTag) {
		if (message && message.classification) {
			message = {
				...message,
				classification: {
					...message.classification,
					overlayTags: message.classification.overlayTags.filter((t) => t !== tag)
				}
			};
		}
	}

	function handleDelete() {
		if (!message) return;
		showDeleteConfirmModal = true;
	}

	async function confirmDelete() {
		showDeleteConfirmModal = false;
		if (!message) return;

		try {
			// Call delete API (soft delete - moves to Deleted Items)
			await deleteMessage(message.id);

			// Add to changelog for history tracking
			changelogStore.addEntry({
				type: 'message_delete',
				messageId: message.id,
				subject: message.subject,
				fromBucket: message.classification?.bucket,
				undoable: true
			});

			// Register undo action
			if (message.classification?.bucket) {
				createMessageDeleteUndo({
					messageId: message.id,
					subject: message.subject,
					originalBucket: message.classification.bucket
				});
			}

			goto(backHref);
		} catch (e) {
			console.error('Failed to delete message:', e);
			error = e instanceof Error ? e.message : 'Failed to delete message';
		}
	}

	// -------------------------------------------------------------------------
	// Smart Reply Handlers
	// -------------------------------------------------------------------------
	function handleSmartReplyClick() {
		if (!aiAvailability.available) return;
		showSmartReplyModal = true;
		fetchSmartReplies();
	}

	async function fetchSmartReplies() {
		if (!message) return;

		isGeneratingReplies = true;
		smartReplyError = '';

		try {
			const suggestions = await aiStore.fetchSuggestions(message.id, {
				includeThreadContext: viewMode === 'thread' && threadMessages.length > 1,
				numSuggestions: 3
			});
			smartReplySuggestions = suggestions;
		} catch (err) {
			smartReplyError = err instanceof Error ? err.message : 'Failed to generate suggestions';
		} finally {
			isGeneratingReplies = false;
		}
	}

	function handleSelectSuggestion(event: CustomEvent<{ suggestion: ReplySuggestion }>) {
		const { suggestion } = event.detail;
		// Dispatch to composer or parent
		// This will populate the reply composer with the selected text
		console.info('[Smart Reply] Selected suggestion:', suggestion.id, suggestion.tone);
		// TODO: Integrate with compose modal when available
		showSmartReplyModal = false;
	}

	function handleEditSuggestion(event: CustomEvent<{ content: string }>) {
		const { content } = event.detail;
		console.info('[Smart Reply] Edited content:', content.substring(0, 50) + '...');
		// TODO: Open compose modal with edited content
		showSmartReplyModal = false;
	}

	function handleRegenerateSuggestions() {
		fetchSmartReplies();
	}

	function handleCloseSmartReply() {
		showSmartReplyModal = false;
		smartReplySuggestions = [];
		smartReplyError = '';
	}

	// -------------------------------------------------------------------------
	// CRITICAL: Validate that message data has actual content, not just exists
	// -------------------------------------------------------------------------
	function isValidMessage(msg: ClassifiedMessage | null | undefined): boolean {
		if (!msg) return false;

		// Must have valid sender info (at least name OR address)
		const hasSender = !!(msg.from?.emailAddress?.name || msg.from?.emailAddress?.address);
		if (!hasSender) {
			console.warn('[Message Detail] Invalid message: missing sender info');
			return false;
		}

		// Must have valid date
		if (!msg.received_at) {
			console.warn('[Message Detail] Invalid message: missing receivedDateTime');
			return false;
		}

		const dateObj = new Date(msg.received_at);
		if (isNaN(dateObj.getTime())) {
			console.warn('[Message Detail] Invalid message: invalid date format', msg.received_at);
			return false;
		}

		return true;
	}

	// Helper to load demo data with fallbacks
	function loadDemoData(messageId: string): boolean {
		let demoMessage = getDemoMessageForDetail(messageId);

		// If specific ID not found, use first demo message
		if (!demoMessage) {
			demoMessage = getDemoMessageForDetail('demo-work-primary-1');
		}

		if (demoMessage) {
			message = demoMessage;
			attachments = getDemoAttachments();
			threadMessages = getDemoThreadMessages(messageId);
			error = null;
			return true;
		}

		return false;
	}

	onMount(async () => {
		try {
			// -------------------------------------------------------------------------
			// CRITICAL FIX: Check if API data is VALID, not just present
			// Fall back to demo data if:
			// - No initial message
			// - API data is malformed (missing sender/date)
			// - Explicit demo mode
			// -------------------------------------------------------------------------

			const apiDataIsInvalid = !isValidMessage(data.initialMessage);

			if (apiDataIsInvalid || shouldUseDemoData) {
				// Use demo data as fallback
				console.info(
					'[Message Detail] Using demo data - API data invalid:',
					apiDataIsInvalid,
					'demo mode:',
					shouldUseDemoData
				);

				if (loadDemoData(data.messageId)) {
					isLoading = false;
					return;
				} else {
					error = 'Message not found';
					isLoading = false;
					return;
				}
			}

			// Real mode: API data is valid, use it
			// At this point we know data.initialMessage is valid (passed isValidMessage check)
			message = data.initialMessage!;

			// Fetch thread messages and attachments from API
			try {
				// Fetch attachments if message has them
				if (message && message.hasAttachments) {
					const fetchedAttachments = await getAttachments(data.messageId);
					attachments = fetchedAttachments.length > 0 ? fetchedAttachments : getDemoAttachments();
				}

				// Fetch thread messages
				isLoadingThread = true;
				const fetchedThread = await getThreadMessages(data.messageId);
				if (message) {
					threadMessages = fetchedThread.length > 0 ? fetchedThread : [message];
				} else {
					threadMessages = fetchedThread;
				}
				isLoadingThread = false;
			} catch (e) {
				// Fall back to demo data if API fails
				console.warn('Failed to fetch thread/attachments, using demo data:', e);
				if (message) {
					attachments = message.hasAttachments ? getDemoAttachments() : [];
					threadMessages = [message];
				}
				isLoadingThread = false;
			}

			isLoading = false;

			// Mark as read after viewing (only in real mode)
			if (message && !message.isRead && !shouldUseDemoData) {
				// Small delay to make the "unread" indicator visible briefly
				setTimeout(() => {
					if (message) {
						messagesStore.markAsRead(message.id);
						message = { ...message, isRead: true };
					}
				}, 2000);
			}

			// Initialize AI store with message ID and check AI status
			aiStore.setActiveMessage(message.id);
			if (data.aiStatus) {
				aiStore.checkAIStatus(data.aiStatus.blockedByGPC);
			} else {
				aiStore.checkAIStatus();
			}
		} catch (e) {
			// Last resort: try demo data on any error
			console.error('Error loading message, falling back to demo:', e);
			if (loadDemoData(data.messageId)) {
				isLoading = false;
			} else {
				error = e instanceof Error ? e.message : 'Failed to load message';
				isLoading = false;
			}
		}
	});
</script>

<svelte:head>
	<title>{message?.subject || 'Message'} | Mysa Mail</title>
	<meta name="description" content="View email message" />
</svelte:head>

{#if isLoading}
	<SkeletonMessage />
{:else if error && !message}
	<div class="flex items-center justify-center h-full min-h-[400px]">
		<div class="text-center max-w-md">
			<div
				class="w-16 h-16 bg-accent-red/10 rounded-full flex items-center justify-center mx-auto mb-4"
			>
				<svg
					class="w-8 h-8 text-accent-red"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
					/>
				</svg>
			</div>
			<h2 class="text-lg font-semibold text-text-primary mb-2">Unable to load message</h2>
			<p class="text-text-secondary mb-4">{error}</p>
			<a href={backHref} class="inline-flex items-center gap-2 text-accent-blue hover:underline">
				<svg
					class="w-4 h-4"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M15 19l-7-7 7-7"
					/>
				</svg>
				Go back to {backLabel}
			</a>
		</div>
	</div>
{:else if message}
	<div class="flex flex-col lg:flex-row h-full overflow-hidden">
		<!-- Main content area -->
		<main class="flex-1 overflow-y-auto p-4 md:p-6">
			<div class="max-w-3xl mx-auto lg:mx-0">
				<!-- Header with back button, subject, and badges -->
				<MessageHeader {message} {backHref} {backLabel} />

				<!-- Thread/Single View Toggle -->
				{#if hasThread}
					<div
						class="flex items-center justify-between mb-4 p-3 rounded-lg bg-bg-secondary dark:bg-dark-surface-secondary border border-bg-tertiary dark:border-dark-border"
					>
						<div class="flex items-center gap-3">
							<ThreadIndicator count={threadMessages.length} unreadCount={threadUnreadCount} />
							<span class="text-sm text-text-secondary dark:text-dark-text-secondary">
								This message is part of a conversation
							</span>
						</div>
						<button
							type="button"
							class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-md
							       {viewMode === 'thread'
								? 'bg-accent-blue/10 text-accent-blue'
								: 'text-text-secondary dark:text-dark-text-secondary hover:bg-bg-tertiary dark:hover:bg-dark-surface-tertiary'}
							       transition-colors"
							on:click={toggleViewMode}
						>
							{#if viewMode === 'thread'}
								<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
									/>
								</svg>
								Single Message
							{:else}
								<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
									/>
								</svg>
								View Thread
							{/if}
						</button>
					</div>
				{/if}

				<!-- Action toolbar -->
				<MessageActions
					{message}
					on:archive={handleArchive}
					on:move={handleMove}
					on:toggleRead={handleToggleRead}
					on:delete={handleDelete}
				/>

				<!-- Smart Reply Section -->
				{#if shouldShowSmartReply}
					<div
						class="mt-4 p-3 rounded-lg border border-bg-tertiary dark:border-dark-border bg-bg-secondary dark:bg-dark-surface-secondary"
					>
						<div class="flex items-center justify-between">
							<div class="flex items-center gap-2">
								<svg
									class="w-4 h-4 text-accent-blue"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
									/>
								</svg>
								<span class="text-sm font-medium text-text-primary dark:text-dark-text-primary">
									Smart Reply Available
								</span>
							</div>
							{#if aiAvailability.blockedByGPC}
								<GPCNotice />
							{:else}
								<SmartReplyButton
									loading={isGeneratingReplies}
									disabled={!aiAvailability.available}
									size="sm"
									on:click={handleSmartReplyClick}
								/>
							{/if}
						</div>
					</div>
				{/if}

				<!-- Sender info and metadata -->
				<MessageMeta {message} />

				<!-- Email body content -->
				<MessageBody {message} />

				<!-- Attachments - always show in demo mode -->
				<AttachmentList {attachments} messageId={message.id} />

				<!-- Thread view (when in thread mode) -->
				{#if hasThread && viewMode === 'thread'}
					<div class="mt-6">
						<ThreadView
							messages={threadMessages}
							currentMessageId={message.id}
							showSummary={true}
							showInlineReply={true}
							isLoading={isLoadingThread}
						/>
					</div>
				{/if}
			</div>
		</main>

		<!-- Sidebar with classification and quick actions (desktop) -->
		<aside
			class="w-80 border-l border-bg-tertiary dark:border-dark-border bg-bg-primary dark:bg-dark-surface overflow-y-auto p-4 hidden lg:block"
		>
			<MessageSidebar
				{message}
				threadCount={threadMessages.length}
				onAddTag={handleAddTag}
				onRemoveTag={handleRemoveTag}
			/>
		</aside>

		<!-- Mobile sidebar as bottom sheet toggle -->
		{#if $isMobile}
			<div
				class="lg:hidden p-4 border-t border-bg-tertiary dark:border-dark-border bg-bg-secondary dark:bg-dark-surface-secondary"
			>
				<div class="flex items-center justify-between mb-3">
					<h3 class="text-sm font-medium text-text-primary dark:text-dark-text-primary">
						Classification
					</h3>
					<span class="px-2 py-1 text-xs font-medium rounded bg-accent-blue/10 text-accent-blue">
						{message.classification?.bucket
							? message.classification.bucket.replace(/_/g, ' ')
							: 'Uncategorized'}
					</span>
				</div>
				{#if message.classification?.overlayTags?.length}
					<div class="flex flex-wrap gap-1.5">
						{#each message.classification.overlayTags as tag}
							<span
								class="px-2 py-0.5 text-xs rounded-full bg-bg-tertiary dark:bg-dark-surface-tertiary text-text-secondary dark:text-dark-text-secondary"
							>
								{tag.replace(/_/g, ' ')}
							</span>
						{/each}
					</div>
				{/if}
			</div>
		{/if}
	</div>
{/if}

<!-- Smart Reply Modal -->
<SmartReplyModal
	bind:open={showSmartReplyModal}
	suggestions={smartReplySuggestions}
	loading={isGeneratingReplies}
	error={smartReplyError}
	recipientName={message?.from?.emailAddress?.name || ''}
	subject={message?.subject || ''}
	on:close={handleCloseSmartReply}
	on:select={handleSelectSuggestion}
	on:edit={handleEditSuggestion}
	on:regenerate={handleRegenerateSuggestions}
/>

<!-- Delete Message Confirmation Modal -->
<Modal
	bind:open={showDeleteConfirmModal}
	title="Delete Message"
	danger
	on:close={() => (showDeleteConfirmModal = false)}
>
	<div class="space-y-4">
		<!-- Message preview -->
		{#if message}
			<div class="p-3 bg-bg-secondary dark:bg-dark-surface-tertiary rounded-lg">
				<p class="text-xs text-text-muted uppercase tracking-wider mb-1">Subject</p>
				<p
					class="font-medium text-text-primary dark:text-dark-text-primary truncate"
					title={message.subject}
				>
					{message.subject || '(No subject)'}
				</p>
				{#if message.from?.emailAddress}
					<p class="text-sm text-text-secondary dark:text-dark-text-secondary mt-1">
						From: {message.from.name || message.from.email}
					</p>
				{/if}
			</div>
		{/if}

		<!-- Warning info -->
		<div class="p-3 bg-accent-red/5 border border-accent-red/20 rounded-lg">
			<div class="flex items-start gap-2">
				<svg
					class="w-5 h-5 text-accent-red flex-shrink-0 mt-0.5"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
					/>
				</svg>
				<div>
					<p class="font-medium text-text-primary dark:text-dark-text-primary">
						This action will move the message to Deleted Items
					</p>
					<p class="text-sm text-text-secondary dark:text-dark-text-secondary mt-1">
						You can restore the message from your Deleted Items folder if needed.
					</p>
				</div>
			</div>
		</div>

		<!-- Confirmation text -->
		<p class="text-sm text-text-secondary dark:text-dark-text-secondary">
			Are you sure you want to delete this message?
		</p>
	</div>

	<svelte:fragment slot="footer">
		<Button variant="ghost" on:click={() => (showDeleteConfirmModal = false)}>Cancel</Button>
		<Button variant="danger" on:click={confirmDelete}>Delete Message</Button>
	</svelte:fragment>
</Modal>
