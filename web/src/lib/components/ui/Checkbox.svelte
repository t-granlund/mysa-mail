<script lang="ts">
	import { createEventDispatcher } from 'svelte';

	export let checked = false;
	export let indeterminate = false;
	export let disabled = false;
	export let label = '';
	export let id = `checkbox-${Math.random().toString(36).slice(2, 9)}`;

	const dispatch = createEventDispatcher<{
		change: boolean;
	}>();

	let inputElement: HTMLInputElement;

	$: if (inputElement) {
		inputElement.indeterminate = indeterminate;
	}

	function handleChange(event: Event) {
		const target = event.target as HTMLInputElement;
		checked = target.checked;
		indeterminate = false;
		dispatch('change', checked);
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === ' ' || event.key === 'Enter') {
			event.preventDefault();
			if (!disabled) {
				checked = !checked;
				indeterminate = false;
				dispatch('change', checked);
			}
		}
	}
</script>

<label
	class="inline-flex items-center gap-2 cursor-pointer select-none
		   {disabled ? 'opacity-50 cursor-not-allowed' : ''}"
	for={id}
>
	<span class="relative flex-shrink-0">
		<input
			bind:this={inputElement}
			type="checkbox"
			{id}
			{checked}
			{disabled}
			aria-checked={indeterminate ? 'mixed' : checked}
			aria-disabled={disabled}
			class="sr-only peer"
			on:change={handleChange}
			on:keydown={handleKeydown}
		/>
		<span
			class="w-5 h-5 border-2 rounded flex items-center justify-center transition-all duration-150
				   peer-focus-visible:ring-2 peer-focus-visible:ring-accent-blue peer-focus-visible:ring-offset-2 dark:peer-focus-visible:ring-offset-dark-surface
				   {checked || indeterminate
					? 'bg-accent-blue border-accent-blue'
					: 'bg-white dark:bg-dark-surface-tertiary border-text-muted dark:border-dark-text-muted hover:border-accent-blue'}"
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
	</span>

	{#if label}
		<span class="text-sm text-text-primary dark:text-dark-text-primary">{label}</span>
	{/if}

	<slot />
</label>
