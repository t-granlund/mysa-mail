<!-- ChangeLogHeader.svelte - Page header with actions -->
<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Button } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import { changelog, changelogStore } from '$lib/stores/changelog';

	export let showExport = true;

	const dispatch = createEventDispatcher<{
		clear: void;
		export: void;
	}>();

	let showClearConfirm = false;

	function handleClear() {
		if (showClearConfirm) {
			changelogStore.clearOldEntries(10); // Keep last 10
			showClearConfirm = false;
			dispatch('clear');
		} else {
			showClearConfirm = true;
			// Auto-reset after 3 seconds
			setTimeout(() => {
				showClearConfirm = false;
			}, 3000);
		}
	}

	function handleExport() {
		// Export as JSON
		const data = JSON.stringify($changelog, null, 2);
		const blob = new Blob([data], { type: 'application/json' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `mysa-mail-activity-${new Date().toISOString().split('T')[0]}.json`;
		a.click();
		URL.revokeObjectURL(url);
		dispatch('export');
	}
</script>

<header class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
	<div>
		<h1 class="text-2xl font-bold text-text-primary flex items-center gap-2">
			<Icon name="ScrollText" size={16} />
			Activity Log
		</h1>
		<p class="text-text-secondary mt-1">
			Review your recent actions and undo mistakes
		</p>
	</div>

	<div class="flex items-center gap-2">
		{#if showExport}
			<Button variant="ghost" size="sm" on:click={handleExport}>
				<Icon name="Download" size={16} />
				Export
			</Button>
		{/if}

		<Button
			variant={showClearConfirm ? 'danger' : 'ghost'}
			size="sm"
			on:click={handleClear}
		>
			{#if showClearConfirm}
				<Icon name="AlertTriangle" size={16} />
				Confirm Clear
			{:else}
				<Icon name="Trash2" size={16} />
				Clear Old
			{/if}
		</Button>
	</div>
</header>
