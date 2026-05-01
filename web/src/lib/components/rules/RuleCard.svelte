<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import type { Rule } from '$lib/types/api';
	import RuleTypeIcon from './RuleTypeIcon.svelte';

	export let rule: Rule;

	const dispatch = createEventDispatcher<{
		edit: Rule;
		duplicate: Rule;
		toggle: Rule;
		delete: Rule;
	}>();

	// Format match count
	$: matchCountText = formatMatchCount(rule.matchCount);
	$: lastMatchText = rule.lastMatchedAt ? formatLastMatch(rule.lastMatchedAt) : 'Never matched';

	function formatMatchCount(count: number): string {
		if (count >= 1000) {
			return `${(count / 1000).toFixed(1)}k`;
		}
		return count.toString();
	}

	function formatLastMatch(date: string): string {
		const d = new Date(date);
		const now = new Date();
		const diffMs = now.getTime() - d.getTime();
		const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

		if (diffDays === 0) return 'Today';
		if (diffDays === 1) return 'Yesterday';
		if (diffDays < 7) return `${diffDays} days ago`;
		if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
		return d.toLocaleDateString();
	}

	// Get criteria summary
	$: criteriaSummary = getCriteriaSummary(rule);

	function getCriteriaSummary(r: Rule): string {
		const parts: string[] = [];
		const c = r.matchingCriteria;

		if (c.senderDomain?.length) {
			parts.push(
				`Domain: ${c.senderDomain.slice(0, 2).join(', ')}${c.senderDomain.length > 2 ? '...' : ''}`
			);
		}
		if (c.isFrom?.length) {
			parts.push(`From: ${c.isFrom.slice(0, 2).join(', ')}${c.isFrom.length > 2 ? '...' : ''}`);
		}
		if (c.senderContains?.length) {
			parts.push(`Sender contains: ${c.senderContains.slice(0, 2).join(', ')}`);
		}
		if (c.subjectContains?.length) {
			parts.push(`Subject: "${c.subjectContains[0]}"${c.subjectContains.length > 1 ? '...' : ''}`);
		}
		if (c.bodyContains?.length) {
			parts.push(`Body: "${c.bodyContains[0]}"`);
		}
		if (c.hasAttachment !== undefined) {
			parts.push(c.hasAttachment ? 'Has attachments' : 'No attachments');
		}

		return parts.length > 0 ? parts.join(' · ') : 'No criteria defined';
	}

	// Format bucket name
	$: bucketLabel = formatBucketLabel(rule.destination.bucket);

	function formatBucketLabel(bucket: string): string {
		return bucket.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
	}

	let showActions = false;
</script>

<div
	class="group relative bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 transition-all duration-200
		   hover:shadow-soft hover:border-text-muted/30
		   {!rule.isActive ? 'opacity-60' : ''}"
	on:mouseenter={() => (showActions = true)}
	on:mouseleave={() => (showActions = false)}
	role="listitem"
>
	<!-- Header -->
	<div class="flex items-start justify-between gap-3">
		<div class="flex items-center gap-3 min-w-0">
			<RuleTypeIcon criteria={rule.matchingCriteria} size="lg" />
			<div class="min-w-0">
				<h3 class="font-semibold text-text-primary truncate">
					{rule.name}
				</h3>
				{#if rule.description}
					<p class="text-sm text-text-muted truncate">{rule.description}</p>
				{/if}
			</div>
		</div>

		<!-- Status badge -->
		<span
			class="shrink-0 px-2 py-0.5 text-xs font-medium rounded-full
				   {rule.isActive ? 'bg-accent-green/10 text-accent-green' : 'bg-text-muted/10 text-text-muted'}"
		>
			{rule.isActive ? 'Active' : 'Inactive'}
		</span>
	</div>

	<!-- Criteria summary -->
	<p class="mt-3 text-sm text-text-secondary line-clamp-2">
		{criteriaSummary}
	</p>

	<!-- Destination -->
	<div class="mt-3 flex items-center gap-2">
		<span class="text-xs text-text-muted">→</span>
		<span class="text-sm font-medium text-text-primary">
			{bucketLabel}
		</span>
		{#if rule.destination.tags?.length}
			<span class="text-text-muted">+</span>
			{#each rule.destination.tags.slice(0, 2) as tag}
				<span class="px-1.5 py-0.5 text-xs bg-accent-blue/10 text-accent-blue rounded">
					{tag.replace(/_/g, ' ')}
				</span>
			{/each}
			{#if rule.destination.tags.length > 2}
				<span class="text-xs text-text-muted">+{rule.destination.tags.length - 2}</span>
			{/if}
		{/if}
	</div>

	<!-- Stats -->
	<div class="mt-3 pt-3 border-t border-bg-tertiary flex items-center justify-between">
		<div class="flex items-center gap-4 text-sm text-text-muted">
			<span title="Total matches">
				<span class="font-medium text-text-secondary">{matchCountText}</span> matches
			</span>
			<span class="text-text-muted/50">·</span>
			<span>{lastMatchText}</span>
		</div>

		<!-- Actions -->
		<div
			class="flex items-center gap-1 transition-opacity duration-200
				   {showActions ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}"
		>
			<button
				on:click={() => dispatch('edit', rule)}
				class="p-1.5 rounded-lg text-text-muted hover:text-accent-blue hover:bg-accent-blue/10 transition-colors"
				title="Edit rule"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
					/>
				</svg>
			</button>

			<button
				on:click={() => dispatch('duplicate', rule)}
				class="p-1.5 rounded-lg text-text-muted hover:text-accent-blue hover:bg-accent-blue/10 transition-colors"
				title="Duplicate rule"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
					/>
				</svg>
			</button>

			<button
				on:click={() => dispatch('toggle', rule)}
				class="p-1.5 rounded-lg transition-colors
					   {rule.isActive
					? 'text-text-muted hover:text-accent-yellow hover:bg-accent-yellow/10'
					: 'text-accent-green hover:bg-accent-green/10'}"
				title={rule.isActive ? 'Deactivate rule' : 'Activate rule'}
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					{#if rule.isActive}
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M10 9v6m4-6v6m7-3a9 9 0 11-18 0 9 9 0 0118 0z"
						/>
					{:else}
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
						/>
						<path
							stroke-linecap="round"
							stroke-linejoin="round"
							stroke-width="2"
							d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
						/>
					{/if}
				</svg>
			</button>

			<button
				on:click={() => dispatch('delete', rule)}
				class="p-1.5 rounded-lg text-text-muted hover:text-accent-red hover:bg-accent-red/10 transition-colors"
				title="Delete rule"
			>
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
					/>
				</svg>
			</button>
		</div>
	</div>
</div>
