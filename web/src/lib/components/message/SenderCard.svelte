<script lang="ts">
	import type { ClassifiedMessage } from '$lib/types/api';
	import { createRule } from '$lib/api/endpoints/rules';
	import { toast } from '$lib/stores';
	import { Modal, Button } from '$lib/components/ui';

	export let message: ClassifiedMessage;
	export let onBlockSender: (() => void) | undefined = undefined;

	let isBlocking = false;
	let showBlockConfirmModal = false;

	$: sender = message.from?.emailAddress;
	$: senderName = sender?.name || sender?.address?.split('@')[0] || 'Unknown';
	$: senderEmail = sender?.address || '';
	$: senderDomain = senderEmail.split('@')[1] || '';
	$: senderInitial = senderName.charAt(0).toUpperCase();

	// Generate a consistent color based on email
	function getAvatarColor(email: string): string {
		const colors = [
			'bg-accent-blue',
			'bg-bucket-workPrimary',
			'bg-bucket-work_brand_a',
			'bg-bucket-workBrandB',
			'bg-bucket-work_brand_c',
			'bg-accent-green',
			'bg-accent-amber'
		];
		let hash = 0;
		for (let i = 0; i < email.length; i++) {
			hash = email.charCodeAt(i) + ((hash << 5) - hash);
		}
		return colors[Math.abs(hash) % colors.length];
	}

	$: avatarColor = getAvatarColor(senderEmail);

	// Show block confirmation modal
	function handleBlockSender() {
		if (!senderEmail) {
			toast.error('Cannot block: No sender email available');
			return;
		}

		// Custom handler takes precedence
		if (onBlockSender) {
			onBlockSender();
			return;
		}

		// Show the confirmation modal
		showBlockConfirmModal = true;
	}

	// Actually block the sender after confirmation
	async function confirmBlockSender() {
		showBlockConfirmModal = false;
		isBlocking = true;

		try {
			// Create a rule to auto-archive emails from this sender
			await createRule({
				name: `Block: ${senderName}`,
				description: `Auto-archive emails from ${senderEmail}`,
				matchingCriteria: {
					isFrom: [senderEmail]
				},
				destination: {
					bucket: 'archive',
					markAsRead: true
				},
				isActive: true,
				priority: 10 // High priority so it runs early
			});

			toast.success(`Blocked ${senderName}`, {
				description: 'Future emails will be auto-archived'
			});
		} catch (error) {
			console.error('Failed to block sender:', error);
			toast.error('Failed to block sender', {
				description: error instanceof Error ? error.message : 'Unknown error'
			});
		} finally {
			isBlocking = false;
		}
	}
</script>

<section
	class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4"
	aria-labelledby="sender-heading"
>
	<h3 id="sender-heading" class="text-xs font-medium text-text-muted uppercase tracking-wider mb-3">
		Sender
	</h3>

	<!-- Avatar and info -->
	<div class="flex items-center gap-3 mb-4">
		<div
			class="w-12 h-12 rounded-full {avatarColor} text-white flex items-center justify-center text-lg font-semibold"
			aria-hidden="true"
		>
			{senderInitial}
		</div>
		<div class="flex-1 min-w-0">
			<p class="font-medium text-text-primary truncate" title={senderName}>{senderName}</p>
			<a
				href="mailto:{senderEmail}"
				class="text-sm text-accent-blue hover:underline truncate block"
				title={senderEmail}
			>
				{senderEmail}
			</a>
			{#if senderDomain}
				<p class="text-xs text-text-muted mt-0.5">
					<svg
						class="w-3 h-3 inline mr-1"
						fill="none"
						stroke="currentColor"
						viewBox="0 0 24 24"
						aria-hidden="true"
					>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M21 12a9 9 0 01-9 9m9-9a9 9 0 00-9-9m9 9H3m9 9a9 9 0 01-9-9m9 9c1.657 0 3-4.03 3-9s-1.343-9-3-9m0 18c-1.657 0-3-4.03-3-9s1.343-9 3-9m-9 9a9 9 0 019-9"
						/>
					</svg>
					{senderDomain}
				</p>
			{/if}
		</div>
	</div>

	<!-- Quick actions -->
	<nav class="space-y-1" aria-label="Sender actions">
		<a
			href="/search?from={encodeURIComponent(senderEmail)}"
			class="flex items-center gap-2 px-2 py-1.5 text-sm text-text-secondary rounded-lg
				   hover:bg-bg-secondary hover:text-accent-blue transition-colors"
		>
			<svg
				class="w-4 h-4 flex-shrink-0"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
				/>
			</svg>
			View all from this sender
		</a>

		<a
			href="/rules?new=true&sender={encodeURIComponent(senderEmail)}"
			class="flex items-center gap-2 px-2 py-1.5 text-sm text-text-secondary rounded-lg
				   hover:bg-bg-secondary hover:text-accent-blue transition-colors"
		>
			<svg
				class="w-4 h-4 flex-shrink-0"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M12 6v6m0 0v6m0-6h6m-6 0H6"
				/>
			</svg>
			Create rule for sender
		</a>

		<a
			href="/rules?new=true&domain={encodeURIComponent(senderDomain)}"
			class="flex items-center gap-2 px-2 py-1.5 text-sm text-text-secondary rounded-lg
				   hover:bg-bg-secondary hover:text-accent-blue transition-colors"
		>
			<svg
				class="w-4 h-4 flex-shrink-0"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"
				/>
			</svg>
			Create rule for domain
		</a>

		<div class="border-t border-bg-tertiary my-2" aria-hidden="true"></div>

		<button
			type="button"
			class="w-full flex items-center gap-2 px-2 py-1.5 text-sm text-text-secondary rounded-lg
				   hover:bg-accent-red/10 hover:text-accent-red transition-colors
				   disabled:opacity-50 disabled:cursor-not-allowed"
			disabled={isBlocking}
			on:click|stopPropagation={handleBlockSender}
		>
			{#if isBlocking}
				<svg class="w-4 h-4 flex-shrink-0 animate-spin" fill="none" viewBox="0 0 24 24">
					<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"
					></circle>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					></path>
				</svg>
				Blocking...
			{:else}
				<svg
					class="w-4 h-4 flex-shrink-0"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
					aria-hidden="true"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"
					/>
				</svg>
				Block sender
			{/if}
		</button>
	</nav>
</section>

<!-- Block Sender Confirmation Modal -->
<Modal
	bind:open={showBlockConfirmModal}
	title="Block Sender"
	danger
	on:close={() => (showBlockConfirmModal = false)}
>
	<div class="space-y-4">
		<!-- Sender info -->
		<div
			class="flex items-center gap-3 p-3 bg-bg-secondary dark:bg-dark-surface-tertiary rounded-lg"
		>
			<div
				class="w-10 h-10 rounded-full {avatarColor} text-white flex items-center justify-center text-base font-semibold"
				aria-hidden="true"
			>
				{senderInitial}
			</div>
			<div class="flex-1 min-w-0">
				<p class="font-semibold text-text-primary dark:text-dark-text-primary truncate">
					{senderName}
				</p>
				<p class="text-sm text-text-secondary dark:text-dark-text-secondary truncate">
					{senderEmail}
				</p>
			</div>
		</div>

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
						What happens when you block?
					</p>
					<p class="text-sm text-text-secondary dark:text-dark-text-secondary mt-1">
						Future emails from this sender will be automatically archived and marked as read.
					</p>
				</div>
			</div>
		</div>

		<!-- Confirmation text -->
		<p class="text-sm text-text-secondary dark:text-dark-text-secondary">
			Are you sure you want to block <strong class="text-text-primary dark:text-dark-text-primary"
				>{senderName}</strong
			>? You can unblock them later by removing the rule.
		</p>
	</div>

	<svelte:fragment slot="footer">
		<Button variant="ghost" on:click={() => (showBlockConfirmModal = false)}>Cancel</Button>
		<Button variant="danger" on:click={confirmBlockSender}>Block Sender</Button>
	</svelte:fragment>
</Modal>
