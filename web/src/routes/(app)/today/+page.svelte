<script lang="ts">
	import { onMount } from 'svelte';
	import {
		generateTodayPersonalBriefing,
		getTodayBriefingWithFallback
	} from '$lib/api/endpoints/personalBriefing';
	import type { BriefingPriority, PersonalBriefing } from '$lib/types/api';

	type BriefingSource = 'latest' | 'sample' | 'live';

	let briefing: PersonalBriefing | null = null;
	let source: BriefingSource = 'sample';
	let loading = true;
	let refreshing = false;
	let error: string | null = null;

	const priorityClasses: Record<BriefingPriority, string> = {
		high: 'border-accent-red/30 bg-accent-red/10 text-accent-red',
		medium: 'border-accent-amber/30 bg-accent-amber/10 text-accent-amber',
		low: 'border-accent-green/30 bg-accent-green/10 text-accent-green',
		info: 'border-accent-blue/30 bg-accent-blue/10 text-accent-blue'
	};

	onMount(() => {
		loadBriefing();
	});

	async function loadBriefing() {
		loading = true;
		error = null;
		try {
			const result = await getTodayBriefingWithFallback({ userId: 'default' });
			if (!result) {
				error = 'Could not load a persisted or sample briefing.';
				return;
			}
			briefing = result.briefing;
			source = result.source;
		} finally {
			loading = false;
		}
	}

	async function refreshSample() {
		refreshing = true;
		error = null;
		try {
			const generated = await generateTodayPersonalBriefing({
				sample: true,
				weather: false,
				news: false,
				email: false
			});
			if (!generated) {
				error = 'Refresh failed. Backend said nope, very rude.';
				return;
			}
			briefing = generated;
			source = 'sample';
		} finally {
			refreshing = false;
		}
	}

	function formatDate(value: string): string {
		return new Intl.DateTimeFormat(undefined, {
			weekday: 'long',
			month: 'long',
			day: 'numeric',
			year: 'numeric'
		}).format(new Date(`${value}T12:00:00`));
	}

	function formatDateTime(value: string): string {
		return new Intl.DateTimeFormat(undefined, {
			month: 'short',
			day: 'numeric',
			hour: 'numeric',
			minute: '2-digit'
		}).format(new Date(value));
	}

	function sourceLabel(value: BriefingSource): string {
		return {
			latest: 'Persisted run',
			sample: 'Sample fallback',
			live: 'Live generated'
		}[value];
	}

	function sectionCount(value: PersonalBriefing): number {
		return value.sections.filter((section) => section.items.length > 0).length;
	}
</script>

<svelte:head>
	<title>Today | Mysa Mail</title>
</svelte:head>

<div class="mx-auto max-w-7xl p-4 md:p-6">
	{#if loading}
		<div class="grid gap-4 lg:grid-cols-3">
			<div
				class="h-48 animate-pulse rounded-3xl bg-bg-secondary dark:bg-dark-surface-secondary lg:col-span-2"
			></div>
			<div
				class="h-48 animate-pulse rounded-3xl bg-bg-secondary dark:bg-dark-surface-secondary"
			></div>
			{#each Array(4) as _}
				<div
					class="h-40 animate-pulse rounded-2xl bg-bg-secondary dark:bg-dark-surface-secondary"
				></div>
			{/each}
		</div>
	{:else if briefing}
		<header
			class="mb-6 overflow-hidden rounded-3xl border border-bg-tertiary bg-white shadow-soft dark:border-dark-border dark:bg-dark-surface"
		>
			<div
				class="bg-gradient-to-br from-accent-blue/15 via-accent-purple/10 to-accent-green/10 p-6 md:p-8"
			>
				<div class="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
					<div>
						<div class="mb-3 flex flex-wrap items-center gap-2">
							<span
								class="rounded-full border border-accent-blue/20 bg-accent-blue/10 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-accent-blue"
							>
								{sourceLabel(source)}
							</span>
							<span
								class="rounded-full border border-bg-tertiary bg-white/70 px-3 py-1 text-xs font-medium text-text-secondary dark:border-dark-border dark:bg-dark-surface/70 dark:text-dark-text-secondary"
							>
								{briefing.slot} · {formatDate(briefing.briefing_date)}
							</span>
						</div>
						<h1
							class="text-3xl font-semibold tracking-tight text-text-primary dark:text-dark-text-primary md:text-5xl"
						>
							{briefing.title}
						</h1>
						<p class="mt-3 max-w-2xl text-text-secondary dark:text-dark-text-secondary">
							Your personal intelligence scan: schedule, inbox pressure, household logistics,
							weather, local signal, and nerd fuel in one place.
						</p>
					</div>

					<div class="grid grid-cols-3 gap-3 text-center sm:min-w-96">
						<div
							class="rounded-2xl border border-white/60 bg-white/75 p-4 shadow-soft backdrop-blur dark:border-dark-border dark:bg-dark-surface/75"
						>
							<div class="text-2xl font-semibold text-text-primary dark:text-dark-text-primary">
								{briefing.item_count}
							</div>
							<div
								class="text-xs uppercase tracking-wide text-text-muted dark:text-dark-text-muted"
							>
								Items
							</div>
						</div>
						<div
							class="rounded-2xl border border-white/60 bg-white/75 p-4 shadow-soft backdrop-blur dark:border-dark-border dark:bg-dark-surface/75"
						>
							<div class="text-2xl font-semibold text-text-primary dark:text-dark-text-primary">
								{sectionCount(briefing)}
							</div>
							<div
								class="text-xs uppercase tracking-wide text-text-muted dark:text-dark-text-muted"
							>
								Sections
							</div>
						</div>
						<div
							class="rounded-2xl border border-white/60 bg-white/75 p-4 shadow-soft backdrop-blur dark:border-dark-border dark:bg-dark-surface/75"
						>
							<div class="text-2xl font-semibold text-text-primary dark:text-dark-text-primary">
								{briefing.warnings.length}
							</div>
							<div
								class="text-xs uppercase tracking-wide text-text-muted dark:text-dark-text-muted"
							>
								Warnings
							</div>
						</div>
					</div>
				</div>

				<div class="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
					<p class="text-sm text-text-muted dark:text-dark-text-muted">
						Generated {formatDateTime(briefing.generated_at)} · {briefing.idempotency_key}
					</p>
					<button
						class="rounded-xl bg-text-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-text-primary/90 disabled:opacity-60 dark:bg-dark-text-primary dark:text-dark-bg"
						on:click={refreshSample}
						disabled={refreshing}
					>
						{refreshing ? 'Refreshing…' : 'Refresh sample'}
					</button>
				</div>
			</div>
		</header>

		{#if error}
			<div
				class="mb-6 rounded-2xl border border-accent-red/20 bg-accent-red/10 p-4 text-accent-red"
			>
				{error}
			</div>
		{/if}

		{#if briefing.warnings.length > 0}
			<section class="mb-6 rounded-2xl border border-accent-amber/20 bg-accent-amber/10 p-4">
				<h2 class="mb-2 font-semibold text-text-primary dark:text-dark-text-primary">
					Source warnings
				</h2>
				<ul class="space-y-1 text-sm text-text-secondary dark:text-dark-text-secondary">
					{#each briefing.warnings as warning}
						<li><strong>{warning.source}:</strong> {warning.message}</li>
					{/each}
				</ul>
			</section>
		{/if}

		<main class="grid gap-4 lg:grid-cols-2">
			{#each briefing.sections as section (section.id)}
				<section
					class="rounded-2xl border border-bg-tertiary bg-white p-5 shadow-soft dark:border-dark-border dark:bg-dark-surface"
				>
					<div class="mb-4 flex items-start justify-between gap-4">
						<div>
							<h2
								class="flex items-center gap-2 text-lg font-semibold text-text-primary dark:text-dark-text-primary"
							>
								<span aria-hidden="true">{section.icon}</span>
								{section.title}
							</h2>
							<p class="mt-1 text-sm text-text-muted dark:text-dark-text-muted">
								{section.items.length} item{section.items.length === 1 ? '' : 's'}
							</p>
						</div>
					</div>

					{#if section.items.length === 0}
						<p
							class="rounded-xl bg-bg-secondary p-4 text-sm text-text-muted dark:bg-dark-surface-secondary dark:text-dark-text-muted"
						>
							Nothing here. Suspiciously peaceful.
						</p>
					{:else}
						<div class="space-y-3">
							{#each section.items as item}
								<article
									class="rounded-xl border border-bg-tertiary bg-bg-primary p-4 dark:border-dark-border dark:bg-dark-surface-secondary"
								>
									<div class="mb-2 flex flex-wrap items-center gap-2">
										<span
											class={`rounded-full border px-2.5 py-1 text-xs font-semibold ${priorityClasses[item.priority]}`}
										>
											{item.priority}
										</span>
										{#if item.is_new}
											<span
												class="rounded-full bg-accent-green/10 px-2.5 py-1 text-xs font-semibold text-accent-green"
												>New</span
											>
										{/if}
									</div>
									<h3 class="font-semibold text-text-primary dark:text-dark-text-primary">
										{item.headline}
									</h3>
									{#if item.summary}
										<p class="mt-2 text-sm text-text-secondary dark:text-dark-text-secondary">
											{item.summary}
										</p>
									{/if}
									{#if item.why_it_matters}
										<p class="mt-3 text-sm text-text-muted dark:text-dark-text-muted">
											<strong>Why:</strong>
											{item.why_it_matters}
										</p>
									{/if}
									{#if item.recommended_action}
										<div
											class="mt-3 rounded-lg bg-accent-blue/10 p-3 text-sm text-text-primary dark:text-dark-text-primary"
										>
											<strong>Action:</strong>
											{item.recommended_action}
										</div>
									{/if}
								</article>
							{/each}
						</div>
					{/if}
				</section>
			{/each}
		</main>
	{:else}
		<div
			class="rounded-3xl border border-bg-tertiary bg-white p-8 text-center shadow-soft dark:border-dark-border dark:bg-dark-surface"
		>
			<h1 class="text-2xl font-semibold text-text-primary dark:text-dark-text-primary">
				No briefing found
			</h1>
			<p class="mt-2 text-text-secondary dark:text-dark-text-secondary">
				Even the robots came up empty. Impressive.
			</p>
			<button class="mt-4 rounded-xl bg-accent-blue px-4 py-2 text-white" on:click={loadBriefing}
				>Try again</button
			>
		</div>
	{/if}
</div>
