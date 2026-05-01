<!-- ChangeLogList.svelte - Timeline-style list of changes grouped by date -->
<script lang="ts">
	import { createEventDispatcher, onMount } from 'svelte';
	import Icon from '$lib/components/ui/Icon.svelte';
	import {
		groupedChangelog,
		changelogStore,
		changelogLoading,
		type ChangelogEntry
	} from '$lib/stores/changelog';
	import ChangeLogEntry from './ChangeLogEntry.svelte';

	export let pageSize = 20;

	const dispatch = createEventDispatcher<{
		undo: { id: string };
	}>();

	let displayCount = pageSize;
	let loadMoreTrigger: HTMLDivElement;

	// Track which entries have expanded details
	let expandedEntries: Set<string> = new Set();

	// Flatten grouped entries for counting
	$: allEntries = $groupedChangelog.flatMap((g) => g.entries);
	$: hasMore = displayCount < allEntries.length;
	$: visibleGroups = getVisibleGroups($groupedChangelog, displayCount);

	function getVisibleGroups(
		groups: { label: string; entries: ChangelogEntry[] }[],
		count: number
	): { label: string; entries: ChangelogEntry[] }[] {
		let remaining = count;
		const result: { label: string; entries: ChangelogEntry[] }[] = [];

		for (const group of groups) {
			if (remaining <= 0) break;

			const visibleEntries = group.entries.slice(0, remaining);
			if (visibleEntries.length > 0) {
				result.push({
					label: group.label,
					entries: visibleEntries
				});
			}
			remaining -= visibleEntries.length;
		}

		return result;
	}

	function loadMore() {
		displayCount += pageSize;
	}

	function handleUndo(event: CustomEvent<{ id: string }>) {
		dispatch('undo', event.detail);
	}

	function handleToggleDetails(event: CustomEvent<{ id: string }>) {
		const id = event.detail.id;
		if (expandedEntries.has(id)) {
			expandedEntries.delete(id);
		} else {
			expandedEntries.add(id);
		}
		expandedEntries = expandedEntries; // Trigger reactivity
	}

	// Infinite scroll with Intersection Observer
	onMount(() => {
		if (!loadMoreTrigger) return;

		const observer = new IntersectionObserver(
			(entries) => {
				if (entries[0].isIntersecting && hasMore && !$changelogLoading) {
					loadMore();
				}
			},
			{ threshold: 0.1 }
		);

		observer.observe(loadMoreTrigger);

		return () => observer.disconnect();
	});
</script>

<div class="relative">
	{#if $changelogLoading}
		<div class="flex items-center justify-center py-12">
			<div
				class="w-8 h-8 border-2 border-accent-blue border-t-transparent rounded-full animate-spin"
			></div>
		</div>
	{:else if allEntries.length === 0}
		<div class="text-center py-12">
			<Icon name="Inbox" size={48} class="text-ink-muted mb-4 block" />
			<h3 class="text-lg font-semibold text-text-primary mb-2">No activity yet</h3>
			<p class="text-text-secondary">
				Your actions will appear here as you triage emails, create rules, and manage subscriptions.
			</p>
		</div>
	{:else}
		<!-- Timeline line -->
		<div class="absolute left-4 top-0 bottom-0 w-0.5 bg-bg-tertiary"></div>

		<div class="space-y-6 pl-6">
			{#each visibleGroups as group (group.label)}
				<div>
					<!-- Date group header -->
					<h3
						class="text-xs font-semibold text-text-muted uppercase tracking-wider mb-2 -ml-6 pl-6"
					>
						{group.label}
					</h3>

					<!-- Entries -->
					<div class="space-y-1">
						{#each group.entries as entry (entry.id)}
							<ChangeLogEntry
								{entry}
								showDetails={expandedEntries.has(entry.id)}
								on:undo={handleUndo}
								on:toggleDetails={handleToggleDetails}
							/>
						{/each}
					</div>
				</div>
			{/each}
		</div>

		<!-- Load more trigger for infinite scroll -->
		{#if hasMore}
			<div bind:this={loadMoreTrigger} class="py-4 text-center">
				<button
					on:click={loadMore}
					class="text-sm text-accent-blue hover:text-accent-blue/80 transition-colors"
				>
					Load more ({allEntries.length - displayCount} remaining)
				</button>
			</div>
		{/if}
	{/if}
</div>
