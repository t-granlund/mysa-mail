<!-- Changelog Page - Activity history with undo support -->
<script lang="ts">
	import {
		ChangeLogHeader,
		ChangeLogStats,
		ChangeLogFilters,
		ChangeLogList,
		UndoCenter
	} from '$lib/components/changelog';
	import { Card, Icon } from '$lib/components/ui';
	import { changelogStore, filteredChangelog } from '$lib/stores/changelog';
	import { toast } from '$lib/stores/toasts';

	$: hasEntries = $filteredChangelog.length > 0;

	async function handleUndo(event: CustomEvent<{ id: string }>) {
		const success = await changelogStore.undoEntry(event.detail.id);
		if (success) {
			toast.success('Action undone', { description: 'The action has been reversed.' });
		} else {
			toast.error('Undo failed', { description: 'Could not undo this action.' });
		}
	}

	function handleClear() {
		toast.info('History cleared', { description: 'Old entries have been removed.' });
	}

	function handleExport() {
		toast.success('Exported', { description: 'Activity log downloaded as JSON.' });
	}
</script>

<svelte:head>
	<title>Activity Log | Mysa Mail</title>
</svelte:head>

<div class="p-6 max-w-6xl mx-auto space-y-6">
	<!-- Page Header -->
	<ChangeLogHeader on:clear={handleClear} on:export={handleExport} />

	<!-- Stats Summary -->
	<ChangeLogStats />

	<!-- Main Content Grid -->
	<div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
		<!-- Undo Center (Sidebar on large screens) -->
		<div class="lg:col-span-1 lg:order-2">
			<div class="lg:sticky lg:top-6">
				<UndoCenter on:undo={handleUndo} />
			</div>
		</div>

		<!-- Activity Timeline -->
		<div class="lg:col-span-2 lg:order-1">
			<Card padding="md">
				<div class="space-y-4">
					<!-- Filters -->
					<div class="flex items-center justify-between gap-4">
						<h2 class="text-lg font-semibold text-text-primary">Activity Timeline</h2>
					</div>

					<ChangeLogFilters />

					<!-- Divider -->
					<hr class="border-bg-tertiary" />

					<!-- Timeline List -->
					<ChangeLogList on:undo={handleUndo} />
				</div>
			</Card>
		</div>
	</div>

	<!-- Empty State Hint -->
	{#if !hasEntries}
		<Card padding="lg">
			<div class="text-center">
				<Icon name="ClipboardList" size={56} class="text-ink-muted mb-4" />
				<h3 class="text-lg font-semibold text-text-primary mb-2">Ready to track your actions!</h3>
				<p class="text-text-secondary max-w-md mx-auto">
					As you triage emails, create rules, and manage subscriptions, all your actions will appear
					here. You can always undo if you make a mistake!
				</p>
				<div class="mt-6 flex flex-wrap justify-center gap-4 text-sm text-text-muted">
					<div class="flex items-center gap-1">
						<span>✅</span> Triage emails
					</div>
					<div class="flex items-center gap-1">
						<Icon name="FileText" size={16} /> Create rules
					</div>
					<div class="flex items-center gap-1">
						<Icon name="Mail" size={16} /> Manage subscriptions
					</div>
					<div class="flex items-center gap-1">
						<span>↩️</span> Undo mistakes
					</div>
				</div>
			</div>
		</Card>
	{/if}
</div>
