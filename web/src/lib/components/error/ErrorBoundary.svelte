<!--
  ErrorBoundary.svelte - Catch and display component errors
  Provides fallback UI for error states with retry functionality
  
  Note: Svelte doesn't have true error boundaries like React.
  This component works by catching errors in promises and providing
  a pattern for handling async errors gracefully.
-->
<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import type { AppError } from '$lib/errors/types';
	import { toAppError } from '$lib/errors/handler';
	import ErrorDisplay from './ErrorDisplay.svelte';

	/** Custom fallback content slot name */
	export let fallbackSlot: boolean = false;

	/** Callback when an error is caught */
	export let onError: ((error: AppError) => void) | undefined = undefined;

	/** Show detailed error info (for development) */
	export let showDetails: boolean = false;

	const dispatch = createEventDispatcher<{
		error: AppError;
		reset: void;
	}>();

	let error: AppError | null = null;
	let hasError = false;

	/** Catch an error and display fallback UI */
	export function catchError(err: unknown): void {
		const appError = toAppError(err);
		error = appError;
		hasError = true;

		if (onError) {
			onError(appError);
		}

		dispatch('error', appError);
	}

	/** Reset error state and show content again */
	export function reset(): void {
		error = null;
		hasError = false;
		dispatch('reset');
	}

	/** Retry action - resets and allows parent to re-attempt */
	function handleRetry() {
		reset();
	}

	// Catch unhandled promise rejections from child components
	onMount(() => {
		const handleUnhandledRejection = (event: PromiseRejectionEvent) => {
			// Only catch if we're still mounted and it's a relevant error
			if (event.reason && !hasError) {
				// Don't prevent default - let the error also log to console
				console.error('[ErrorBoundary] Unhandled promise rejection:', event.reason);
			}
		};

		window.addEventListener('unhandledrejection', handleUnhandledRejection);

		return () => {
			window.removeEventListener('unhandledrejection', handleUnhandledRejection);
		};
	});
</script>

{#if hasError && error}
	{#if fallbackSlot}
		<!-- Allow custom fallback UI via slot -->
		<slot name="fallback" {error} {reset}>
			<ErrorDisplay {error} onRetry={handleRetry} {showDetails} />
		</slot>
	{:else}
		<!-- Default error display -->
		<div class="error-boundary p-4">
			<ErrorDisplay {error} onRetry={handleRetry} {showDetails} />
		</div>
	{/if}
{:else}
	<!-- Normal content -->
	<slot />
{/if}
