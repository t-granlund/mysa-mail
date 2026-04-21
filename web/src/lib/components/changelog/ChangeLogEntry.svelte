<!-- ChangeLogEntry.svelte - Single entry in the change log -->
<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import {
		type ChangelogEntry,
		getEntryIcon,
		getEntryDescription
	} from '$lib/stores/changelog';
	import { formatRelativeTime } from '$lib/utils';
	import { Button } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';

	export let entry: ChangelogEntry;
	export let showDetails = false;

	const dispatch = createEventDispatcher<{
		undo: { id: string };
		toggleDetails: { id: string };
	}>();

	$: icon = getEntryIcon(entry.type);
	$: description = getEntryDescription(entry);
	$: timeAgo = formatRelativeTime(entry.timestamp);
	$: isUndone = entry.undone;
	$: canUndo = entry.undoable && !entry.undone;

	function handleUndo() {
		dispatch('undo', { id: entry.id });
	}

	function toggleDetails() {
		showDetails = !showDetails;
		dispatch('toggleDetails', { id: entry.id });
	}
</script>

<div
	class="group relative py-3 px-4 rounded-lg transition-colors hover:bg-bg-secondary"
	class:opacity-50={isUndone}
	class:line-through={isUndone}
>
	<!-- Timeline dot -->
	<div class="absolute left-0 top-5 -ml-1 w-2 h-2 rounded-full bg-accent-blue"></div>

	<div class="flex items-start gap-3">
		<!-- Icon -->
		<span class="flex-shrink-0" aria-hidden="true">
			<Icon name={icon} size={20} />
		</span>

		<!-- Content -->
		<div class="flex-1 min-w-0">
			<div class="flex items-start justify-between gap-2">
				<div>
					<p
						class="text-sm text-text-primary"
						class:line-through={isUndone}
						class:text-text-muted={isUndone}
					>
						{description}
					</p>
					<p class="text-xs text-text-muted mt-0.5">{timeAgo}</p>
				</div>

				<!-- Actions -->
				<div
					class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
				>
					{#if canUndo}
						<Button variant="ghost" size="sm" on:click={handleUndo}>Undo</Button>
					{/if}
					{#if entry.details || entry.messageIds?.length}
						<Button variant="ghost" size="sm" on:click={toggleDetails}>
							{showDetails ? 'Less' : 'More'}
						</Button>
					{/if}
				</div>
			</div>

			<!-- Undone indicator -->
			{#if isUndone}
				<span
					class="inline-flex items-center gap-1 mt-1 px-2 py-0.5 text-xs rounded-full bg-bg-tertiary text-text-muted"
				>
					<Icon name="RotateCcw" size={12} />
					Undone
				</span>
			{/if}

			<!-- Expandable details -->
			{#if showDetails}
				<div
					class="mt-2 p-3 bg-bg-tertiary rounded-lg text-xs text-text-secondary space-y-1"
				>
					{#if entry.fromBucket}
						<p><span class="font-medium">From:</span> {entry.fromBucket}</p>
					{/if}
					{#if entry.toBucket}
						<p><span class="font-medium">To:</span> {entry.toBucket}</p>
					{/if}
					{#if entry.messageIds?.length}
						<p><span class="font-medium">Messages:</span> {entry.messageIds.length} affected</p>
					{/if}
					{#if entry.tag}
						<p><span class="font-medium">Tag:</span> {entry.tag}</p>
					{/if}
					{#if entry.ruleName}
						<p><span class="font-medium">Rule:</span> {entry.ruleName}</p>
					{/if}
					{#if entry.details}
						<details class="mt-2">
							<summary class="cursor-pointer font-medium">Raw Details</summary>
							<pre class="mt-1 text-[10px] overflow-auto">{JSON.stringify(
									entry.details,
									null,
									2
								)}</pre>
						</details>
					{/if}
				</div>
			{/if}
		</div>
	</div>
</div>
