<script lang="ts">
	/**
	 * ThreadSummary.svelte - Quick summary of a thread
	 *
	 * Shows:
	 * - Participants involved
	 * - Date range (first to last message)
	 * - Total messages
	 * - Unread count
	 */

	import type { ClassifiedMessage, EmailAddress } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';
	import Icon from '$lib/components/ui/Icon.svelte';

	export let messages: ClassifiedMessage[] = [];

	interface Participant {
		name: string;
		email: string;
		initial: string;
		messageCount: number;
	}

	/**
	 * Extract unique participants from thread
	 */
	function getParticipants(msgs: ClassifiedMessage[]): Participant[] {
		const participantMap = new Map<string, Participant>();

		for (const msg of msgs) {
			const fromEmail = msg.from?.emailAddress?.address?.toLowerCase();
			if (fromEmail && !participantMap.has(fromEmail)) {
				const name = msg.from?.emailAddress?.name || fromEmail;
				participantMap.set(fromEmail, {
					name,
					email: fromEmail,
					initial: name.charAt(0).toUpperCase(),
					messageCount: 0
				});
			}
			if (fromEmail) {
				const p = participantMap.get(fromEmail)!;
				p.messageCount++;
			}
		}

		// Sort by message count descending
		return Array.from(participantMap.values()).sort(
			(a, b) => b.messageCount - a.messageCount
		);
	}

	/**
	 * Get date range for thread
	 */
	function getDateRange(msgs: ClassifiedMessage[]): { oldest: Date; newest: Date } | null {
		if (msgs.length === 0) return null;

		const dates = msgs.map((m) => new Date(m.receivedDateTime).getTime());
		return {
			oldest: new Date(Math.min(...dates)),
			newest: new Date(Math.max(...dates))
		};
	}

	/**
	 * Format date range for display
	 */
	function formatDateRange(oldest: Date, newest: Date): string {
		const sameDay =
			oldest.toDateString() === newest.toDateString();

		if (sameDay) {
			return oldest.toLocaleDateString(undefined, {
				month: 'short',
				day: 'numeric',
				year: oldest.getFullYear() !== new Date().getFullYear() ? 'numeric' : undefined
			});
		}

		const formatOpts: Intl.DateTimeFormatOptions = {
			month: 'short',
			day: 'numeric'
		};

		if (oldest.getFullYear() !== newest.getFullYear()) {
			return `${oldest.toLocaleDateString(undefined, { ...formatOpts, year: 'numeric' })} – ${newest.toLocaleDateString(undefined, { ...formatOpts, year: 'numeric' })}`;
		}

		return `${oldest.toLocaleDateString(undefined, formatOpts)} – ${newest.toLocaleDateString(undefined, formatOpts)}`;
	}

	/**
	 * Get avatar colors for participants
	 */
	function getAvatarColor(index: number): string {
		const colors = [
			'bg-accent-blue text-white',
			'bg-accent-purple text-white',
			'bg-accent-green text-white',
			'bg-accent-orange text-white',
			'bg-accent-red text-white'
		];
		return colors[index % colors.length];
	}

	$: participants = getParticipants(messages);
	$: dateRange = getDateRange(messages);
	$: unreadCount = messages.filter((m) => !m.isRead).length;
	$: hasAttachments = messages.some((m) => m.hasAttachments);
	$: attachmentCount = messages.filter((m) => m.hasAttachments).length;
</script>

<div
	class="thread-summary p-3 rounded-lg bg-bg-secondary dark:bg-dark-surface-secondary
	       border border-bg-tertiary dark:border-dark-border"
>
	<!-- Header -->
	<div class="flex items-center gap-2 mb-3">
		<svg
			class="w-4 h-4 text-text-muted dark:text-dark-text-muted"
			fill="none"
			stroke="currentColor"
			viewBox="0 0 24 24"
		>
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"
			/>
		</svg>
		<span class="text-sm font-medium text-text-primary dark:text-dark-text-primary">
			Thread Summary
		</span>
	</div>

	<!-- Stats row -->
	<div class="flex flex-wrap gap-4 mb-3">
		<!-- Message count -->
		<div class="flex items-center gap-1.5">
			<svg
				class="w-4 h-4 text-text-muted dark:text-dark-text-muted"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
				/>
			</svg>
			<span class="text-sm text-text-secondary dark:text-dark-text-secondary">
				<span class="font-medium">{messages.length}</span>
				{messages.length === 1 ? 'message' : 'messages'}
			</span>
		</div>

		<!-- Unread count -->
		{#if unreadCount > 0}
			<div class="flex items-center gap-1.5">
				<span class="w-2 h-2 rounded-full bg-accent-blue" />
				<span class="text-sm text-accent-blue font-medium">
					{unreadCount} unread
				</span>
			</div>
		{/if}

		<!-- Attachments -->
		{#if hasAttachments}
			<div class="flex items-center gap-1.5">
				<Icon name="Paperclip" size={14} class="text-text-muted dark:text-dark-text-muted" />
				<span class="text-sm text-text-secondary dark:text-dark-text-secondary">
					{attachmentCount} {attachmentCount === 1 ? 'attachment' : 'attachments'}
				</span>
			</div>
		{/if}

		<!-- Date range -->
		{#if dateRange}
			<div class="flex items-center gap-1.5">
				<svg
					class="w-4 h-4 text-text-muted dark:text-dark-text-muted"
					fill="none"
					stroke="currentColor"
					viewBox="0 0 24 24"
				>
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
					/>
				</svg>
				<span class="text-sm text-text-secondary dark:text-dark-text-secondary">
					{formatDateRange(dateRange.oldest, dateRange.newest)}
				</span>
			</div>
		{/if}
	</div>

	<!-- Participants -->
	<div>
		<div class="text-xs text-text-muted dark:text-dark-text-muted mb-2">
			{participants.length} {participants.length === 1 ? 'participant' : 'participants'}
		</div>
		<div class="flex flex-wrap gap-2">
			{#each participants.slice(0, 6) as participant, i}
				<div
					class="flex items-center gap-1.5 px-2 py-1 rounded-full
					       bg-bg-tertiary dark:bg-dark-surface-tertiary"
					title="{participant.email} ({participant.messageCount} messages)"
				>
					<div
						class="w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-semibold {getAvatarColor(
							i
						)}"
					>
						{participant.initial}
					</div>
					<span class="text-xs text-text-secondary dark:text-dark-text-secondary">
						{participant.name.split(' ')[0]}
					</span>
					{#if participant.messageCount > 1}
						<span class="text-[10px] text-text-muted dark:text-dark-text-muted">
							({participant.messageCount})
						</span>
					{/if}
				</div>
			{/each}
			{#if participants.length > 6}
				<div
					class="flex items-center px-2 py-1 rounded-full
					       bg-bg-tertiary dark:bg-dark-surface-tertiary
					       text-xs text-text-muted dark:text-dark-text-muted"
				>
					+{participants.length - 6} more
				</div>
			{/if}
		</div>
	</div>
</div>
