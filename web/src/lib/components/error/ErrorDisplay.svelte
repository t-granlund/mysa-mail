<!--
  ErrorDisplay.svelte - Reusable error display component
  Shows user-friendly error messages with appropriate icons and retry options
-->
<script lang="ts">
	import type { AppError, ErrorCode } from '$lib/errors/types';
	import { Button, Icon } from '$lib/components/ui';
	import type { IconName } from '$lib/components/ui/Icon.svelte';

	export let error: AppError;
	export let onRetry: (() => void) | undefined = undefined;
	export let compact: boolean = false;
	export let showDetails: boolean = false;

	// Error code to icon mapping
	const iconMap: Record<ErrorCode, IconName> = {
		NETWORK_ERROR: 'Wifi',
		AUTH_ERROR: 'Lock',
		NOT_FOUND: 'SearchX',
		RATE_LIMITED: 'Clock',
		SERVER_ERROR: 'Wrench',
		VALIDATION_ERROR: 'AlertTriangle',
		TIMEOUT_ERROR: 'Hourglass',
		ABORT_ERROR: 'XCircle',
		UNKNOWN: 'HelpCircle'
	};

	// Error code to color mapping (using calmer sage/coral tones)
	const colors: Record<ErrorCode, string> = {
		NETWORK_ERROR: 'text-coral-500',
		AUTH_ERROR: 'text-coral-600',
		NOT_FOUND: 'text-sage-500',
		RATE_LIMITED: 'text-coral-400',
		SERVER_ERROR: 'text-coral-600',
		VALIDATION_ERROR: 'text-coral-400',
		TIMEOUT_ERROR: 'text-coral-500',
		ABORT_ERROR: 'text-sage-500',
		UNKNOWN: 'text-coral-500'
	};

	let detailsExpanded = false;

	$: icon = iconMap[error.code] ?? iconMap.UNKNOWN;
	$: colorClass = colors[error.code] ?? colors.UNKNOWN;
</script>

{#if compact}
	<!-- Compact inline error -->
	<div class="flex items-center gap-2 text-sm {colorClass}">
		<span><Icon name={icon} size={16} strokeWidth={1.5} /></span>
		<span>{error.message}</span>
		{#if onRetry && error.retryable}
			<button
				type="button"
				on:click={onRetry}
				class="ml-2 underline hover:no-underline focus:outline-none focus:ring-2 focus:ring-primary-500 rounded"
			>
				Retry
			</button>
		{/if}
	</div>
{:else}
	<!-- Full error display -->
	<div
		class="rounded-lg border bg-white dark:bg-dark-surface-secondary p-6 shadow-sm"
		role="alert"
		aria-live="polite"
	>
		<div class="flex flex-col items-center text-center">
			<!-- Icon -->
			<div class="text-5xl mb-4" aria-hidden="true">
				<Icon name={icon} size={48} strokeWidth={1.5} />
			</div>

			<!-- Title -->
			<h3 class="text-lg font-semibold text-text-primary dark:text-dark-text-primary mb-2">
				{#if error.code === 'NETWORK_ERROR'}
					Taking a moment to reconnect
				{:else if error.code === 'AUTH_ERROR'}
					Let's get you signed in
				{:else if error.code === 'NOT_FOUND'}
					Hmm, we couldn't find that
				{:else if error.code === 'RATE_LIMITED'}
					Let's take a breather
				{:else if error.code === 'SERVER_ERROR'}
					Our servers need a moment
				{:else if error.code === 'VALIDATION_ERROR'}
					Let's double-check that
				{:else if error.code === 'TIMEOUT_ERROR'}
					This is taking longer than usual
				{:else}
					We hit a small bump
				{/if}
			</h3>

			<!-- Message -->
			<p class="text-text-secondary dark:text-dark-text-muted mb-2 max-w-md">
				{error.message}
			</p>

			<!-- Reassuring message -->
			<p class="text-sm text-sage-500 mb-4">Don't worry — these things happen. We're here to help.</p>

			<!-- Actions -->
			<div class="flex gap-3">
				{#if onRetry && error.retryable}
					<Button on:click={onRetry} variant="primary">
						Let's Try Again
					</Button>
				{/if}

				{#if showDetails && error.details}
					<Button
						variant="ghost"
						on:click={() => (detailsExpanded = !detailsExpanded)}
						aria-expanded={detailsExpanded}
					>
						{detailsExpanded ? 'Hide' : 'Show'} Details
					</Button>
				{/if}
			</div>

			<!-- Details (collapsible) -->
			{#if showDetails && detailsExpanded && error.details}
				<div class="mt-4 w-full">
					<pre
						class="text-left text-xs bg-bg-tertiary dark:bg-dark-surface p-4 rounded-lg overflow-auto max-h-48 text-text-secondary dark:text-dark-text-secondary">
{JSON.stringify(error.details, null, 2)}
					</pre>
					{#if error.endpoint}
						<p class="text-xs text-text-muted mt-2">
							Endpoint: <code class="font-mono">{error.endpoint}</code>
						</p>
					{/if}
					{#if error.status}
						<p class="text-xs text-text-muted">
							Status: <code class="font-mono">{error.status}</code>
						</p>
					{/if}
				</div>
			{/if}
		</div>
	</div>
{/if}
