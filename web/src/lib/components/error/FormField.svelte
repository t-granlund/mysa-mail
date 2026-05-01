<!--
  FormField.svelte - Form field wrapper with validation display
  Shows error messages and styling for validated form fields
-->
<script lang="ts">
	import { createEventDispatcher } from 'svelte';

	/** Field name (used for error matching) */
	export let name: string;

	/** Field label */
	export let label: string = '';

	/** Error message for this field */
	export let error: string | null = null;

	/** Whether the field has been touched */
	export let touched: boolean = false;

	/** Show error only when touched */
	export let showErrorOnTouch: boolean = true;

	/** Required indicator */
	export let required: boolean = false;

	/** Help text */
	export let helpText: string = '';

	/** Compact mode */
	export let compact: boolean = false;

	const dispatch = createEventDispatcher<{
		blur: void;
	}>();

	function handleBlur() {
		dispatch('blur');
	}

	$: showError = error && (showErrorOnTouch ? touched : true);
	$: fieldId = `field-${name}`;
	$: errorId = `error-${name}`;
</script>

<div class="form-field {compact ? 'mb-3' : 'mb-4'}">
	{#if label}
		<label
			for={fieldId}
			class="block text-sm font-medium mb-1 {showError
				? 'text-red-600 dark:text-red-400'
				: 'text-text-secondary dark:text-dark-text-secondary'}"
		>
			{label}
			{#if required}
				<span class="text-red-500 ml-0.5" aria-hidden="true">*</span>
				<span class="sr-only">(required)</span>
			{/if}
		</label>
	{/if}

	<!-- Field slot with error styling context -->
	<div class="field-wrapper" class:has-error={showError} on:blur={handleBlur}>
		<slot {fieldId} {errorId} hasError={showError} />
	</div>

	<!-- Error message -->
	{#if showError}
		<p
			id={errorId}
			class="mt-1 text-sm text-red-600 dark:text-red-400 flex items-center gap-1"
			role="alert"
		>
			<svg class="w-4 h-4 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
				<path
					fill-rule="evenodd"
					d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
					clip-rule="evenodd"
				/>
			</svg>
			<span>{error}</span>
		</p>
	{:else if helpText}
		<p class="mt-1 text-sm text-text-muted dark:text-dark-text-muted">
			{helpText}
		</p>
	{/if}
</div>

<style>
	/* Error styling for inputs inside the wrapper */
	.field-wrapper.has-error :global(input),
	.field-wrapper.has-error :global(textarea),
	.field-wrapper.has-error :global(select) {
		border-color: rgb(220 38 38); /* red-600 */
		--tw-ring-color: rgb(220 38 38 / 0.5);
	}

	.field-wrapper.has-error :global(input:focus),
	.field-wrapper.has-error :global(textarea:focus),
	.field-wrapper.has-error :global(select:focus) {
		border-color: rgb(220 38 38);
		box-shadow: 0 0 0 3px rgb(220 38 38 / 0.2);
	}

	:global(.dark) .field-wrapper.has-error :global(input),
	:global(.dark) .field-wrapper.has-error :global(textarea),
	:global(.dark) .field-wrapper.has-error :global(select) {
		border-color: rgb(248 113 113); /* red-400 */
	}
</style>
