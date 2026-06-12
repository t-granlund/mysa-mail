<script lang="ts">
	import type { ClassifiedMessage } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let message: ClassifiedMessage;

	let showAllRecipients = false;
	let showCc = false;

	$: sender = message.from?.emailAddress;
	$: senderName = sender?.name || sender?.address?.split('@')[0] || 'Unknown';
	$: senderEmail = sender?.address || '';
	$: senderInitial = senderName.charAt(0).toUpperCase();

	$: toRecipients = message.toRecipients || [];
	$: ccRecipients = message.ccRecipients || [];

	$: visibleTo = showAllRecipients ? toRecipients : toRecipients.slice(0, 3);
	$: hiddenToCount = toRecipients.length - 3;

	$: receivedDate = new Date(message.receivedDateTime);
	$: formattedDate = receivedDate.toLocaleDateString('en-US', {
		weekday: 'short',
		month: 'short',
		day: 'numeric',
		year: 'numeric',
		hour: 'numeric',
		minute: '2-digit'
	});
	$: relativeTime = formatRelativeTime(receivedDate);

	// Generate consistent avatar color based on email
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
</script>

<section
	class="bg-white dark:bg-dark-surface-secondary rounded-lg border border-bg-tertiary dark:border-dark-border p-4 mb-4"
	aria-labelledby="message-meta-heading"
>
	<h2 id="message-meta-heading" class="sr-only">Message details</h2>

	<!-- From row -->
	<div class="flex items-start gap-3 mb-3">
		<div
			class="flex-shrink-0 w-10 h-10 rounded-full {avatarColor} text-white
					flex items-center justify-center font-semibold"
			aria-hidden="true"
		>
			{senderInitial}
		</div>
		<div class="flex-1 min-w-0">
			<div class="flex items-center gap-2">
				<span class="font-medium text-text-primary">{senderName}</span>
				{#if !message.isRead}
					<span
						class="w-2 h-2 rounded-full bg-accent-blue animate-pulse"
						title="Unread"
						aria-label="Unread message"
					></span>
				{/if}
			</div>
			<a
				href="mailto:{senderEmail}"
				class="text-sm text-text-muted hover:text-accent-blue transition-colors"
				title="Send email to {senderEmail}"
			>
				{senderEmail}
			</a>
		</div>
		<div class="text-right text-sm flex-shrink-0">
			<div class="text-text-secondary" title={formattedDate}>{formattedDate}</div>
			<div class="text-text-muted">{relativeTime}</div>
		</div>
	</div>

	<!-- To row -->
	{#if toRecipients.length > 0}
		<div class="flex items-start gap-2 text-sm mb-2">
			<span class="text-text-muted w-8 flex-shrink-0 font-medium">To:</span>
			<div class="flex-1 text-text-secondary">
				{#each visibleTo as recipient, i}
					<span>
						<a
							href="mailto:{recipient.emailAddress?.address}"
							class="hover:text-accent-blue transition-colors"
							title={recipient.emailAddress?.address}
						>
							{recipient.emailAddress?.name || recipient.emailAddress?.address}
						</a>{i < visibleTo.length - 1 ? ', ' : ''}
					</span>
				{/each}
				{#if hiddenToCount > 0 && !showAllRecipients}
					<button
						on:click={() => (showAllRecipients = true)}
						class="text-accent-blue hover:underline ml-1"
						aria-label="Show {hiddenToCount} more recipients"
					>
						+{hiddenToCount} more
					</button>
				{/if}
				{#if showAllRecipients && toRecipients.length > 3}
					<button
						on:click={() => (showAllRecipients = false)}
						class="text-accent-blue hover:underline ml-1"
					>
						show less
					</button>
				{/if}
			</div>
		</div>
	{/if}

	<!-- CC row -->
	{#if ccRecipients.length > 0}
		<div class="flex items-start gap-2 text-sm">
			<span class="text-text-muted w-8 flex-shrink-0 font-medium">Cc:</span>
			<div class="flex-1 text-text-secondary">
				{#if showCc}
					{#each ccRecipients as recipient, i}
						<span>
							<a
								href="mailto:{recipient.emailAddress?.address}"
								class="hover:text-accent-blue transition-colors"
								title={recipient.emailAddress?.address}
							>
								{recipient.emailAddress?.name || recipient.emailAddress?.address}
							</a>{i < ccRecipients.length - 1 ? ', ' : ''}
						</span>
					{/each}
					<button on:click={() => (showCc = false)} class="text-accent-blue hover:underline ml-1">
						hide
					</button>
				{:else}
					<button
						on:click={() => (showCc = true)}
						class="text-accent-blue hover:underline"
						aria-label="Show {ccRecipients.length} CC recipients"
					>
						{ccRecipients.length} recipient{ccRecipients.length !== 1 ? 's' : ''}
					</button>
				{/if}
			</div>
		</div>
	{/if}

	<!-- Importance indicator -->
	{#if message.importance === 'high'}
		<div class="flex items-center gap-2 mt-3 pt-3 border-t border-bg-tertiary text-sm">
			<svg
				class="w-4 h-4 text-accent-red"
				fill="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path d="M13 10V3L4 14h7v7l9-11h-7z" />
			</svg>
			<span class="text-accent-red font-medium">High importance</span>
		</div>
	{/if}
</section>
