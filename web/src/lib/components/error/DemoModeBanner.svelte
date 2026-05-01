<script lang="ts">
	import { fade, slide } from 'svelte/transition';
	import { isDemoMode, demoModeReason, tryReconnect } from '$lib/api/client';

	let isReconnecting = false;
	let dismissed = false;

	async function handleReconnect() {
		isReconnecting = true;
		const success = await tryReconnect();
		isReconnecting = false;
		if (!success) {
			// Show feedback that reconnect failed
		}
	}

	function handleDismiss() {
		dismissed = true;
	}

	// Reset dismissed state when leaving demo mode
	$: if (!$isDemoMode) dismissed = false;
</script>

{#if $isDemoMode && !dismissed}
	<div class="demo-banner" transition:slide={{ duration: 200 }} role="status" aria-live="polite">
		<div class="banner-content">
			<div class="banner-icon">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
					/>
				</svg>
			</div>
			<div class="banner-text">
				<span class="banner-title">Exploration Mode</span>
				<span class="banner-message">
					Take a peaceful tour with sample data. {$demoModeReason ||
						'Connect your account when ready.'}
				</span>
			</div>
		</div>

		<div class="banner-actions">
			<button class="reconnect-btn" on:click={handleReconnect} disabled={isReconnecting}>
				{#if isReconnecting}
					<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
						<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"
						></circle>
						<path
							class="opacity-75"
							fill="currentColor"
							d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
						></path>
					</svg>
					Connecting...
				{:else}
					Try Reconnect
				{/if}
			</button>

			<button class="dismiss-btn" on:click={handleDismiss} aria-label="Dismiss banner">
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
	</div>
{/if}

<style>
	.demo-banner {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 1rem;
		padding: 0.5rem 1rem;
		background: linear-gradient(90deg, #e3e7e4 0%, #c7d0c9 100%); /* sage-100 to sage-200 */
		border-bottom: 1px solid #a3b1a7; /* sage-300 */
		font-size: 0.875rem;
	}

	.banner-content {
		display: flex;
		align-items: center;
		gap: 0.75rem;
	}

	.banner-icon {
		color: #496459; /* sage-600 */
		flex-shrink: 0;
	}

	.banner-text {
		display: flex;
		align-items: baseline;
		gap: 0.5rem;
		flex-wrap: wrap;
	}

	.banner-title {
		font-weight: 600;
		color: #3b5148; /* sage-700 */
	}

	.banner-message {
		color: #496459; /* sage-600 */
	}

	.banner-actions {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		flex-shrink: 0;
	}

	.reconnect-btn {
		display: flex;
		align-items: center;
		gap: 0.375rem;
		padding: 0.375rem 0.75rem;
		background: #5d7d6f; /* sage-500 */
		color: white;
		border: none;
		border-radius: 0.375rem;
		font-size: 0.8125rem;
		font-weight: 500;
		cursor: pointer;
		transition: background 0.15s;
	}

	.reconnect-btn:hover:not(:disabled) {
		background: #496459; /* sage-600 */
	}

	.reconnect-btn:disabled {
		opacity: 0.7;
		cursor: not-allowed;
	}

	.dismiss-btn {
		padding: 0.375rem;
		background: none;
		border: none;
		color: #3b5148; /* sage-700 */
		cursor: pointer;
		border-radius: 0.25rem;
		transition: background 0.15s;
	}

	.dismiss-btn:hover {
		background: rgba(0, 0, 0, 0.1);
	}

	/* Dark mode */
	:global(.dark) .demo-banner {
		background: linear-gradient(90deg, #2b3833 0%, #32433c 100%); /* sage-900 to sage-800 */
		border-color: #3b5148; /* sage-700 */
	}

	:global(.dark) .banner-icon {
		color: #a3b1a7; /* sage-300 */
	}

	:global(.dark) .banner-title {
		color: #c7d0c9; /* sage-200 */
	}

	:global(.dark) .banner-message {
		color: #a3b1a7; /* sage-300 */
	}

	:global(.dark) .reconnect-btn {
		background: #7c9a8e; /* sage-400 */
		color: #151d19; /* sage-950 */
	}

	:global(.dark) .reconnect-btn:hover:not(:disabled) {
		background: #a3b1a7; /* sage-300 */
	}

	:global(.dark) .dismiss-btn {
		color: #c7d0c9; /* sage-200 */
	}

	/* Responsive */
	@media (max-width: 640px) {
		.demo-banner {
			flex-direction: column;
			align-items: flex-start;
			gap: 0.75rem;
		}

		.banner-actions {
			width: 100%;
			justify-content: space-between;
		}
	}

	/* Animation */
	.animate-spin {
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
</style>
