<script lang="ts">
	/**
	 * ComposeModal.svelte - Full-featured email composition modal
	 *
	 * Features:
	 * - New composition, Reply, Reply All, Forward
	 * - Rich text editing with formatting toolbar
	 * - Recipient autocomplete (To, CC, BCC)
	 * - Attachment upload with drag-and-drop
	 * - Auto-save drafts
	 * - Send confirmation with safety check
	 */

	import { createEventDispatcher, onMount, onDestroy } from 'svelte';
	import { fade, fly } from 'svelte/transition';
	import { Modal, Button, IconButton } from '$lib/components/ui';
	import { toast } from '$lib/stores/toasts';
	import {
		createDraft,
		updateDraft,
		sendDraft,
		addAttachment,
		listAttachments,
		removeAttachment,
		type Draft,
		type DraftType,
		type Recipient,
		type Attachment,
		type CreateDraftRequest
	} from '$lib/api/endpoints/drafts';
	import type { ClassifiedMessage } from '$lib/types/api';

	// Props
	export let open = false;
	export let mode: DraftType = 'new';
	export let replyToMessage: ClassifiedMessage | null = null;
	export let existingDraft: Draft | null = null;

	const dispatch = createEventDispatcher<{
		close: void;
		sent: { draftId: string };
		saved: { draft: Draft };
	}>();

	// State
	let draft: Draft | null = existingDraft;
	let subject = '';
	let body = '';
	let toRecipients: Recipient[] = [];
	let ccRecipients: Recipient[] = [];
	let bccRecipients: Recipient[] = [];
	let showCc = false;
	let showBcc = false;
	let attachments: Attachment[] = [];
	let isSaving = false;
	let isSending = false;
	let showSendConfirm = false;
	let isDirty = false;
	let lastSavedAt: Date | null = null;
	let autoSaveTimer: ReturnType<typeof setTimeout> | null = null;

	// Input refs
	let toInput = '';
	let ccInput = '';
	let bccInput = '';
	let bodyEditor: HTMLDivElement;

	// Initialize based on mode
	$: if (open) {
		initializeCompose();
	}

	function initializeCompose() {
		if (existingDraft) {
			// Editing existing draft
			draft = existingDraft;
			subject = existingDraft.subject;
			body = existingDraft.bodyPreview; // TODO: Get full body
			toRecipients = existingDraft.toRecipients.map((r) => ({ email: r.email, name: r.name }));
			ccRecipients = existingDraft.ccRecipients.map((r) => ({ email: r.email, name: r.name }));
			bccRecipients = existingDraft.bccRecipients.map((r) => ({ email: r.email, name: r.name }));
			showCc = ccRecipients.length > 0;
			showBcc = bccRecipients.length > 0;
		} else if (replyToMessage && (mode === 'reply' || mode === 'reply_all')) {
			// Reply to message
			const originalSubject = replyToMessage.subject || '';
			subject = originalSubject.startsWith('Re:') ? originalSubject : `Re: ${originalSubject}`;

			// Set To recipients
			if (replyToMessage.from?.emailAddress) {
				toRecipients = [
					{
						email: replyToMessage.from.emailAddress.address,
						name: replyToMessage.from.emailAddress.name
					}
				];
			}

			// Reply All: add other recipients
			if (mode === 'reply_all') {
				replyToMessage.toRecipients?.forEach((r) => {
					if (r.emailAddress?.address) {
						toRecipients.push({
							email: r.emailAddress.address,
							name: r.emailAddress.name
						});
					}
				});
				replyToMessage.ccRecipients?.forEach((r) => {
					if (r.emailAddress?.address) {
						ccRecipients.push({
							email: r.emailAddress.address,
							name: r.emailAddress.name
						});
					}
				});
				showCc = ccRecipients.length > 0;
			}

			// Quote original message
			const originalDate = replyToMessage.receivedDateTime
				? new Date(replyToMessage.receivedDateTime).toLocaleString()
				: '';
			const originalSender =
				replyToMessage.from?.emailAddress?.name ||
				replyToMessage.from?.emailAddress?.address ||
				'Unknown';
			body = `<br><br><div style="border-left: 2px solid #ccc; padding-left: 12px; margin-left: 0; color: #666;">
				<p>On ${originalDate}, ${originalSender} wrote:</p>
				<p>${replyToMessage.bodyPreview || ''}</p>
			</div>`;
		} else if (replyToMessage && mode === 'forward') {
			// Forward message
			const originalSubject = replyToMessage.subject || '';
			subject = originalSubject.startsWith('Fwd:') ? originalSubject : `Fwd: ${originalSubject}`;
			toRecipients = [];

			// Include original message
			const originalDate = replyToMessage.receivedDateTime
				? new Date(replyToMessage.receivedDateTime).toLocaleString()
				: '';
			const originalSender = replyToMessage.from?.emailAddress?.address || 'Unknown';
			body = `<br><br><div style="border-top: 1px solid #ccc; padding-top: 12px;">
				<p><strong>---------- Forwarded message ----------</strong></p>
				<p>From: ${originalSender}</p>
				<p>Date: ${originalDate}</p>
				<p>Subject: ${replyToMessage.subject || ''}</p>
				<br>
				<p>${replyToMessage.bodyPreview || ''}</p>
			</div>`;
		} else {
			// New composition
			subject = '';
			body = '';
			toRecipients = [];
			ccRecipients = [];
			bccRecipients = [];
		}

		isDirty = false;
		lastSavedAt = null;
	}

	// Auto-save functionality
	function scheduleAutoSave() {
		if (autoSaveTimer) clearTimeout(autoSaveTimer);
		autoSaveTimer = setTimeout(saveDraft, 5000); // Auto-save after 5s of inactivity
	}

	function markDirty() {
		isDirty = true;
		scheduleAutoSave();
	}

	// Recipient handling
	function addRecipient(field: 'to' | 'cc' | 'bcc', email: string) {
		const trimmed = email.trim();
		if (!trimmed || !isValidEmail(trimmed)) return;

		const recipient: Recipient = { email: trimmed };

		switch (field) {
			case 'to':
				if (!toRecipients.some((r) => r.email === trimmed)) {
					toRecipients = [...toRecipients, recipient];
				}
				toInput = '';
				break;
			case 'cc':
				if (!ccRecipients.some((r) => r.email === trimmed)) {
					ccRecipients = [...ccRecipients, recipient];
				}
				ccInput = '';
				break;
			case 'bcc':
				if (!bccRecipients.some((r) => r.email === trimmed)) {
					bccRecipients = [...bccRecipients, recipient];
				}
				bccInput = '';
				break;
		}
		markDirty();
	}

	function removeRecipient(field: 'to' | 'cc' | 'bcc', email: string) {
		switch (field) {
			case 'to':
				toRecipients = toRecipients.filter((r) => r.email !== email);
				break;
			case 'cc':
				ccRecipients = ccRecipients.filter((r) => r.email !== email);
				break;
			case 'bcc':
				bccRecipients = bccRecipients.filter((r) => r.email !== email);
				break;
		}
		markDirty();
	}

	function handleRecipientKeydown(event: KeyboardEvent, field: 'to' | 'cc' | 'bcc') {
		if (event.key === 'Enter' || event.key === ',' || event.key === 'Tab') {
			event.preventDefault();
			const input = field === 'to' ? toInput : field === 'cc' ? ccInput : bccInput;
			if (input.trim()) {
				addRecipient(field, input.replace(',', ''));
			}
		}
	}

	function isValidEmail(email: string): boolean {
		return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
	}

	// File attachment handling
	function handleFileDrop(event: DragEvent) {
		event.preventDefault();
		const files = event.dataTransfer?.files;
		if (files) {
			handleFiles(Array.from(files));
		}
	}

	function handleFileSelect(event: Event) {
		const input = event.target as HTMLInputElement;
		if (input.files) {
			handleFiles(Array.from(input.files));
		}
	}

	async function handleFiles(files: File[]) {
		if (!draft) {
			// Need to create draft first
			await saveDraft();
		}

		for (const file of files) {
			if (file.size > 7.5 * 1024 * 1024) {
				toast.error(`File too large: ${file.name}`, {
					description: 'Maximum file size is 7.5MB'
				});
				continue;
			}

			try {
				const base64 = await fileToBase64(file);
				const attachment = await addAttachment(draft!.id, {
					filename: file.name,
					contentType: file.type || 'application/octet-stream',
					contentBytes: base64
				});
				attachments = [...attachments, attachment];
				toast.success(`Attached: ${file.name}`);
			} catch (e) {
				toast.error(`Failed to attach: ${file.name}`);
			}
		}
	}

	function fileToBase64(file: File): Promise<string> {
		return new Promise((resolve, reject) => {
			const reader = new FileReader();
			reader.onload = () => {
				const result = reader.result as string;
				// Remove data URL prefix
				const base64 = result.split(',')[1];
				resolve(base64);
			};
			reader.onerror = reject;
			reader.readAsDataURL(file);
		});
	}

	async function handleRemoveAttachment(attachmentId: string) {
		if (!draft) return;
		try {
			await removeAttachment(draft.id, attachmentId);
			attachments = attachments.filter((a) => a.id !== attachmentId);
			toast.success('Attachment removed');
		} catch (e) {
			toast.error('Failed to remove attachment');
		}
	}

	// Save draft
	async function saveDraft() {
		if (isSaving) return;
		isSaving = true;

		try {
			const bodyContent = bodyEditor?.innerHTML || body;

			if (draft) {
				// Update existing draft
				draft = await updateDraft(draft.id, {
					subject,
					body: bodyContent,
					bodyType: 'html',
					toRecipients,
					ccRecipients: showCc ? ccRecipients : [],
					bccRecipients: showBcc ? bccRecipients : []
				});
			} else {
				// Create new draft
				const request: CreateDraftRequest = {
					draftType: mode,
					replyToMessageId: replyToMessage?.id,
					subject,
					body: bodyContent,
					bodyType: 'html',
					toRecipients,
					ccRecipients: showCc ? ccRecipients : [],
					bccRecipients: showBcc ? bccRecipients : []
				};
				draft = await createDraft(request);
			}

			isDirty = false;
			lastSavedAt = new Date();
			dispatch('saved', { draft });
		} catch (e) {
			toast.error('Failed to save draft');
			console.error('Save draft error:', e);
		} finally {
			isSaving = false;
		}
	}

	// Send email
	function handleSendClick() {
		if (toRecipients.length === 0) {
			toast.error('Please add at least one recipient');
			return;
		}
		if (!subject.trim()) {
			toast.warning('Subject is empty', {
				description: 'Are you sure you want to send without a subject?'
			});
		}
		showSendConfirm = true;
	}

	async function confirmSend() {
		showSendConfirm = false;
		isSending = true;

		try {
			// Save draft first if dirty or no draft exists
			if (isDirty || !draft) {
				await saveDraft();
			}

			if (!draft) {
				throw new Error('Failed to create draft');
			}

			// Send with confirmation
			const result = await sendDraft({
				draftId: draft.id,
				confirm: true
			});

			if (result.status === 'sent') {
				toast.success('Email sent!', {
					description: `To: ${toRecipients.map((r) => r.email).join(', ')}`
				});
				dispatch('sent', { draftId: draft.id });
				handleClose();
			} else if (result.status === 'pending_approval') {
				toast.info('Send requires approval', {
					description: result.error || 'Please confirm to send'
				});
			} else {
				throw new Error(result.error || 'Send failed');
			}
		} catch (e) {
			toast.error('Failed to send email', {
				description: e instanceof Error ? e.message : 'Unknown error'
			});
		} finally {
			isSending = false;
		}
	}

	// Close handling
	function handleClose() {
		if (isDirty) {
			// Could prompt to save, for now just save
			saveDraft();
		}
		if (autoSaveTimer) clearTimeout(autoSaveTimer);
		open = false;
		dispatch('close');
	}

	// Text formatting
	function execCommand(command: string, value?: string) {
		document.execCommand(command, false, value);
		bodyEditor?.focus();
		markDirty();
	}

	// Cleanup
	onDestroy(() => {
		if (autoSaveTimer) clearTimeout(autoSaveTimer);
	});

	// Get title based on mode
	$: modalTitle = {
		new: 'New Message',
		reply: 'Reply',
		reply_all: 'Reply All',
		forward: 'Forward'
	}[mode];

	function formatFileSize(bytes: number): string {
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
	}
</script>

{#if open}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center"
		transition:fade={{ duration: 150 }}
		role="dialog"
		aria-modal="true"
		aria-labelledby="compose-title"
	>
		<!-- Backdrop -->
		<button
			type="button"
			class="absolute inset-0 bg-black/50"
			on:click={handleClose}
			aria-label="Close compose"
		/>

		<!-- Modal -->
		<div
			class="relative w-full max-w-3xl max-h-[90vh] mx-4
			       bg-white dark:bg-dark-surface rounded-xl shadow-2xl
			       flex flex-col overflow-hidden"
			transition:fly={{ y: 20, duration: 200 }}
			on:drop={handleFileDrop}
			on:dragover|preventDefault
			role="document"
		>
			<!-- Header -->
			<div
				class="flex items-center justify-between px-4 py-3
				       border-b border-bg-tertiary dark:border-dark-border"
			>
				<h2
					id="compose-title"
					class="text-lg font-semibold text-text-primary dark:text-dark-text-primary"
				>
					{modalTitle}
				</h2>
				<div class="flex items-center gap-2">
					{#if lastSavedAt}
						<span class="text-xs text-text-muted dark:text-dark-text-muted">
							Saved {lastSavedAt.toLocaleTimeString()}
						</span>
					{/if}
					{#if isSaving}
						<span class="text-xs text-accent-blue">Saving...</span>
					{/if}
					<IconButton tooltip="Close" on:click={handleClose}>
						<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M6 18L18 6M6 6l12 12"
							/>
						</svg>
					</IconButton>
				</div>
			</div>

			<!-- Recipients -->
			<div class="px-4 py-2 space-y-2 border-b border-bg-tertiary dark:border-dark-border">
				<!-- To -->
				<div class="flex items-start gap-2">
					<label
						for="compose-to"
						class="w-12 pt-2 text-sm text-text-muted dark:text-dark-text-muted">To:</label
					>
					<div class="flex-1 flex flex-wrap items-center gap-1 min-h-[36px]">
						{#each toRecipients as recipient}
							<span
								class="inline-flex items-center gap-1 px-2 py-1 rounded-full
								       bg-accent-blue/10 text-accent-blue text-sm"
							>
								{recipient.name || recipient.email}
								<button
									type="button"
									class="hover:text-accent-red transition-colors"
									on:click={() => removeRecipient('to', recipient.email)}
									aria-label="Remove {recipient.email}"
								>
									<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M6 18L18 6M6 6l12 12"
										/>
									</svg>
								</button>
							</span>
						{/each}
						<input
							id="compose-to"
							type="email"
							bind:value={toInput}
							on:keydown={(e) => handleRecipientKeydown(e, 'to')}
							on:blur={() => toInput.trim() && addRecipient('to', toInput)}
							placeholder={toRecipients.length === 0 ? 'Add recipients...' : ''}
							class="flex-1 min-w-[150px] px-2 py-1 bg-transparent
							       text-text-primary dark:text-dark-text-primary text-sm
							       placeholder:text-text-muted dark:placeholder:text-dark-text-muted
							       focus:outline-none"
						/>
					</div>
					{#if !showCc || !showBcc}
						<div class="flex items-center gap-1 pt-1">
							{#if !showCc}
								<button
									type="button"
									class="text-xs text-text-muted hover:text-accent-blue transition-colors"
									on:click={() => (showCc = true)}
								>
									Cc
								</button>
							{/if}
							{#if !showBcc}
								<button
									type="button"
									class="text-xs text-text-muted hover:text-accent-blue transition-colors"
									on:click={() => (showBcc = true)}
								>
									Bcc
								</button>
							{/if}
						</div>
					{/if}
				</div>

				<!-- CC -->
				{#if showCc}
					<div class="flex items-start gap-2" transition:fly={{ y: -10, duration: 150 }}>
						<label
							for="compose-cc"
							class="w-12 pt-2 text-sm text-text-muted dark:text-dark-text-muted">Cc:</label
						>
						<div class="flex-1 flex flex-wrap items-center gap-1 min-h-[36px]">
							{#each ccRecipients as recipient}
								<span
									class="inline-flex items-center gap-1 px-2 py-1 rounded-full
									       bg-bg-tertiary dark:bg-dark-surface-tertiary text-text-secondary text-sm"
								>
									{recipient.name || recipient.email}
									<button
										type="button"
										class="hover:text-accent-red transition-colors"
										on:click={() => removeRecipient('cc', recipient.email)}
									>
										<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												stroke-width="2"
												d="M6 18L18 6M6 6l12 12"
											/>
										</svg>
									</button>
								</span>
							{/each}
							<input
								id="compose-cc"
								type="email"
								bind:value={ccInput}
								on:keydown={(e) => handleRecipientKeydown(e, 'cc')}
								on:blur={() => ccInput.trim() && addRecipient('cc', ccInput)}
								class="flex-1 min-w-[150px] px-2 py-1 bg-transparent
								       text-text-primary dark:text-dark-text-primary text-sm
								       focus:outline-none"
							/>
						</div>
					</div>
				{/if}

				<!-- BCC -->
				{#if showBcc}
					<div class="flex items-start gap-2" transition:fly={{ y: -10, duration: 150 }}>
						<label
							for="compose-bcc"
							class="w-12 pt-2 text-sm text-text-muted dark:text-dark-text-muted">Bcc:</label
						>
						<div class="flex-1 flex flex-wrap items-center gap-1 min-h-[36px]">
							{#each bccRecipients as recipient}
								<span
									class="inline-flex items-center gap-1 px-2 py-1 rounded-full
									       bg-amber-100 dark:bg-amber-900/30 text-amber-700 dark:text-amber-300 text-sm"
								>
									{recipient.name || recipient.email}
									<button
										type="button"
										class="hover:text-accent-red transition-colors"
										on:click={() => removeRecipient('bcc', recipient.email)}
									>
										<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												stroke-width="2"
												d="M6 18L18 6M6 6l12 12"
											/>
										</svg>
									</button>
								</span>
							{/each}
							<input
								id="compose-bcc"
								type="email"
								bind:value={bccInput}
								on:keydown={(e) => handleRecipientKeydown(e, 'bcc')}
								on:blur={() => bccInput.trim() && addRecipient('bcc', bccInput)}
								class="flex-1 min-w-[150px] px-2 py-1 bg-transparent
								       text-text-primary dark:text-dark-text-primary text-sm
								       focus:outline-none"
							/>
						</div>
					</div>
				{/if}
			</div>

			<!-- Subject -->
			<div class="px-4 py-2 border-b border-bg-tertiary dark:border-dark-border">
				<input
					type="text"
					bind:value={subject}
					on:input={markDirty}
					placeholder="Subject"
					class="w-full px-0 py-1 bg-transparent
					       text-text-primary dark:text-dark-text-primary
					       placeholder:text-text-muted dark:placeholder:text-dark-text-muted
					       focus:outline-none text-base font-medium"
				/>
			</div>

			<!-- Formatting Toolbar -->
			<div
				class="flex items-center gap-1 px-4 py-2
				       border-b border-bg-tertiary dark:border-dark-border"
			>
				<button
					type="button"
					class="p-2 rounded hover:bg-bg-secondary dark:hover:bg-dark-surface-secondary transition-colors"
					on:click={() => execCommand('bold')}
					title="Bold (Ctrl+B)"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="3"
							d="M6 4h8a4 4 0 014 4 4 4 0 01-4 4H6z"
						/>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="3"
							d="M6 12h9a4 4 0 014 4 4 4 0 01-4 4H6z"
						/>
					</svg>
				</button>
				<button
					type="button"
					class="p-2 rounded hover:bg-bg-secondary dark:hover:bg-dark-surface-secondary transition-colors"
					on:click={() => execCommand('italic')}
					title="Italic (Ctrl+I)"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10 4h4m-2 0v16m-4 0h8"
							transform="skewX(-10)"
						/>
					</svg>
				</button>
				<button
					type="button"
					class="p-2 rounded hover:bg-bg-secondary dark:hover:bg-dark-surface-secondary transition-colors"
					on:click={() => execCommand('underline')}
					title="Underline (Ctrl+U)"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 4v6a6 6 0 0012 0V4M4 20h16"
						/>
					</svg>
				</button>
				<div class="w-px h-4 bg-bg-tertiary dark:bg-dark-border mx-1" />
				<button
					type="button"
					class="p-2 rounded hover:bg-bg-secondary dark:hover:bg-dark-surface-secondary transition-colors"
					on:click={() => execCommand('insertUnorderedList')}
					title="Bullet list"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M4 6h16M4 12h16M4 18h16"
						/>
					</svg>
				</button>
				<button
					type="button"
					class="p-2 rounded hover:bg-bg-secondary dark:hover:bg-dark-surface-secondary transition-colors"
					on:click={() => {
						const url = prompt('Enter URL:');
						if (url) execCommand('createLink', url);
					}}
					title="Insert link"
				>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1"
						/>
					</svg>
				</button>
			</div>

			<!-- Body Editor -->
			<div class="flex-1 overflow-auto p-4">
				<div
					bind:this={bodyEditor}
					contenteditable="true"
					on:input={markDirty}
					class="min-h-[200px] w-full
					       text-text-primary dark:text-dark-text-primary
					       focus:outline-none
					       prose prose-sm dark:prose-invert max-w-none"
					role="textbox"
					aria-label="Email body"
					aria-multiline="true"
				>
					{@html body}
				</div>
			</div>

			<!-- Attachments -->
			{#if attachments.length > 0}
				<div class="px-4 py-2 border-t border-bg-tertiary dark:border-dark-border">
					<div class="flex flex-wrap gap-2">
						{#each attachments as attachment}
							<div
								class="flex items-center gap-2 px-3 py-1.5 rounded-lg
								       bg-bg-secondary dark:bg-dark-surface-secondary"
							>
								<svg
									class="w-4 h-4 text-text-muted"
									fill="none"
									stroke="currentColor"
									viewBox="0 0 24 24"
								>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
									/>
								</svg>
								<span class="text-sm text-text-secondary dark:text-dark-text-secondary">
									{attachment.name}
								</span>
								<span class="text-xs text-text-muted">
									({formatFileSize(attachment.size)})
								</span>
								<button
									type="button"
									class="text-text-muted hover:text-accent-red transition-colors"
									on:click={() => handleRemoveAttachment(attachment.id)}
									aria-label="Remove {attachment.name}"
								>
									<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
										<path
											stroke-linecap="round"
											stroke-linejoin="round"
											stroke-width="2"
											d="M6 18L18 6M6 6l12 12"
										/>
									</svg>
								</button>
							</div>
						{/each}
					</div>
				</div>
			{/if}

			<!-- Footer -->
			<div
				class="flex items-center justify-between px-4 py-3
				       border-t border-bg-tertiary dark:border-dark-border"
			>
				<div class="flex items-center gap-2">
					<!-- Attachment button -->
					<label
						class="inline-flex items-center gap-2 px-3 py-2 rounded-md cursor-pointer
						       bg-bg-secondary dark:bg-dark-surface-secondary
						       text-text-secondary dark:text-dark-text-secondary text-sm
						       hover:bg-bg-tertiary dark:hover:bg-dark-border transition-colors"
					>
						<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
							/>
						</svg>
						Attach
						<input type="file" multiple class="hidden" on:change={handleFileSelect} />
					</label>
				</div>

				<div class="flex items-center gap-2">
					<Button variant="ghost" on:click={saveDraft} disabled={isSaving || !isDirty}>
						{isSaving ? 'Saving...' : 'Save Draft'}
					</Button>
					<Button
						variant="primary"
						on:click={handleSendClick}
						disabled={isSending || toRecipients.length === 0}
					>
						{#if isSending}
							<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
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
							Sending...
						{:else}
							<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
								/>
							</svg>
							Send
						{/if}
					</Button>
				</div>
			</div>
		</div>
	</div>
{/if}

<!-- Send Confirmation Modal -->
{#if showSendConfirm}
	<div
		class="fixed inset-0 z-[60] flex items-center justify-center"
		transition:fade={{ duration: 100 }}
	>
		<button
			type="button"
			class="absolute inset-0 bg-black/50"
			on:click={() => (showSendConfirm = false)}
			aria-label="Cancel"
		/>
		<div
			class="relative bg-white dark:bg-dark-surface rounded-xl shadow-2xl p-6 max-w-md mx-4"
			transition:fly={{ y: 10, duration: 150 }}
		>
			<h3 class="text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-2">
				Send this email?
			</h3>
			<p class="text-sm text-text-secondary dark:text-dark-text-secondary mb-4">
				This will send your message to:
			</p>
			<div class="bg-bg-secondary dark:bg-dark-surface-secondary rounded-lg p-3 mb-4">
				<p class="text-sm font-medium text-text-primary dark:text-dark-text-primary">
					{toRecipients.map((r) => r.name || r.email).join(', ')}
				</p>
				{#if subject}
					<p class="text-xs text-text-muted dark:text-dark-text-muted mt-1">
						Subject: {subject}
					</p>
				{/if}
			</div>
			<div class="flex justify-end gap-2">
				<Button variant="ghost" on:click={() => (showSendConfirm = false)}>Cancel</Button>
				<Button variant="primary" on:click={confirmSend}>
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
						/>
					</svg>
					Send Now
				</Button>
			</div>
		</div>
	</div>
{/if}
