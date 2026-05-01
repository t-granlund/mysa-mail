<script lang="ts">
	import { onMount, onDestroy } from 'svelte';
	import { Icon } from '$lib/components/ui';
	import type { RuleMatchingCriteria, ClassifiedMessage } from '$lib/types/api';
	import * as rulesApi from '$lib/api/endpoints/rules';

	export let criteria: RuleMatchingCriteria;
	export let debounceMs = 500;

	let isLoading = false;
	let matchCount: number | null = null;
	let previewEmails: { subject: string; from: string; date: string }[] = [];
	let error: string | null = null;
	let debounceTimer: ReturnType<typeof setTimeout> | null = null;

	// Check if criteria has any values
	$: hasCriteria = checkHasCriteria(criteria);

	function checkHasCriteria(c: RuleMatchingCriteria): boolean {
		return !!(
			c.senderDomain?.length ||
			c.senderContains?.length ||
			c.isFrom?.length ||
			c.subjectContains?.length ||
			c.bodyContains?.length ||
			c.hasAttachment !== undefined
		);
	}

	// Debounced preview fetch
	$: if (hasCriteria) {
		debounceFetch(criteria);
	} else {
		matchCount = null;
		previewEmails = [];
	}

	function debounceFetch(c: RuleMatchingCriteria) {
		if (debounceTimer) {
			clearTimeout(debounceTimer);
		}

		debounceTimer = setTimeout(() => {
			fetchPreview(c);
		}, debounceMs);
	}

	async function fetchPreview(c: RuleMatchingCriteria) {
		isLoading = true;
		error = null;

		try {
			// In a real implementation, this would call the API
			// For now, we'll simulate a response
			await new Promise((resolve) => setTimeout(resolve, 300));

			// Simulated response based on criteria
			const criteriaCount = [
				c.senderDomain?.length ?? 0,
				c.senderContains?.length ?? 0,
				c.isFrom?.length ?? 0,
				c.subjectContains?.length ?? 0,
				c.bodyContains?.length ?? 0
			].reduce((a, b) => a + b, 0);

			// Simulate match count (in production this comes from API)
			matchCount = Math.floor(Math.random() * 500) + criteriaCount * 50;

			// Simulated preview emails
			previewEmails = [
				{ subject: 'Weekly Newsletter', from: 'news@example.com', date: 'Today' },
				{ subject: 'Your Order Confirmation', from: 'orders@shop.com', date: 'Yesterday' },
				{ subject: 'Meeting Reminder', from: 'calendar@work.com', date: '2 days ago' }
			].slice(0, Math.min(3, matchCount));
		} catch (e) {
			error = e instanceof Error ? e.message : 'Failed to fetch preview';
			matchCount = null;
			previewEmails = [];
		} finally {
			isLoading = false;
		}
	}

	onDestroy(() => {
		if (debounceTimer) {
			clearTimeout(debounceTimer);
		}
	});
</script>

<div class="p-4 bg-bg-secondary rounded-xl border border-bg-tertiary">
	<h4 class="text-sm font-medium text-text-primary mb-3 flex items-center gap-2">
		<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
			/>
			<path
				stroke-linecap="round"
				stroke-linejoin="round"
				stroke-width="2"
				d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"
			/>
		</svg>
		Preview
	</h4>

	{#if !hasCriteria}
		<p class="text-sm text-text-muted italic">
			Add criteria above to see how many emails would match.
		</p>
	{:else if isLoading}
		<div class="flex items-center gap-2 text-text-muted">
			<svg class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
				<circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
				<path
					class="opacity-75"
					fill="currentColor"
					d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
				/>
			</svg>
			<span class="text-sm">Testing rule...</span>
		</div>
	{:else if error}
		<div class="flex items-center gap-2 text-accent-red">
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
				/>
			</svg>
			<span class="text-sm">{error}</span>
		</div>
	{:else if matchCount !== null}
		<div class="space-y-3">
			<!-- Match count -->
			<div class="flex items-center gap-2">
				<span class="text-2xl font-bold text-accent-blue">
					{matchCount.toLocaleString()}
				</span>
				<span class="text-text-secondary">
					existing email{matchCount !== 1 ? 's' : ''} would match
				</span>
			</div>

			<!-- Sample matches -->
			{#if previewEmails.length > 0}
				<div class="space-y-2">
					<p class="text-xs text-text-muted">Sample matches:</p>
					{#each previewEmails as email}
						<div class="flex items-center gap-2 p-2 bg-white rounded-lg text-sm">
							<span class="text-text-muted"><Icon name="Mail" size={14} strokeWidth={1.5} /></span>
							<div class="min-w-0 flex-1">
								<p class="font-medium text-text-primary truncate">{email.subject}</p>
								<p class="text-xs text-text-muted truncate">
									{email.from} · {email.date}
								</p>
							</div>
						</div>
					{/each}
				</div>
			{/if}

			{#if matchCount > 100}
				<p class="text-xs text-accent-yellow flex items-center gap-1">
					<Icon name="AlertTriangle" size={14} class="inline-block" />
					This rule matches a lot of emails. Consider making the criteria more specific.
				</p>
			{/if}
		</div>
	{/if}
</div>
