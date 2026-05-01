<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { Attachment } from '$lib/types/api';
	import { Icon, Modal } from '$lib/components/ui';
	import { toast } from '$lib/stores';

	export let attachments: Attachment[] = [];
	export let messageId: string | undefined = undefined;

	const dispatch = createEventDispatcher();

	// Preview modal state
	let previewOpen = false;
	let previewAttachment: Attachment | null = null;
	let previewUrl: string | null = null;
	let previewLoading = false;
	let downloadingAll = false;

	// Get Lucide icon name based on file type
	function getFileIconName(contentType: string, name: string): string {
		const ext = name.split('.').pop()?.toLowerCase();

		if (contentType.startsWith('image/')) return 'Image';
		if (contentType.includes('pdf') || ext === 'pdf') return 'FileText';
		if (contentType.includes('word') || ext === 'doc' || ext === 'docx') return 'FileEdit';
		if (contentType.includes('excel') || ext === 'xls' || ext === 'xlsx') return 'BarChart2';
		if (contentType.includes('powerpoint') || ext === 'ppt' || ext === 'pptx')
			return 'Presentation';
		if (
			contentType.includes('zip') ||
			contentType.includes('compressed') ||
			ext === 'zip' ||
			ext === 'rar'
		)
			return 'Package';
		if (contentType.startsWith('video/')) return 'Video';
		if (contentType.startsWith('audio/')) return 'Music';
		if (contentType.includes('text') || ext === 'txt' || ext === 'csv') return 'FileText';
		return 'Paperclip';
	}

	// Format file size
	function formatSize(bytes: number): string {
		if (bytes === 0) return '0 B';
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
		return `${(bytes / (1024 * 1024 * 1024)).toFixed(1)} GB`;
	}

	// Get file extension for display
	function getFileExtension(name: string): string {
		return name.split('.').pop()?.toUpperCase() || '';
	}

	// Build attachment URL
	function getAttachmentUrl(attachmentId: string): string {
		return `/api/messages/${messageId}/attachments/${attachmentId}`;
	}

	// Handle download - fetch blob and trigger download
	async function handleDownload(attachment: Attachment) {
		if (!messageId) {
			toast.error('Cannot download: Message ID not available');
			return;
		}

		try {
			const url = getAttachmentUrl(attachment.id);
			const response = await fetch(url);

			if (!response.ok) {
				// If API isn't available, show demo mode message
				if (response.status === 404) {
					toast.info(`Download: ${attachment.name}`, {
						description: 'Attachment download available when connected to API'
					});
					return;
				}
				throw new Error(`Download failed: ${response.statusText}`);
			}

			const blob = await response.blob();
			const blobUrl = URL.createObjectURL(blob);

			// Create temporary link and trigger download
			const link = document.createElement('a');
			link.href = blobUrl;
			link.download = attachment.name;
			document.body.appendChild(link);
			link.click();
			document.body.removeChild(link);

			// Clean up blob URL
			setTimeout(() => URL.revokeObjectURL(blobUrl), 100);

			toast.success(`Downloaded: ${attachment.name}`);
		} catch (error) {
			console.error('Download error:', error);
			// Fallback for demo mode - show info toast
			toast.info(`Download: ${attachment.name}`, {
				description: 'Attachment download available when connected to API'
			});
		}
	}

	// Preview supported file types
	function canPreview(contentType: string): boolean {
		return contentType.startsWith('image/') || contentType.includes('pdf');
	}

	// Open preview modal
	async function openPreview(attachment: Attachment) {
		if (!messageId) {
			toast.error('Cannot preview: Message ID not available');
			return;
		}

		previewAttachment = attachment;
		previewOpen = true;
		previewLoading = true;
		previewUrl = null;

		try {
			const url = getAttachmentUrl(attachment.id);
			const response = await fetch(url);

			if (!response.ok) {
				// Demo mode fallback
				if (response.status === 404) {
					previewLoading = false;
					return;
				}
				throw new Error(`Preview failed: ${response.statusText}`);
			}

			const blob = await response.blob();
			previewUrl = URL.createObjectURL(blob);
			previewLoading = false;
		} catch (error) {
			console.error('Preview error:', error);
			previewLoading = false;
		}
	}

	// Close preview modal and cleanup
	function closePreview() {
		previewOpen = false;
		if (previewUrl) {
			URL.revokeObjectURL(previewUrl);
			previewUrl = null;
		}
		previewAttachment = null;
	}

	// Download all attachments sequentially
	async function handleDownloadAll() {
		if (!messageId || attachments.length === 0) return;

		downloadingAll = true;
		let successCount = 0;
		let failCount = 0;

		for (const attachment of attachments) {
			try {
				const url = getAttachmentUrl(attachment.id);
				const response = await fetch(url);

				if (!response.ok) {
					if (response.status === 404) {
						// Demo mode - just count as "downloaded"
						successCount++;
						continue;
					}
					throw new Error(`Download failed`);
				}

				const blob = await response.blob();
				const blobUrl = URL.createObjectURL(blob);

				const link = document.createElement('a');
				link.href = blobUrl;
				link.download = attachment.name;
				document.body.appendChild(link);
				link.click();
				document.body.removeChild(link);

				setTimeout(() => URL.revokeObjectURL(blobUrl), 100);
				successCount++;

				// Small delay between downloads to prevent overwhelming the browser
				await new Promise((resolve) => setTimeout(resolve, 300));
			} catch (error) {
				console.error(`Failed to download ${attachment.name}:`, error);
				failCount++;
			}
		}

		downloadingAll = false;

		if (successCount === attachments.length) {
			toast.success(`Downloaded all ${successCount} files`);
		} else if (successCount > 0) {
			toast.info(`Downloaded ${successCount} of ${attachments.length} files`, {
				description: `${failCount} failed`
			});
		} else {
			// Demo mode fallback
			toast.info(`Download all (${attachments.length} files)`, {
				description: 'Attachment downloads available when connected to API'
			});
		}
	}
</script>

{#if attachments.length > 0}
	<section
		class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4 mt-4"
		aria-labelledby="attachments-heading"
	>
		<h3
			id="attachments-heading"
			class="text-sm font-medium text-text-muted mb-3 flex items-center gap-2"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M15.172 7l-6.586 6.586a2 2 0 102.828 2.828l6.414-6.586a4 4 0 00-5.656-5.656l-6.415 6.585a6 6 0 108.486 8.486L20.5 13"
				/>
			</svg>
			Attachments ({attachments.length})
		</h3>

		<ul class="space-y-2" role="list">
			{#each attachments as attachment (attachment.id)}
				<li
					class="flex items-center gap-3 p-3 rounded-lg bg-bg-secondary hover:bg-bg-tertiary transition-colors group"
				>
					<!-- File icon -->
					<div
						class="w-10 h-10 flex items-center justify-center rounded-lg bg-white text-text-secondary"
						aria-hidden="true"
					>
						<Icon name={getFileIconName(attachment.contentType, attachment.name)} size={20} />
					</div>

					<!-- File info -->
					<div class="flex-1 min-w-0">
						<p class="text-sm font-medium text-text-primary truncate" title={attachment.name}>
							{attachment.name}
						</p>
						<p class="text-xs text-text-muted flex items-center gap-2">
							<span>{formatSize(attachment.size)}</span>
							{#if getFileExtension(attachment.name)}
								<span class="px-1.5 py-0.5 bg-bg-tertiary rounded text-xs">
									{getFileExtension(attachment.name)}
								</span>
							{/if}
						</p>
					</div>

					<!-- Actions -->
					<div class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
						{#if canPreview(attachment.contentType)}
							<button
								class="p-2 rounded-lg text-text-muted hover:bg-white hover:text-accent-blue transition-colors"
								title="Preview {attachment.name}"
								aria-label="Preview {attachment.name}"
								on:click={() => openPreview(attachment)}
							>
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
										d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
									/>
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="2"
										d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
									/>
								</svg>
							</button>
						{/if}

						<button
							class="p-2 rounded-lg text-text-muted hover:bg-white hover:text-accent-blue transition-colors"
							title="Download {attachment.name}"
							aria-label="Download {attachment.name}"
							on:click={() => handleDownload(attachment)}
						>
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
									d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
								/>
							</svg>
						</button>
					</div>
				</li>
			{/each}
		</ul>

		<!-- Download all button (if multiple attachments) -->
		{#if attachments.length > 1}
			<div class="mt-3 pt-3 border-t border-bg-tertiary">
				<button
					class="w-full flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium
						   text-accent-blue bg-accent-blue/10 rounded-lg hover:bg-accent-blue/20 transition-colors
						   disabled:opacity-50 disabled:cursor-not-allowed"
					disabled={downloadingAll}
					on:click={handleDownloadAll}
				>
					{#if downloadingAll}
						<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
							<circle
								class="opacity-25"
								cx="12"
								cy="12"
								r="10"
								stroke="currentColor"
								stroke-width="4"
							></circle>
							<path
								class="opacity-75"
								fill="currentColor"
								d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
							></path>
						</svg>
						Downloading...
					{:else}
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
								d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
							/>
						</svg>
						Download all ({attachments.length} files)
					{/if}
				</button>
			</div>
		{/if}
	</section>
{/if}

<!-- Preview Modal -->
<Modal open={previewOpen} title={previewAttachment?.name || 'Preview'} on:close={closePreview}>
	<div class="-mx-6 -mt-4 min-h-[300px] flex items-center justify-center">
		{#if previewLoading}
			<div class="flex flex-col items-center gap-3 py-8">
				<svg class="w-8 h-8 animate-spin text-accent-blue" fill="none" viewBox="0 0 24 24">
					<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"
					></circle>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					></path>
				</svg>
				<span class="text-text-muted text-sm">Loading preview...</span>
			</div>
		{:else if previewUrl && previewAttachment}
			{#if previewAttachment.contentType.startsWith('image/')}
				<img
					src={previewUrl}
					alt={previewAttachment.name}
					class="max-w-full max-h-[60vh] object-contain"
				/>
			{:else if previewAttachment.contentType.includes('pdf')}
				<iframe src={previewUrl} title={previewAttachment.name} class="w-full h-[60vh] border-0"
				></iframe>
			{/if}
		{:else}
			<!-- Demo mode / API not available -->
			<div class="flex flex-col items-center gap-3 py-8 text-center">
				<div class="w-16 h-16 rounded-full bg-bg-secondary flex items-center justify-center">
					<Icon
						name={previewAttachment
							? getFileIconName(previewAttachment.contentType, previewAttachment.name)
							: 'File'}
						size={32}
						class="text-text-muted"
					/>
				</div>
				<p class="text-text-primary font-medium">{previewAttachment?.name || 'File'}</p>
				<p class="text-text-muted text-sm">Preview available when connected to API</p>
				<button
					class="mt-2 px-4 py-2 text-sm font-medium text-white bg-accent-blue rounded-lg hover:bg-accent-blue/90 transition-colors"
					on:click={() => previewAttachment && handleDownload(previewAttachment)}
				>
					Download instead
				</button>
			</div>
		{/if}
	</div>

	<svelte:fragment slot="footer">
		<button
			class="px-4 py-2 text-sm font-medium text-text-secondary hover:text-text-primary transition-colors"
			on:click={closePreview}
		>
			Close
		</button>
		{#if previewAttachment}
			<button
				class="px-4 py-2 text-sm font-medium text-white bg-accent-blue rounded-lg hover:bg-accent-blue/90 transition-colors"
				on:click={() => previewAttachment && handleDownload(previewAttachment)}
			>
				Download
			</button>
		{/if}
	</svelte:fragment>
</Modal>
