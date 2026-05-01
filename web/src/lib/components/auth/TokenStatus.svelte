<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import {
		getTokenInfo,
		forceRefreshToken,
		type TokenInfo,
		type TokenStatus
	} from '$lib/auth/msal';
	import { currentUser } from '$lib/stores/auth';

	export let compact: boolean = false;

	let tokenInfo: TokenInfo = {
		status: 'unknown',
		expiresAt: null,
		expiresIn: null,
		lastRefresh: null
	};

	let isRefreshing = false;
	let refreshError: string | null = null;
	let updateInterval: ReturnType<typeof setInterval> | null = null;
	let showDetails = false;

	// Update token info periodically
	function updateTokenInfo() {
		tokenInfo = getTokenInfo();
	}

	onMount(() => {
		updateTokenInfo();
		// Update every 10 seconds to keep expiry countdown accurate
		updateInterval = setInterval(updateTokenInfo, 10000);
	});

	onDestroy(() => {
		if (updateInterval) {
			clearInterval(updateInterval);
		}
	});

	async function handleRefresh() {
		if (isRefreshing) return;

		isRefreshing = true;
		refreshError = null;

		try {
			await forceRefreshToken();
			updateTokenInfo();
		} catch (error) {
			refreshError = error instanceof Error ? error.message : 'Failed to refresh token';
			console.error('[TokenStatus] Refresh failed:', error);
		} finally {
			isRefreshing = false;
		}
	}

	function formatTimeRemaining(seconds: number | null): string {
		if (seconds === null || seconds <= 0) return 'Expired';

		if (seconds < 60) {
			return `${seconds}s`;
		} else if (seconds < 3600) {
			const mins = Math.floor(seconds / 60);
			return `${mins}m`;
		} else {
			const hours = Math.floor(seconds / 3600);
			const mins = Math.floor((seconds % 3600) / 60);
			return mins > 0 ? `${hours}h ${mins}m` : `${hours}h`;
		}
	}

	function getStatusColor(status: TokenStatus): string {
		switch (status) {
			case 'valid':
				return 'status-valid';
			case 'expiring':
				return 'status-expiring';
			case 'expired':
				return 'status-expired';
			default:
				return 'status-unknown';
		}
	}

	function getStatusLabel(status: TokenStatus): string {
		switch (status) {
			case 'valid':
				return 'Token Valid';
			case 'expiring':
				return 'Expiring Soon';
			case 'expired':
				return 'Token Expired';
			default:
				return 'Unknown';
		}
	}

	function toggleDetails() {
		showDetails = !showDetails;
	}

	function handleKeydown(event: KeyboardEvent) {
		if (event.key === 'Escape' && showDetails) {
			showDetails = false;
		}
	}
</script>

<svelte:window on:keydown={handleKeydown} />

<div class="token-status" class:compact>
	<!-- Status indicator button -->
	<button
		class="status-btn"
		on:click={toggleDetails}
		aria-expanded={showDetails}
		aria-haspopup="true"
		title="{getStatusLabel(tokenInfo.status)} - Click for details"
	>
		<!-- Status dot -->
		<span class="status-dot {getStatusColor(tokenInfo.status)}" aria-hidden="true"></span>

		{#if !compact}
			<span class="status-text">
				{#if tokenInfo.expiresIn !== null}
					{formatTimeRemaining(tokenInfo.expiresIn)}
				{:else}
					--
				{/if}
			</span>
		{/if}
	</button>

	<!-- Details dropdown -->
	{#if showDetails}
		<!-- svelte-ignore a11y-click-events-have-key-events -->
		<!-- svelte-ignore a11y-no-static-element-interactions -->
		<div class="backdrop" on:click={() => (showDetails = false)}></div>
		<div class="details-dropdown" role="dialog" aria-label="Token Status Details">
			<div class="details-header">
				<h3>Authentication Status</h3>
				<button class="close-btn" on:click={() => (showDetails = false)} aria-label="Close">
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M6 18L18 6M6 6l12 12"
						/>
					</svg>
				</button>
			</div>

			<!-- User info -->
			{#if $currentUser}
				<div class="user-info">
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"
						/>
					</svg>
					<span class="user-email">{$currentUser.email}</span>
				</div>
			{/if}

			<!-- Token status -->
			<div class="status-row">
				<span class="label">Status</span>
				<span class="value {getStatusColor(tokenInfo.status)}">
					<span class="status-dot-inline {getStatusColor(tokenInfo.status)}"></span>
					{getStatusLabel(tokenInfo.status)}
				</span>
			</div>

			<!-- Time remaining -->
			<div class="status-row">
				<span class="label">Expires In</span>
				<span class="value">
					{#if tokenInfo.expiresIn !== null}
						{formatTimeRemaining(tokenInfo.expiresIn)}
					{:else}
						Unknown
					{/if}
				</span>
			</div>

			<!-- Last refresh -->
			{#if tokenInfo.lastRefresh}
				<div class="status-row">
					<span class="label">Last Refresh</span>
					<span class="value">
						{tokenInfo.lastRefresh.toLocaleTimeString()}
					</span>
				</div>
			{/if}

			<!-- Error message -->
			{#if refreshError}
				<div class="error-msg">
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
						/>
					</svg>
					<span>{refreshError}</span>
				</div>
			{/if}

			<!-- Refresh button -->
			<button
				class="refresh-btn"
				on:click={handleRefresh}
				disabled={isRefreshing}
				aria-busy={isRefreshing}
			>
				{#if isRefreshing}
					<svg class="w-4 h-4 spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
						/>
					</svg>
					Refreshing...
				{:else}
					<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
						/>
					</svg>
					Refresh Token
				{/if}
			</button>

			<p class="hint-text">
				Tokens auto-refresh when needed. Use manual refresh if you're experiencing auth issues.
			</p>
		</div>
	{/if}
</div>

<style>
	.token-status {
		position: relative;
		display: inline-flex;
	}

	.status-btn {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		padding: 0.375rem 0.625rem;
		background: #f5f5f5;
		border: 1px solid #eeeeee;
		border-radius: 9999px;
		font-size: 0.75rem;
		font-weight: 500;
		color: #666666;
		cursor: pointer;
		transition: all 0.15s;
	}

	.status-btn:hover {
		background: #eeeeee;
		border-color: #d4d4d4;
	}

	.compact .status-btn {
		padding: 0.25rem 0.5rem;
	}

	.status-dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		flex-shrink: 0;
	}

	.status-dot-inline {
		display: inline-block;
		width: 8px;
		height: 8px;
		border-radius: 50%;
		margin-right: 0.375rem;
	}

	.status-valid {
		background: #22c55e;
		box-shadow: 0 0 6px rgba(34, 197, 94, 0.4);
	}

	.status-expiring {
		background: #f59e0b;
		box-shadow: 0 0 6px rgba(245, 158, 11, 0.4);
		animation: pulse 2s ease-in-out infinite;
	}

	.status-expired {
		background: #ef4444;
		box-shadow: 0 0 6px rgba(239, 68, 68, 0.4);
	}

	.status-unknown {
		background: #9ca3af;
	}

	@keyframes pulse {
		0%,
		100% {
			opacity: 1;
		}
		50% {
			opacity: 0.5;
		}
	}

	.status-text {
		font-variant-numeric: tabular-nums;
	}

	.backdrop {
		position: fixed;
		inset: 0;
		z-index: 40;
	}

	.details-dropdown {
		position: absolute;
		top: calc(100% + 0.5rem);
		right: 0;
		width: 280px;
		background: white;
		border: 1px solid #eeeeee;
		border-radius: 0.75rem;
		box-shadow: 0 4px 24px rgba(0, 0, 0, 0.12);
		z-index: 50;
		overflow: hidden;
	}

	.details-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.75rem 1rem;
		background: #f5f5f5;
		border-bottom: 1px solid #eeeeee;
	}

	.details-header h3 {
		margin: 0;
		font-size: 0.875rem;
		font-weight: 600;
		color: #1a1a1a;
	}

	.close-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 28px;
		height: 28px;
		padding: 0;
		background: none;
		border: none;
		border-radius: 0.375rem;
		color: #666666;
		cursor: pointer;
		transition: all 0.15s;
	}

	.close-btn:hover {
		background: #eeeeee;
		color: #1a1a1a;
	}

	.user-info {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.75rem 1rem;
		border-bottom: 1px solid #eeeeee;
		color: #666666;
	}

	.user-email {
		font-size: 0.8125rem;
		color: #1a1a1a;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}

	.status-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.5rem 1rem;
		border-bottom: 1px solid #f5f5f5;
	}

	.status-row:last-of-type {
		border-bottom: none;
	}

	.label {
		font-size: 0.75rem;
		color: #999999;
	}

	.value {
		font-size: 0.8125rem;
		font-weight: 500;
		color: #1a1a1a;
		display: flex;
		align-items: center;
	}

	.error-msg {
		display: flex;
		align-items: flex-start;
		gap: 0.5rem;
		padding: 0.75rem 1rem;
		background: #fef2f2;
		color: #dc2626;
		font-size: 0.75rem;
	}

	.refresh-btn {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		width: calc(100% - 2rem);
		margin: 0.75rem 1rem;
		padding: 0.625rem 1rem;
		background: #3b82f6;
		border: none;
		border-radius: 0.5rem;
		font-size: 0.875rem;
		font-weight: 500;
		color: white;
		cursor: pointer;
		transition: all 0.15s;
	}

	.refresh-btn:hover:not(:disabled) {
		background: #2563eb;
	}

	.refresh-btn:disabled {
		opacity: 0.6;
		cursor: not-allowed;
	}

	.spin {
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		from {
			transform: rotate(0deg);
		}
		to {
			transform: rotate(360deg);
		}
	}

	.hint-text {
		margin: 0;
		padding: 0.5rem 1rem 0.75rem;
		font-size: 0.6875rem;
		color: #999999;
		line-height: 1.4;
	}

	/* Utility classes */
	.w-4 {
		width: 1rem;
	}
	.h-4 {
		height: 1rem;
	}

	/* Dark mode */
	:global(.dark) .status-btn {
		background: #262626;
		border-color: #27272a;
		color: #a1a1aa;
	}

	:global(.dark) .status-btn:hover {
		background: #27272a;
		border-color: #3f3f46;
	}

	:global(.dark) .details-dropdown {
		background: #171717;
		border-color: #27272a;
		box-shadow: 0 4px 24px rgba(0, 0, 0, 0.4);
	}

	:global(.dark) .details-header {
		background: #0a0a0a;
		border-color: #27272a;
	}

	:global(.dark) .details-header h3 {
		color: #fafafa;
	}

	:global(.dark) .close-btn {
		color: #a1a1aa;
	}

	:global(.dark) .close-btn:hover {
		background: #27272a;
		color: #fafafa;
	}

	:global(.dark) .user-info {
		border-color: #27272a;
		color: #a1a1aa;
	}

	:global(.dark) .user-email {
		color: #fafafa;
	}

	:global(.dark) .status-row {
		border-color: #1f1f1f;
	}

	:global(.dark) .label {
		color: #71717a;
	}

	:global(.dark) .value {
		color: #fafafa;
	}

	:global(.dark) .error-msg {
		background: #450a0a;
		color: #fca5a5;
	}

	:global(.dark) .hint-text {
		color: #71717a;
	}
</style>
