<!-- UndoCenter.svelte - Quick undo section -->
<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import {
		undoableChanges,
		lastUndoable,
		getEntryIcon,
		getEntryDescription,
		changelogStore
	} from '$lib/stores/changelog';
	import { formatRelativeTime } from '$lib/utils';
	import { Button, Card } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';

	export let maxQuickUndo = 5;

	const dispatch = createEventDispatcher<{
		undo: { id: string };
	}>();

	$: recentUndoable = $undoableChanges.slice(0, maxQuickUndo);
	$: hasUndoable = recentUndoable.length > 0;

	async function handleUndoLast() {
		if ($lastUndoable) {
			await changelogStore.undoEntry($lastUndoable.id);
			dispatch('undo', { id: $lastUndoable.id });
		}
	}

	async function handleUndo(id: string) {
		await changelogStore.undoEntry(id);
		dispatch('undo', { id });
	}
</script>

<Card padding="md">
	<div class="space-y-4">
		<!-- Header -->
		<div class="flex items-center justify-between">
			<h3 class="text-sm font-semibold text-text-primary flex items-center gap-2">
				<Icon name="RotateCcw" size={16} />
				Quick Undo
			</h3>
			{#if hasUndoable}
				<span class="text-xs text-text-muted">
					{$undoableChanges.length} undoable
				</span>
			{/if}
		</div>

		{#if !hasUndoable}
			<p class="text-sm text-text-muted text-center py-4">
				No undoable actions yet. Your recent actions will appear here.
			</p>
		{:else}
			<!-- Prominent undo last action button -->
			{#if $lastUndoable}
				<div class="bg-accent-blue/5 border border-accent-blue/20 rounded-lg p-3">
					<div class="flex items-center justify-between gap-3">
						<div class="flex items-center gap-2 min-w-0">
							<span class="flex-shrink-0" aria-hidden="true">
								<Icon name={getEntryIcon($lastUndoable.type)} size={20} />
							</span>
							<div class="min-w-0">
								<p class="text-sm text-text-primary truncate">
									{getEntryDescription($lastUndoable)}
								</p>
								<p class="text-xs text-text-muted">
									{formatRelativeTime($lastUndoable.timestamp)}
								</p>
							</div>
						</div>
						<Button variant="primary" size="sm" on:click={handleUndoLast}>
							Undo Last
						</Button>
					</div>
				</div>
			{/if}

			<!-- Recent undoable list -->
			{#if recentUndoable.length > 1}
				<div class="space-y-2">
					<p class="text-xs font-medium text-text-muted">Recent Actions</p>
					{#each recentUndoable.slice(1) as entry (entry.id)}
						<div
							class="flex items-center justify-between gap-2 py-2 px-3 bg-bg-secondary rounded-lg"
						>
							<div class="flex items-center gap-2 min-w-0">
								<span class="flex-shrink-0" aria-hidden="true">
									<Icon name={getEntryIcon(entry.type)} size={16} />
								</span>
								<span class="text-sm text-text-secondary truncate">
									{getEntryDescription(entry)}
								</span>
							</div>
							<Button
								variant="ghost"
								size="sm"
								on:click={() => handleUndo(entry.id)}
							>
								Undo
							</Button>
						</div>
					{/each}
				</div>
			{/if}
		{/if}

		<!-- Keyboard shortcut hint -->
		<p class="text-xs text-text-muted text-center">
			Press <kbd class="px-1.5 py-0.5 bg-bg-tertiary rounded text-[10px] font-mono">Ctrl</kbd> +
			<kbd class="px-1.5 py-0.5 bg-bg-tertiary rounded text-[10px] font-mono">Z</kbd> to undo last
			action
		</p>
	</div>
</Card>
