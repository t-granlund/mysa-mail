<!--
  +error.svelte - SvelteKit Error Page
  Handles all unhandled errors with nice UI and recovery options
-->
<script lang="ts">
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { Button } from '$lib/components/ui';
	import Icon from '$lib/components/ui/Icon.svelte';
	import NotFound from '$lib/components/error/NotFound.svelte';

	$: status = $page.status;
	$: message = $page.error?.message ?? 'An unexpected error occurred';

	function goHome() {
		goto('/');
	}

	function goBack() {
		history.back();
	}

	function retry() {
		location.reload();
	}
</script>

<svelte:head>
	<title>{status} - Mysa Mail</title>
</svelte:head>

<div class="min-h-screen bg-bg-secondary dark:bg-dark-surface flex items-center justify-center p-4">
	{#if status === 404}
		<!-- Special 404 handling -->
		<NotFound resourceType="page" />
	{:else}
		<!-- Generic error display -->
		<div class="max-w-md w-full text-center">
			<!-- Error code visual -->
			<div class="relative mb-8">
				<div
					class="text-9xl font-bold text-text-disabled dark:text-dark-text-disabled"
					aria-hidden="true"
				>
					{status}
				</div>
				<div class="absolute inset-0 flex items-center justify-center">
					{#if status >= 500}
						<span class="text-6xl" aria-hidden="true"><Icon name="Wrench" size={64} /></span>
					{:else if status === 401 || status === 403}
						<span class="text-6xl" aria-hidden="true"><Icon name="Lock" size={64} /></span>
					{:else if status === 429}
						<span class="text-6xl" aria-hidden="true"><Icon name="Clock" size={64} /></span>
					{:else}
						<span class="text-6xl" aria-hidden="true"><Icon name="AlertCircle" size={64} /></span>
					{/if}
				</div>
			</div>

			<!-- Title -->
			<h1 class="text-2xl font-bold text-text-primary dark:text-dark-text-primary mb-2">
				{#if status >= 500}
					Server Error
				{:else if status === 401}
					Unauthorized
				{:else if status === 403}
					Access Denied
				{:else if status === 429}
					Too Many Requests
				{:else}
					Something Went Wrong
				{/if}
			</h1>

			<!-- Message -->
			<p class="text-text-secondary dark:text-dark-text-muted mb-6">
				{#if status >= 500}
					Our servers are having a moment. Please try again in a bit.
				{:else if status === 401}
					You need to be signed in to access this page.
				{:else if status === 403}
					You don't have permission to view this content.
				{:else if status === 429}
					You've made too many requests. Please wait a moment and try again.
				{:else}
					{message}
				{/if}
			</p>

			<!-- Actions -->
			<div class="flex flex-col sm:flex-row gap-3 justify-center">
				{#if status >= 500 || status === 429}
					<Button variant="primary" on:click={retry}>
						<Icon name="RefreshCw" size={16} class="mr-1" /> Try Again
					</Button>
				{/if}

				{#if status === 401}
					<a
						href="/login"
						class="inline-flex items-center justify-center px-4 py-2 text-sm font-medium rounded-lg bg-accent-blue text-white hover:bg-accent-blue/90 transition-all min-h-[44px]"
					>
						<Icon name="LogIn" size={16} class="mr-1" /> Sign In
					</a>
				{/if}

				<Button variant="ghost" on:click={goBack}>← Go Back</Button>

				<Button variant="ghost" on:click={goHome}>
					<Icon name="Home" size={16} class="mr-1" /> Home
				</Button>
			</div>

			<!-- Technical details (development only) -->
			{#if import.meta.env.DEV && message}
				<details class="mt-8 text-left">
					<summary
						class="text-sm text-text-muted cursor-pointer hover:text-text-secondary dark:hover:text-dark-text-secondary"
					>
						Technical Details
					</summary>
					<pre
						class="mt-2 p-4 bg-bg-tertiary dark:bg-dark-surface-secondary rounded-lg text-xs text-text-secondary dark:text-dark-text-secondary overflow-auto">
Status: {status}
Message: {message}
URL: {$page.url.pathname}
					</pre>
				</details>
			{/if}
		</div>
	{/if}
</div>
