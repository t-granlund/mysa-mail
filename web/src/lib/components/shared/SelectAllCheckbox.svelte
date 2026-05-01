<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { slide } from 'svelte/transition';

	/** Whether all items are selected */
	export let allSelected = false;
	/** Whether some (but not all) items are selected */
	export let someSelected = false;
	/** Total number of items */
	export let totalCount = 0;
	/** Whether dropdown is disabled */
	export let disabled = false;
	/** Custom filter options (optional) */
	export let customFilters: Array<{ label: string; value: string }> = [];

	const dispatch = createEventDispatcher<{
		selectAll: void;
		selectNone: void;
		selectRead: void;
		selectUnread: void;
		selectFilter: { value: string };
	}>();

	let showDropdown = false;
	let dropdownEl: HTMLDivElement;
	let checkboxEl: HTMLButtonElement;

	// Computed state
	$: checked = allSelected;
	$: indeterminate = someSelected && !allSelected;

	function handleCheckboxClick() {
		if (disabled) return;

		if (allSelected || someSelected) {
			dispatch('selectNone');
		} else {
			dispatch('selectAll');
		}
	}

	function toggleDropdown(e: MouseEvent) {
		e.stopPropagation();
		if (disabled) return;
		showDropdown = !showDropdown;
	}

	function handleOptionClick(option: string) {
		switch (option) {
			case 'all':
				dispatch('selectAll');
				break;
			case 'none':
				dispatch('selectNone');
				break;
			case 'read':
				dispatch('selectRead');
				break;
			case 'unread':
				dispatch('selectUnread');
				break;
			default:
				dispatch('selectFilter', { value: option });
		}
		showDropdown = false;
	}

	function handleClickOutside(e: MouseEvent) {
		if (!dropdownEl?.contains(e.target as Node) && !checkboxEl?.contains(e.target as Node)) {
			showDropdown = false;
		}
	}

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			showDropdown = false;
		}
	}
</script>

<svelte:window on:click={handleClickOutside} on:keydown={handleKeydown} />

<div class="relative inline-flex items-center">
	<!-- Checkbox button -->
	<button
		bind:this={checkboxEl}
		type="button"
		class="relative flex items-center gap-1 p-1 -m-1 rounded-md transition-colors
			   {disabled
			? 'opacity-50 cursor-not-allowed'
			: 'hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary'}"
		on:click={handleCheckboxClick}
		{disabled}
		aria-label={checked ? 'Deselect all' : 'Select all'}
	>
		<!-- Custom checkbox visual -->
		<span
			class="w-5 h-5 border-2 rounded flex items-center justify-center transition-all duration-150
				   {checked || indeterminate
				? 'bg-accent-blue border-accent-blue'
				: 'bg-white dark:bg-dark-surface-tertiary border-text-muted dark:border-dark-text-muted'}"
			aria-hidden="true"
		>
			{#if checked}
				<svg class="w-3.5 h-3.5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="3"
						d="M5 13l4 4L19 7"
					/>
				</svg>
			{:else if indeterminate}
				<svg class="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 12h14" />
				</svg>
			{/if}
		</span>
	</button>

	<!-- Dropdown toggle -->
	<button
		type="button"
		class="p-1 rounded transition-colors
			   {disabled
			? 'opacity-50 cursor-not-allowed'
			: 'hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary'}"
		on:click={toggleDropdown}
		{disabled}
		aria-label="Selection options"
		aria-haspopup="true"
		aria-expanded={showDropdown}
	>
		<svg
			class="w-4 h-4 text-text-secondary dark:text-dark-text-secondary transition-transform
				   {showDropdown ? 'rotate-180' : ''}"
			fill="none"
			stroke="currentColor"
			viewBox="0 0 24 24"
		>
			<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
		</svg>
	</button>

	<!-- Dropdown menu -->
	{#if showDropdown}
		<div
			bind:this={dropdownEl}
			class="absolute top-full left-0 mt-1 min-w-[160px] bg-white dark:bg-dark-surface-secondary
				   border border-bg-tertiary dark:border-dark-border rounded-lg shadow-lg py-1 z-50"
			transition:slide={{ duration: 150 }}
			role="menu"
		>
			<!-- Select All -->
			<button
				type="button"
				class="w-full px-3 py-2 text-left text-sm flex items-center gap-2
					   text-text-primary dark:text-dark-text-primary
					   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors"
				on:click={() => handleOptionClick('all')}
				role="menuitem"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
					/>
				</svg>
				<span>Select all</span>
				{#if totalCount > 0}
					<span class="ml-auto text-xs text-text-muted dark:text-dark-text-muted">{totalCount}</span
					>
				{/if}
			</button>

			<!-- Select None -->
			<button
				type="button"
				class="w-full px-3 py-2 text-left text-sm flex items-center gap-2
					   text-text-primary dark:text-dark-text-primary
					   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors"
				on:click={() => handleOptionClick('none')}
				role="menuitem"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"
					/>
				</svg>
				<span>Select none</span>
			</button>

			<!-- Divider -->
			<div class="my-1 border-t border-bg-tertiary dark:border-dark-border"></div>

			<!-- Select Read -->
			<button
				type="button"
				class="w-full px-3 py-2 text-left text-sm flex items-center gap-2
					   text-text-primary dark:text-dark-text-primary
					   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors"
				on:click={() => handleOptionClick('read')}
				role="menuitem"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M3 19v-8.93a2 2 0 01.89-1.664l7-4.666a2 2 0 012.22 0l7 4.666A2 2 0 0121 10.07V19M3 19a2 2 0 002 2h14a2 2 0 002-2M3 19l6.75-4.5M21 19l-6.75-4.5M3 10l6.75 4.5M21 10l-6.75 4.5m0 0l-1.14.76a2 2 0 01-2.22 0l-1.14-.76"
					/>
				</svg>
				<span>Select read</span>
			</button>

			<!-- Select Unread -->
			<button
				type="button"
				class="w-full px-3 py-2 text-left text-sm flex items-center gap-2
					   text-text-primary dark:text-dark-text-primary
					   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors"
				on:click={() => handleOptionClick('unread')}
				role="menuitem"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
					/>
				</svg>
				<span>Select unread</span>
			</button>

			<!-- Custom filters -->
			{#if customFilters.length > 0}
				<div class="my-1 border-t border-bg-tertiary dark:border-dark-border"></div>
				{#each customFilters as filter}
					<button
						type="button"
						class="w-full px-3 py-2 text-left text-sm
							   text-text-primary dark:text-dark-text-primary
							   hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary transition-colors"
						on:click={() => handleOptionClick(filter.value)}
						role="menuitem"
					>
						{filter.label}
					</button>
				{/each}
			{/if}
		</div>
	{/if}
</div>
