<script lang="ts">
	import { Button, Icon } from '$lib/components/ui';

	export let triageCount: number | undefined | null = 0;
	export let pendingSubscriptions: number | undefined | null = 0;
	export let automationsNeedReview: number | undefined | null = 0;

	// Ensure all counts are never undefined for display/comparison
	$: safeTriageCount = triageCount ?? 0;
	$: safePendingSubscriptions = pendingSubscriptions ?? 0;
	$: safeAutomationsNeedReview = automationsNeedReview ?? 0;
</script>

<div class="flex flex-wrap gap-3">
	<a href="/triage">
		<button class="triage-btn">
			<Icon name="Zap" size={16} class="inline-block mr-1" /> Start Triage
			{#if safeTriageCount > 0}
				<span class="triage-badge">
					{safeTriageCount}
				</span>
			{/if}
		</button>
	</a>

	{#if safePendingSubscriptions > 0}
		<a href="/subscriptions">
			<Button variant="secondary">
				<Icon name="Newspaper" size={16} class="inline-block mr-1" /> Review Subscriptions
				<span class="ml-1 px-1.5 py-0.5 text-xs bg-accent-amber/10 text-accent-amber rounded-full">
					{safePendingSubscriptions}
				</span>
			</Button>
		</a>
	{/if}

	{#if safeAutomationsNeedReview > 0}
		<a href="/automations">
			<Button variant="secondary">
				<Icon name="Bot" size={16} class="inline-block mr-1" /> Check Automations
				<span class="ml-1 px-1.5 py-0.5 text-xs bg-accent-blue/10 text-accent-blue rounded-full">
					{safeAutomationsNeedReview}
				</span>
			</Button>
		</a>
	{/if}

	<a href="/rules">
		<Button variant="ghost"
			><Icon name="ClipboardList" size={16} class="inline-block mr-1" /> Manage Rules</Button
		>
	</a>
</div>

<style>
	/* Triage button with Nordic Sage styling for good visibility in light mode */
	.triage-btn {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		font-weight: 500;
		border-radius: 0.5rem;
		padding: 0.5rem 1rem;
		min-height: 44px;
		font-size: 0.875rem;
		gap: 0.5rem;
		transition: all 150ms ease-out;
		background: #8fa89b; /* Nordic Sage */
		color: #1a3a32; /* Spruce Deep - good contrast on sage */
		border: none;
		cursor: pointer;
		touch-action: manipulation;
	}

	.triage-btn:hover {
		background: #7a9589; /* Slightly darker sage */
		color: #0f251e; /* Darker spruce */
	}

	.triage-btn:active {
		background: #6b8678;
	}

	.triage-btn:focus-visible {
		outline: 2px solid #1a3a32;
		outline-offset: 2px;
	}

	.triage-badge {
		margin-left: 0.25rem;
		padding: 0.125rem 0.375rem;
		font-size: 0.75rem;
		background: rgba(26, 58, 50, 0.2); /* Spruce Deep with transparency */
		color: #0f251e;
		border-radius: 9999px;
	}

	/* Dark mode adjustments */
	:global(.dark) .triage-btn {
		background: #8fa89b;
		color: #1a3a32;
	}

	:global(.dark) .triage-btn:hover {
		background: #a3b8ad; /* Lighter in dark mode */
		color: #0f251e;
	}

	:global(.dark) .triage-badge {
		background: rgba(26, 58, 50, 0.3);
		color: #0f251e;
	}
</style>
