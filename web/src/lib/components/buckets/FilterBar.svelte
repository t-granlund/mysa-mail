<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Dropdown } from '$lib/components/ui';
	import type { DropdownItem, OverlayTag } from '$lib/types';

	export let statusFilter: 'all' | 'unread' | 'read' = 'all';
	export let tagFilter: OverlayTag | 'all' = 'all';
	export let dateFilter: 'all' | 'today' | 'week' | 'month' = 'all';
	export let sortBy: 'newest' | 'oldest' | 'sender' = 'newest';

	const dispatch = createEventDispatcher<{
		filterChange: {
			status: typeof statusFilter;
			tag: typeof tagFilter;
			date: typeof dateFilter;
			sort: typeof sortBy;
		};
	}>();

	// Status options
	const statusOptions: DropdownItem[] = [
		{ id: 'all', label: 'All Messages' },
		{ id: 'unread', label: 'Unread Only' },
		{ id: 'read', label: 'Read Only' }
	];

	// Tag options
	const tagOptions: DropdownItem[] = [
		{ id: 'all', label: 'All Tags' },
		{ id: 'urgent', label: 'Urgent' },
		{ id: 'action_required', label: 'Action Required' },
		{ id: 'waiting_on', label: 'Waiting On' },
		{ id: 'fyi', label: 'FYI' },
		{ id: 'read_later', label: 'Read Later' }
	];

	// Date range options
	const dateOptions: DropdownItem[] = [
		{ id: 'all', label: 'All Time' },
		{ id: 'today', label: 'Today' },
		{ id: 'week', label: 'This Week' },
		{ id: 'month', label: 'This Month' }
	];

	// Sort options
	const sortOptions: DropdownItem[] = [
		{ id: 'newest', label: 'Newest First' },
		{ id: 'oldest', label: 'Oldest First' },
		{ id: 'sender', label: 'By Sender' }
	];

	function emitChange() {
		dispatch('filterChange', {
			status: statusFilter,
			tag: tagFilter,
			date: dateFilter,
			sort: sortBy
		});
	}

	function handleStatusChange(e: CustomEvent<string | string[]>) {
		const value = Array.isArray(e.detail) ? e.detail[0] : e.detail;
		statusFilter = value as typeof statusFilter;
		emitChange();
	}

	function handleTagChange(e: CustomEvent<string | string[]>) {
		const value = Array.isArray(e.detail) ? e.detail[0] : e.detail;
		tagFilter = value as typeof tagFilter;
		emitChange();
	}

	function handleDateChange(e: CustomEvent<string | string[]>) {
		const value = Array.isArray(e.detail) ? e.detail[0] : e.detail;
		dateFilter = value as typeof dateFilter;
		emitChange();
	}

	function handleSortChange(e: CustomEvent<string | string[]>) {
		const value = Array.isArray(e.detail) ? e.detail[0] : e.detail;
		sortBy = value as typeof sortBy;
		emitChange();
	}

	function clearFilters() {
		statusFilter = 'all';
		tagFilter = 'all';
		dateFilter = 'all';
		sortBy = 'newest';
		emitChange();
	}

	$: hasActiveFilters = statusFilter !== 'all' || tagFilter !== 'all' || dateFilter !== 'all';
</script>

<div class="flex flex-wrap items-center gap-3 p-4 bg-bg-secondary/50 border-b border-bg-tertiary">
	<!-- Status filter -->
	<div class="w-36">
		<Dropdown
			items={statusOptions}
			selected={statusFilter}
			placeholder="Status"
			on:change={handleStatusChange}
		/>
	</div>

	<!-- Tag filter -->
	<div class="w-40">
		<Dropdown
			items={tagOptions}
			selected={tagFilter}
			placeholder="Tags"
			on:change={handleTagChange}
		/>
	</div>

	<!-- Date filter -->
	<div class="w-36">
		<Dropdown
			items={dateOptions}
			selected={dateFilter}
			placeholder="Date"
			on:change={handleDateChange}
		/>
	</div>

	<!-- Spacer -->
	<div class="flex-1"></div>

	<!-- Clear filters -->
	{#if hasActiveFilters}
		<button
			on:click={clearFilters}
			class="text-sm text-accent-blue hover:text-accent-blue/80 transition-colors"
		>
			Clear filters
		</button>
	{/if}

	<!-- Sort -->
	<div class="w-36">
		<Dropdown
			items={sortOptions}
			selected={sortBy}
			placeholder="Sort"
			on:change={handleSortChange}
		/>
	</div>
</div>
