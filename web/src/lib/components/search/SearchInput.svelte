<script lang="ts">
	import { createEventDispatcher, onMount } from 'svelte';

	export let value = '';
	export let placeholder = 'Search emails...';
	export let autofocus = false;
	export let loading = false;
	export let size: 'sm' | 'md' | 'lg' = 'lg';

	let inputEl: HTMLInputElement;

	const dispatch = createEventDispatcher<{
		search: { query: string };
		input: { query: string };
		focus: void;
		blur: void;
		clear: void;
		escape: void;
	}>();

	onMount(() => {
		if (autofocus && inputEl) {
			// Small delay to ensure DOM is ready
			setTimeout(() => inputEl?.focus(), 50);
		}
	});

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Enter') {
			event.preventDefault();
			dispatch('search', { query: value });
		} else if (event.key === 'Escape') {
			event.preventDefault();
			if (value) {
				clearInput();
			} else {
				dispatch('escape');
				inputEl?.blur();
			}
		}
	}

	function handleInput() {
		dispatch('input', { query: value });
	}

	function clearInput() {
		value = '';
		dispatch('clear');
		dispatch('input', { query: '' });
		inputEl?.focus();
	}

	export function focus() {
		inputEl?.focus();
	}

	export function blur() {
		inputEl?.blur();
	}

	const sizeClasses = {
		sm: 'py-2 px-3 text-sm',
		md: 'py-2.5 px-4 text-base',
		lg: 'py-3 px-5 text-lg'
	};

	const iconSizes = {
		sm: 'w-4 h-4',
		md: 'w-5 h-5',
		lg: 'w-6 h-6'
	};
</script>

<div class="relative flex items-center w-full">
	<!-- Search Icon -->
	<div class="absolute left-4 text-text-muted pointer-events-none" aria-hidden="true">
		{#if loading}
			<svg class="{iconSizes[size]} animate-spin" fill="none" viewBox="0 0 24 24" aria-hidden="true">
				<circle
					class="opacity-25"
					cx="12"
					cy="12"
					r="10"
					stroke="currentColor"
					stroke-width="4"
				/>
				<path
					class="opacity-75"
					fill="currentColor"
					d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
				/>
			</svg>
		{:else}
			<svg class={iconSizes[size]} fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
				/>
			</svg>
		{/if}
	</div>

	<!-- Input -->
	<input
		bind:this={inputEl}
		bind:value
		type="search"
		role="searchbox"
		{placeholder}
		autocomplete="off"
		autocapitalize="off"
		spellcheck="false"
		class="w-full {sizeClasses[size]} pl-12 pr-10 bg-white dark:bg-dark-surface-tertiary border border-bg-tertiary dark:border-dark-border rounded-xl
			   text-text-primary dark:text-dark-text-primary placeholder-text-muted dark:placeholder-dark-text-muted
			   focus:outline-none focus:ring-2 focus:ring-accent-blue focus:border-transparent
			   transition-all duration-200 min-h-[44px]"
		on:keydown={handleKeydown}
		on:input={handleInput}
		on:focus={() => dispatch('focus')}
		on:blur={() => dispatch('blur')}
		aria-label="Search emails"
		aria-busy={loading}
		aria-describedby={loading ? 'search-status' : undefined}
	/>
	
	<!-- Loading status for screen readers -->
	{#if loading}
		<span id="search-status" class="sr-only">Searching...</span>
	{/if}

	<!-- Clear Button -->
	{#if value}
		<button
			type="button"
			class="absolute right-3 p-2 text-text-muted dark:text-dark-text-muted 
			       hover:text-text-primary dark:hover:text-dark-text-primary
			       rounded-full hover:bg-bg-secondary dark:hover:bg-dark-surface-secondary 
			       focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-blue
			       transition-colors min-w-[36px] min-h-[36px] flex items-center justify-center"
			on:click={clearInput}
			title="Clear search (Esc)"
			aria-label="Clear search"
		>
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M6 18L18 6M6 6l12 12"
				/>
			</svg>
		</button>
	{/if}
</div>
