<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import ParticipantsList from './ParticipantsList.svelte';
	import { Badge, IconButton } from '$lib/components/ui';
	import type { EmailGroup } from '$lib/types/api';
	import type { GroupParticipant } from '$lib/stores/groups';

	export let group: EmailGroup;
	export let participants: GroupParticipant[] = [];
	export let isLoading = false;

	const dispatch = createEventDispatcher<{
		markAllRead: void;
		archiveGroup: void;
		back: void;
	}>();

	let showAllParticipants = false;

	// Get display name
	function getGroupName(g: EmailGroup): string {
		if (g.name && g.name !== 'Untitled') return g.name;
		if (g.subject) return g.subject;
		return g.members
			.slice(0, 3)
			.map((m) => m.name || m.address.split('@')[0])
			.join(', ');
	}

	function messageDate(
		value: EmailGroup['latestMessage'] | EmailGroup['oldestMessage']
	): string | null {
		if (!value) return null;
		return value.receivedDateTime ?? value.received_at ?? null;
	}

	// Format date range
	function getDateRange(g: EmailGroup): string {
		const oldestDate = messageDate(g.oldestMessage);
		const latestDate = messageDate(g.latestMessage);
		if (!oldestDate || !latestDate) return 'Unknown';
		const oldest = new Date(oldestDate);
		const latest = new Date(latestDate);

		const oldestStr = oldest.toLocaleDateString('en-US', {
			month: 'short',
			day: 'numeric',
			year: 'numeric'
		});
		const latestStr = latest.toLocaleDateString('en-US', {
			month: 'short',
			day: 'numeric',
			year: 'numeric'
		});

		if (oldestStr === latestStr) return oldestStr;
		return `${oldestStr} → ${latestStr}`;
	}

	// Calculate conversation duration
	function getDuration(g: EmailGroup): string {
		const oldestDate = messageDate(g.oldestMessage);
		const latestDate = messageDate(g.latestMessage);
		if (!oldestDate || !latestDate) return '';
		const oldest = new Date(oldestDate);
		const latest = new Date(latestDate);
		const diffMs = latest.getTime() - oldest.getTime();
		const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

		if (diffDays === 0) return 'Same day';
		if (diffDays === 1) return '1 day';
		if (diffDays < 7) return `${diffDays} days`;
		if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks`;
		if (diffDays < 365) return `${Math.floor(diffDays / 30)} months`;
		return `${Math.floor(diffDays / 365)} years`;
	}
</script>

<header class="bg-bg-primary border-b border-bg-tertiary">
	<!-- Top bar with back button and actions -->
	<div class="flex items-center justify-between p-4">
		<div class="flex items-center gap-3">
			<button
				on:click={() => dispatch('back')}
				class="p-2 -ml-2 rounded-lg text-text-muted hover:text-text-primary hover:bg-bg-secondary transition-colors"
				aria-label="Go back"
			>
				<svg
					class="w-5 h-5"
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
			</button>

			<div>
				<h1
					class="text-xl font-bold text-text-primary truncate max-w-xl"
					title={getGroupName(group)}
				>
					{getGroupName(group)}
				</h1>
				{#if group.subject && group.name !== group.subject}
					<p class="text-sm text-text-muted truncate max-w-xl" title={group.subject}>
						{group.subject}
					</p>
				{/if}
			</div>
		</div>

		<!-- Actions -->
		<div class="flex items-center gap-2">
			<button
				on:click={() => dispatch('markAllRead')}
				disabled={isLoading}
				class="flex items-center gap-2 px-3 py-1.5 text-sm font-medium rounded-lg
					   bg-bg-secondary text-text-secondary
					   hover:bg-bg-tertiary hover:text-text-primary
					   disabled:opacity-50 disabled:cursor-not-allowed
					   transition-colors"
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
						d="M5 13l4 4L19 7"
					/>
				</svg>
				Mark all read
			</button>
			<button
				on:click={() => dispatch('archiveGroup')}
				disabled={isLoading}
				class="flex items-center gap-2 px-3 py-1.5 text-sm font-medium rounded-lg
					   bg-bg-secondary text-text-secondary
					   hover:bg-bg-tertiary hover:text-text-primary
					   disabled:opacity-50 disabled:cursor-not-allowed
					   transition-colors"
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
						d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"
					/>
				</svg>
				Archive group
			</button>
		</div>
	</div>

	<!-- Stats bar -->
	<div class="flex items-center gap-4 px-4 pb-4 flex-wrap">
		<!-- Message count -->
		<div class="flex items-center gap-1.5 text-sm">
			<svg
				class="w-4 h-4 text-text-muted"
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
			<span class="text-text-primary font-medium">{group.messageCount}</span>
			<span class="text-text-muted">messages</span>
		</div>

		<span class="text-bg-tertiary">•</span>

		<!-- Participant count -->
		<button
			on:click={() => (showAllParticipants = !showAllParticipants)}
			class="flex items-center gap-1.5 text-sm hover:text-accent-blue transition-colors"
		>
			<svg
				class="w-4 h-4 text-text-muted"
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
			<span class="text-text-primary font-medium">{group.participantCount}</span>
			<span class="text-text-muted">participants</span>
			<svg
				class="w-3 h-3 text-text-muted transition-transform {showAllParticipants
					? 'rotate-180'
					: ''}"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
				aria-hidden="true"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
			</svg>
		</button>

		<span class="text-bg-tertiary">•</span>

		<!-- Date range -->
		<div class="flex items-center gap-1.5 text-sm">
			<svg
				class="w-4 h-4 text-text-muted"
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
			<span class="text-text-secondary">{getDateRange(group)}</span>
		</div>

		{#if getDuration(group)}
			<Badge variant="default" size="sm">
				{getDuration(group)}
			</Badge>
		{/if}
	</div>

	<!-- Expandable participants list -->
	{#if showAllParticipants}
		<div class="px-4 pb-4 border-t border-bg-tertiary pt-4 animate-fade-in">
			<h3 class="text-sm font-medium text-text-muted mb-3">Participants</h3>
			{#if participants.length > 0}
				<ParticipantsList {participants} showMessageCount maxVisible={10} />
			{:else}
				<ParticipantsList participants={group.members} showMessageCount={false} maxVisible={10} />
			{/if}
		</div>
	{/if}
</header>

<style>
	@keyframes fade-in {
		from {
			opacity: 0;
			transform: translateY(-8px);
		}
		to {
			opacity: 1;
			transform: translateY(0);
		}
	}

	.animate-fade-in {
		animation: fade-in 0.2s ease-out;
	}
</style>
