<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Card } from '$lib/components/ui';
	import ParticipantsList from './ParticipantsList.svelte';
	import type { EmailGroup } from '$lib/types/api';
	import { formatRelativeTime } from '$lib/utils';

	export let group: EmailGroup;
	export let selected = false;

	const dispatch = createEventDispatcher<{
		click: { group: EmailGroup };
	}>();

	// Get a display name for the group
	function getGroupName(g: EmailGroup): string {
		if (g.name && g.name !== 'Untitled') return g.name;
		// Use subject if available
		if (g.subject) return g.subject;
		// Fallback to participant names
		const names = g.members
			.slice(0, 3)
			.map((m) => m.name || m.address.split('@')[0])
			.join(', ');
		if (g.members.length > 3) {
			return `${names} +${g.members.length - 3}`;
		}
		return names || 'Unknown participants';
	}

	// Get time since last activity
	function messageDate(
		value: EmailGroup['latestMessage'] | EmailGroup['oldestMessage']
	): string | null {
		if (!value) return null;
		return value.receivedDateTime ?? value.received_at ?? null;
	}

	function getLastActivity(g: EmailGroup): string {
		const latest = messageDate(g.latestMessage);
		return latest ? formatRelativeTime(latest) : 'No activity';
	}

	// Get date range string
	function getDateRange(g: EmailGroup): string {
		const oldestDate = messageDate(g.oldestMessage);
		const latestDate = messageDate(g.latestMessage);
		if (!oldestDate || !latestDate) return '';
		const oldest = new Date(oldestDate);
		const latest = new Date(latestDate);

		const oldestStr = oldest.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
		const latestStr = latest.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

		if (oldestStr === latestStr) return oldestStr;
		return `${oldestStr} - ${latestStr}`;
	}

	function handleClick() {
		dispatch('click', { group });
	}

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Enter' || e.key === ' ') {
			e.preventDefault();
			handleClick();
		}
	}
</script>

<Card hoverable {selected} padding="none">
	<button
		class="w-full text-left p-4 focus:outline-none focus:ring-2 focus:ring-accent-blue focus:ring-inset rounded-xl"
		on:click={handleClick}
		on:keydown={handleKeydown}
		aria-label="Open group: {getGroupName(group)}"
	>
		<div class="flex items-start gap-4">
			<!-- Stacked avatars -->
			<div class="flex-shrink-0">
				<ParticipantsList
					participants={group.members}
					compact
					maxVisible={3}
					showMessageCount={false}
				/>
			</div>

			<!-- Main content -->
			<div class="flex-1 min-w-0">
				<!-- Group name/subject -->
				<h3 class="font-semibold text-text-primary truncate mb-1" title={getGroupName(group)}>
					{getGroupName(group)}
				</h3>

				<!-- Participants list (text form) -->
				<p class="text-sm text-text-secondary truncate mb-2">
					{group.members.map((m) => m.name || m.address.split('@')[0]).join(', ')}
				</p>

				<!-- Stats row -->
				<div class="flex items-center gap-3 text-xs text-text-muted flex-wrap">
					<!-- Message count -->
					<span class="flex items-center gap-1" title="{group.messageCount} messages">
						<svg
							class="w-3.5 h-3.5"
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
						{group.messageCount}
					</span>

					<!-- Participant count -->
					<span class="flex items-center gap-1" title="{group.participantCount} participants">
						<svg
							class="w-3.5 h-3.5"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
							aria-hidden="true"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z"
							/>
						</svg>
						{group.participantCount}
					</span>

					<!-- Date range -->
					{#if getDateRange(group)}
						<span class="flex items-center gap-1" title="Date range">
							<svg
								class="w-3.5 h-3.5"
								fill="none"
								stroke="currentColor"
								viewBox="0 0 24 24"
								aria-hidden="true"
							>
								<path
									stroke-linecap="round"
									stroke-linejoin="round"
									stroke-width="2"
									d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
								/>
							</svg>
							{getDateRange(group)}
						</span>
					{/if}
				</div>
			</div>

			<!-- Last activity -->
			<div class="flex-shrink-0 text-right">
				<span class="text-xs text-text-muted">
					{getLastActivity(group)}
				</span>
			</div>
		</div>

		<!-- Subject preview if we have a separate name -->
		{#if group.name && group.name !== group.subject && group.subject}
			<div class="mt-3 pt-3 border-t border-bg-tertiary">
				<p class="text-sm text-text-muted truncate" title="Last subject: {group.subject}">
					{group.subject}
				</p>
			</div>
		{/if}
	</button>
</Card>
