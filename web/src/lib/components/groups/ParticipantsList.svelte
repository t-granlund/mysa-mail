<script lang="ts">
	import type { EmailAddress } from '$lib/types/api';
	import type { GroupParticipant } from '$lib/stores/groups';

	export let participants: (EmailAddress | GroupParticipant)[] = [];
	export let showMessageCount = true;
	export let maxVisible = 5;
	export let compact = false;

	let showAll = false;

	function getInitial(participant: EmailAddress | GroupParticipant): string {
		const name =
			('name' in participant && participant.name) ||
			('address' in participant ? participant.address : participant.email) ||
			'U';
		return name.charAt(0).toUpperCase();
	}

	function getName(participant: EmailAddress | GroupParticipant): string {
		if ('name' in participant && participant.name) return participant.name;
		return 'address' in participant ? participant.address : participant.email;
	}

	function getEmail(participant: EmailAddress | GroupParticipant): string {
		return 'address' in participant ? participant.address : participant.email;
	}

	function getMessageCount(participant: EmailAddress | GroupParticipant): number | null {
		return 'messageCount' in participant ? participant.messageCount : null;
	}

	// Avatar color based on email hash
	function getAvatarColor(email: string): string {
		const colors = [
			'bg-accent-blue',
			'bg-accent-purple',
			'bg-accent-green',
			'bg-accent-amber',
			'bg-accent-red'
		];
		const hash = email.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
		return colors[hash % colors.length];
	}

	$: visibleParticipants = showAll ? participants : participants.slice(0, maxVisible);
	$: hiddenCount = participants.length - maxVisible;
</script>

{#if compact}
	<!-- Compact stacked avatars -->
	<div class="flex items-center">
		<div class="flex -space-x-2" role="list" aria-label="Participants">
			{#each visibleParticipants as participant, i (getEmail(participant))}
				<div
					class="w-8 h-8 rounded-full flex items-center justify-center text-xs font-medium text-white ring-2 ring-bg-primary
						   {getAvatarColor(getEmail(participant))}"
					style="z-index: {participants.length - i}"
					title="{getName(participant)} ({getEmail(participant)})"
					role="listitem"
				>
					{getInitial(participant)}
				</div>
			{/each}
			{#if !showAll && hiddenCount > 0}
				<button
					class="w-8 h-8 rounded-full flex items-center justify-center text-xs font-medium
						   bg-bg-tertiary text-text-secondary ring-2 ring-bg-primary
						   hover:bg-bg-secondary transition-colors"
					on:click={() => (showAll = true)}
					title="Show {hiddenCount} more participants"
				>
					+{hiddenCount}
				</button>
			{/if}
		</div>
	</div>
{:else}
	<!-- Full participant list -->
	<ul class="space-y-2" role="list" aria-label="Participants">
		{#each visibleParticipants as participant (getEmail(participant))}
			<li class="flex items-center gap-3 group">
				<!-- Avatar -->
				<div
					class="flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center text-sm font-medium text-white
						   {getAvatarColor(getEmail(participant))}"
				>
					{getInitial(participant)}
				</div>

				<!-- Info -->
				<div class="flex-1 min-w-0">
					<p class="font-medium text-text-primary truncate">
						{getName(participant)}
					</p>
					<p class="text-sm text-text-muted truncate">
						{getEmail(participant)}
					</p>
				</div>

				<!-- Message count -->
				{#if showMessageCount && getMessageCount(participant)}
					<div class="flex-shrink-0 text-sm text-text-muted">
						<span class="px-2 py-0.5 rounded-full bg-bg-secondary">
							{getMessageCount(participant)} message{getMessageCount(participant) !== 1 ? 's' : ''}
						</span>
					</div>
				{/if}

				<!-- Action link -->
				<a
					href="/search?from={encodeURIComponent(getEmail(participant))}"
					class="flex-shrink-0 text-sm text-accent-blue opacity-0 group-hover:opacity-100
						   hover:underline transition-opacity"
				>
					View all
				</a>
			</li>
		{/each}

		{#if !showAll && hiddenCount > 0}
			<li>
				<button
					class="w-full text-sm text-accent-blue hover:underline text-left py-2"
					on:click={() => (showAll = true)}
				>
					Show {hiddenCount} more participant{hiddenCount !== 1 ? 's' : ''}...
				</button>
			</li>
		{:else if showAll && participants.length > maxVisible}
			<li>
				<button
					class="w-full text-sm text-text-muted hover:text-accent-blue text-left py-2"
					on:click={() => (showAll = false)}
				>
					Show less
				</button>
			</li>
		{/if}
	</ul>
{/if}
