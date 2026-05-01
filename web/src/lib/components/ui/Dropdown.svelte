<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { slide } from 'svelte/transition';
	import type { DropdownItem } from '$types';
	import { generateId, prefersReducedMotion, announceToScreenReader } from '$lib/utils/a11y';

	export let items: DropdownItem[] = [];
	export let placeholder = 'Select...';
	export let multiSelect = false;
	export let selected: string | string[] = multiSelect ? [] : '';
	export let disabled = false;
	/** Accessible label for the dropdown */
	export let label = '';

	const dispatch = createEventDispatcher<{
		change: string | string[];
	}>();

	let open = false;
	let focusedIndex = -1;
	let triggerElement: HTMLButtonElement;
	let listElement: HTMLUListElement;

	// Generate unique IDs for ARIA
	const listboxId = generateId('listbox');
	const labelId = label ? generateId('dropdown-label') : undefined;

	$: reducedMotion = prefersReducedMotion();
	$: transitionDuration = reducedMotion ? 0 : 150;

	$: selectedItems = Array.isArray(selected) ? selected : selected ? [selected] : [];
	$: displayValue =
		selectedItems.length > 0
			? items
					.filter((item) => selectedItems.includes(item.id))
					.map((item) => item.label)
					.join(', ')
			: placeholder;

	function toggleOpen() {
		if (disabled) return;
		open = !open;
		if (open) {
			focusedIndex = items.findIndex((item) => selectedItems.includes(item.id));
			if (focusedIndex === -1) focusedIndex = 0;
			announceToScreenReader(`${items.length} options available`);
		}
	}

	function selectItem(item: DropdownItem) {
		if (item.disabled) return;

		if (multiSelect) {
			const currentSelected = Array.isArray(selected) ? selected : [];
			if (currentSelected.includes(item.id)) {
				selected = currentSelected.filter((id) => id !== item.id);
			} else {
				selected = [...currentSelected, item.id];
			}
		} else {
			selected = item.id;
			open = false;
		}
		dispatch('change', selected);
	}

	function handleKeydown(event: KeyboardEvent) {
		if (disabled) return;

		switch (event.key) {
			case 'Enter':
			case ' ':
				event.preventDefault();
				if (open && focusedIndex >= 0) {
					selectItem(items[focusedIndex]);
				} else {
					toggleOpen();
				}
				break;
			case 'ArrowDown':
				event.preventDefault();
				if (!open) {
					open = true;
					focusedIndex = 0;
				} else {
					focusedIndex = Math.min(focusedIndex + 1, items.length - 1);
				}
				break;
			case 'ArrowUp':
				event.preventDefault();
				if (open) {
					focusedIndex = Math.max(focusedIndex - 1, 0);
				}
				break;
			case 'Escape':
				event.preventDefault();
				open = false;
				triggerElement?.focus();
				break;
			case 'Tab':
				open = false;
				break;
		}
	}

	function handleClickOutside(event: MouseEvent) {
		const target = event.target as Node;
		if (!triggerElement?.contains(target) && !listElement?.contains(target)) {
			open = false;
		}
	}
</script>

<svelte:window on:click={handleClickOutside} />

<div class="relative">
	<!-- Hidden label for screen readers -->
	{#if label}
		<span id={labelId} class="sr-only">{label}</span>
	{/if}

	<!-- Trigger -->
	<button
		bind:this={triggerElement}
		type="button"
		class="w-full flex items-center justify-between gap-2 px-3 py-2 text-left min-h-[44px]
			   bg-white dark:bg-dark-surface-tertiary border rounded-lg transition-all duration-150
			   focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue focus-visible:ring-offset-2
			   {open
			? 'border-accent-blue ring-2 ring-accent-blue/20'
			: 'border-bg-tertiary dark:border-dark-border'}
			   {disabled
			? 'opacity-50 cursor-not-allowed'
			: 'hover:border-text-muted dark:hover:border-dark-text-muted cursor-pointer'}"
		aria-haspopup="listbox"
		aria-expanded={open}
		aria-controls={listboxId}
		aria-labelledby={labelId}
		aria-disabled={disabled}
		{disabled}
		on:click={toggleOpen}
		on:keydown={handleKeydown}
	>
		<span
			class="truncate {selectedItems.length === 0
				? 'text-text-muted dark:text-dark-text-muted'
				: 'text-text-primary dark:text-dark-text-primary'}"
		>
			{displayValue}
		</span>
		<svg
			class="w-4 h-4 text-text-muted dark:text-dark-text-muted transition-transform {open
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

	<!-- Dropdown list -->
	{#if open}
		<ul
			id={listboxId}
			bind:this={listElement}
			class="absolute z-50 w-full mt-1 py-1 bg-white dark:bg-dark-surface-secondary border border-bg-tertiary dark:border-dark-border rounded-lg shadow-medium dark:shadow-dark-medium
				   max-h-60 overflow-y-auto"
			role="listbox"
			aria-multiselectable={multiSelect}
			aria-labelledby={labelId}
			aria-activedescendant={focusedIndex >= 0 ? `${listboxId}-option-${focusedIndex}` : undefined}
			tabindex="-1"
			transition:slide={{ duration: transitionDuration }}
		>
			{#each items as item, index}
				<li
					id="{listboxId}-option-{index}"
					role="option"
					aria-selected={selectedItems.includes(item.id)}
					aria-disabled={item.disabled}
					class="px-3 py-2 cursor-pointer flex items-center gap-2 transition-colors min-h-[44px]
						   {item.disabled
						? 'text-text-muted dark:text-dark-text-muted cursor-not-allowed'
						: 'text-text-primary dark:text-dark-text-primary'}
						   {focusedIndex === index ? 'bg-bg-secondary dark:bg-dark-surface-tertiary' : ''}
						   {selectedItems.includes(item.id) && !item.disabled ? 'text-accent-blue' : ''}
						   {!item.disabled ? 'hover:bg-bg-secondary dark:hover:bg-dark-surface-tertiary' : ''}"
					on:click={() => selectItem(item)}
					on:mouseenter={() => (focusedIndex = index)}
					on:keydown
				>
					{#if multiSelect}
						<span
							class="w-4 h-4 border rounded flex items-center justify-center
								   {selectedItems.includes(item.id)
								? 'bg-accent-blue border-accent-blue text-white'
								: 'border-text-muted dark:border-dark-text-muted'}"
						>
							{#if selectedItems.includes(item.id)}
								<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
									<path
										stroke-linecap="round"
										stroke-linejoin="round"
										stroke-width="3"
										d="M5 13l4 4L19 7"
									/>
								</svg>
							{/if}
						</span>
					{/if}
					<span class="truncate">{item.label}</span>
					{#if !multiSelect && selectedItems.includes(item.id)}
						<svg class="w-4 h-4 ml-auto" fill="none" stroke="currentColor" viewBox="0 0 24 24">
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M5 13l4 4L19 7"
							/>
						</svg>
					{/if}
				</li>
			{/each}
		</ul>
	{/if}
</div>
