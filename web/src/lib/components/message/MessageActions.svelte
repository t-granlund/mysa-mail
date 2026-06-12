<script lang="ts">
	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { Button, IconButton } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import { toast } from '$lib/stores/toasts';
	import { composeStore } from '$lib/stores';
	import { SmartReplyButton, SmartReplyModal } from '$lib/components/ai';
	import { generateReplies, type ReplySuggestion } from '$lib/api/endpoints/ai';
	import type { ClassifiedMessage, StorageBucket } from '$lib/types/api';

	export let message: ClassifiedMessage;

	// Smart Reply state
	let showSmartReplyModal = false;
	let smartReplyLoading = false;
	let smartReplyError = '';
	let replySuggestions: ReplySuggestion[] = [];

	const dispatch = createEventDispatcher<{
		reply: void;
		replyWithContent: string;
		forward: void;
		archive: void;
		move: StorageBucket;
		toggleRead: void;
		addTag: string;
		delete: void;
	}>();

	let showMoveDropdown = false;
	let showMoreDropdown = false;
	let moveDropdownRef: HTMLDivElement;
	let moreDropdownRef: HTMLDivElement;

	const bucketItems: { id: StorageBucket; label: string }[] = [
		{ id: 'work_primary', label: 'Work Primary' },
		{ id: 'work_brand_a', label: 'Work Brand A' },
		{ id: 'work_brand_b', label: 'Lash Lounge' },
		{ id: 'work_brand_c', label: 'Work Brand C' },
		{ id: 'subscriptions_review', label: 'Subscriptions' },
		{ id: 'receipts_invoices', label: 'Receipts' },
		{ id: 'reference', label: 'Reference' },
		{ id: 'archive', label: 'Archive' }
	];

	// Close dropdowns on click outside
	function handleClickOutside(event: MouseEvent) {
		const target = event.target as Node;
		if (showMoveDropdown && moveDropdownRef && !moveDropdownRef.contains(target)) {
			showMoveDropdown = false;
		}
		if (showMoreDropdown && moreDropdownRef && !moreDropdownRef.contains(target)) {
			showMoreDropdown = false;
		}
	}

	// Close dropdowns on escape key
	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape') {
			showMoveDropdown = false;
			showMoreDropdown = false;
		}
	}

	onMount(() => {
		document.addEventListener('click', handleClickOutside);
		document.addEventListener('keydown', handleKeydown);
	});

	onDestroy(() => {
		if (typeof document !== 'undefined') {
			document.removeEventListener('click', handleClickOutside);
			document.removeEventListener('keydown', handleKeydown);
		}
	});

	function handleReply() {
		composeStore.reply(message);
		dispatch('reply');
	}

	async function handleSmartReply() {
		showSmartReplyModal = true;
		smartReplyLoading = true;
		smartReplyError = '';

		try {
			const result = await generateReplies({
				messageId: message.id,
				numSuggestions: 3,
				includeThreadContext: true
			});
			replySuggestions = result.suggestions || [];
		} catch (e) {
			smartReplyError = e instanceof Error ? e.message : 'Failed to generate suggestions';
			replySuggestions = [];
		} finally {
			smartReplyLoading = false;
		}
	}

	function handleSmartReplySelect(event: CustomEvent<{ suggestion: ReplySuggestion }>) {
		const { suggestion } = event.detail;
		composeStore.replyWithContent(message, suggestion.content);
		dispatch('replyWithContent', suggestion.content);
		showSmartReplyModal = false;
	}

	function handleSmartReplyEdit(event: CustomEvent<{ content: string }>) {
		const { content } = event.detail;
		composeStore.replyWithContent(message, content);
		dispatch('replyWithContent', content);
		showSmartReplyModal = false;
	}

	async function handleSmartReplyRegenerate() {
		smartReplyLoading = true;
		smartReplyError = '';

		try {
			const result = await generateReplies({
				messageId: message.id,
				numSuggestions: 3,
				includeThreadContext: true
			});
			replySuggestions = result.suggestions || [];
		} catch (e) {
			smartReplyError = e instanceof Error ? e.message : 'Failed to generate suggestions';
		} finally {
			smartReplyLoading = false;
		}
	}

	function handleForward() {
		composeStore.forward(message);
		dispatch('forward');
	}

	function handleMoveToBucket(bucket: StorageBucket) {
		dispatch('move', bucket);
		showMoveDropdown = false;
	}
</script>

<div
	class="flex items-center gap-2 p-3 bg-bg-secondary rounded-lg mb-4"
	role="toolbar"
	aria-label="Message actions"
>
	<!-- Primary actions -->
	<Button variant="secondary" size="sm" on:click={handleReply}>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M3 10h10a8 8 0 018 8v2M3 10l6 6m-6-6l6-6"
			/>
		</svg>
		Reply
	</Button>

	<!-- Smart Reply Button -->
	<SmartReplyButton
		size="sm"
		loading={smartReplyLoading && showSmartReplyModal}
		on:click={handleSmartReply}
	/>

	<Button variant="secondary" size="sm" on:click={handleForward}>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M13 7l5 5m0 0l-5 5m5-5H6"
			/>
		</svg>
		Forward
	</Button>

	<div class="w-px h-6 bg-bg-tertiary" aria-hidden="true"></div>

	<Button variant="ghost" size="sm" on:click={() => dispatch('archive')}>
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
			/>
		</svg>
		Archive
	</Button>

	<!-- Move dropdown -->
	<div class="relative" bind:this={moveDropdownRef}>
		<Button
			variant="ghost"
			size="sm"
			on:click={(e) => {
				e.stopPropagation();
				showMoveDropdown = !showMoveDropdown;
				showMoreDropdown = false;
			}}
			aria-expanded={showMoveDropdown}
			aria-haspopup="menu"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
				/>
			</svg>
			Move to...
			<svg
				class="w-3 h-3 ml-1 transition-transform {showMoveDropdown ? 'rotate-180' : ''}"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
			</svg>
		</Button>
		{#if showMoveDropdown}
			<div
				class="absolute top-full left-0 mt-1 w-48 bg-white rounded-lg border border-bg-tertiary shadow-medium z-50 animate-fade-in"
				role="menu"
				aria-label="Move message to bucket"
			>
				{#each bucketItems as item}
					<button
						class="w-full text-left px-3 py-2 text-sm hover:bg-bg-secondary transition-colors first:rounded-t-lg last:rounded-b-lg"
						role="menuitem"
						on:click={() => handleMoveToBucket(item.id)}
					>
						{item.label}
					</button>
				{/each}
			</div>
		{/if}
	</div>

	<div class="flex-1"></div>

	<!-- Secondary actions -->
	<Button variant="ghost" size="sm" on:click={() => dispatch('toggleRead')}>
		{#if message.isRead}
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
				/>
			</svg>
			Mark Unread
		{:else}
			<svg class="w-4 h-4" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
				/>
			</svg>
			Mark Read
		{/if}
	</Button>

	<!-- More dropdown -->
	<div class="relative" bind:this={moreDropdownRef}>
		<IconButton
			tooltip="More actions"
			aria-expanded={showMoreDropdown}
			aria-haspopup="menu"
			on:click={(e) => {
				e.stopPropagation();
				showMoreDropdown = !showMoreDropdown;
				showMoveDropdown = false;
			}}
		>
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"
				/>
			</svg>
		</IconButton>
		{#if showMoreDropdown}
			<div
				class="absolute top-full right-0 mt-1 w-48 bg-white rounded-lg border border-bg-tertiary shadow-medium z-50 animate-fade-in"
				role="menu"
				aria-label="More message actions"
			>
				<button
					class="w-full text-left px-3 py-2 text-sm hover:bg-bg-secondary transition-colors rounded-t-lg flex items-center gap-2"
					role="menuitem"
					on:click={() => {
						window.print();
						showMoreDropdown = false;
					}}
				>
					<Icon name="Printer" size={16} class="text-text-muted" />
					<span>Print</span>
				</button>
				<button
					class="w-full text-left px-3 py-2 text-sm hover:bg-bg-secondary transition-colors flex items-center gap-2"
					role="menuitem"
					on:click={() => {
						// Navigate to rule creation with pre-filled sender
						const sender = message.from?.emailAddress?.address;
						if (sender) {
							window.location.href = `/rules/new?sender=${encodeURIComponent(sender)}`;
						}
						showMoreDropdown = false;
					}}
				>
					<Icon name="ListPlus" size={16} class="text-text-muted" />
					<span>Create Rule</span>
				</button>
				<button
					class="w-full text-left px-3 py-2 text-sm hover:bg-bg-secondary transition-colors flex items-center gap-2"
					role="menuitem"
					on:click={() => {
						if (message.webLink) {
							window.open(message.webLink, '_blank');
						}
						showMoreDropdown = false;
					}}
				>
					<Icon name="ExternalLink" size={16} class="text-text-muted" />
					<span>Open in Outlook</span>
				</button>
				<div class="border-t border-bg-tertiary"></div>
				<button
					class="w-full text-left px-3 py-2 text-sm text-accent-red hover:bg-accent-red/10 transition-colors rounded-b-lg flex items-center gap-2"
					role="menuitem"
					on:click={() => {
						dispatch('delete');
						showMoreDropdown = false;
					}}
				>
					<Icon name="Trash2" size={16} />
					<span>Delete</span>
				</button>
			</div>
		{/if}
	</div>
</div>

<!-- Smart Reply Modal -->
<SmartReplyModal
	bind:open={showSmartReplyModal}
	suggestions={replySuggestions}
	loading={smartReplyLoading}
	error={smartReplyError}
	recipientName={message.from?.emailAddress?.name || ''}
	subject={message.subject || ''}
	on:select={handleSmartReplySelect}
	on:edit={handleSmartReplyEdit}
	on:regenerate={handleSmartReplyRegenerate}
/>
