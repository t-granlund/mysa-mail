<script lang="ts">
	import { onMount } from 'svelte';
	import { fade, fly, scale } from 'svelte/transition';
	import { elasticOut } from 'svelte/easing';
	import { Icon } from '$lib/components/ui';

	export let stats = {
		accepted: 0,
		reclassified: 0,
		deferred: 0
	};

	let mounted = false;

	onMount(() => {
		mounted = true;
	});

	// Quick links
	const quickLinks = [
		{ href: '/', icon: 'Home', label: 'Dashboard', desc: 'Back to overview' },
		{ href: '/rules', icon: 'Settings', label: 'Rules', desc: 'Manage classification rules' },
		{ href: '/inbox', icon: 'Inbox', label: 'Inbox', desc: 'Browse all emails' }
	];
</script>

<div class="flex flex-col items-center justify-center h-full py-16 px-6">
	{#if mounted}
		<!-- Success icon -->
		<div
			class="w-14 h-14 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center mb-4"
			in:scale={{ delay: 100, duration: 500, easing: elasticOut }}
		>
			<Icon name="Sparkles" size={28} strokeWidth={1.5} class="text-sage-500" />
		</div>

		<!-- Title -->
		<h3
			class="text-headline text-text-primary mb-2"
			in:fly={{ y: 20, delay: 200, duration: 400 }}
		>
			Breathe easy — you're all caught up ✨
		</h3>

		<!-- Subtitle -->
		<p
			class="text-body text-sage-600 dark:text-sage-400 text-center max-w-sm mb-8"
			in:fly={{ y: 20, delay: 300, duration: 400 }}
		>
			Your inbox is at peace. Take a moment to enjoy this calm!
		</p>

		<!-- Stats summary -->
		{#if stats.accepted + stats.reclassified + stats.deferred > 0}
			<div
				class="flex items-center gap-6 mb-8 p-4 bg-cream-100 dark:bg-sage-900/50 rounded-xl border border-cream-300 dark:border-sage-700"
				in:fly={{ y: 20, delay: 400, duration: 400 }}
			>
				<div class="text-center">
					<p class="text-2xl font-bold text-sage-600 dark:text-sage-400">{stats.accepted}</p>
					<p class="text-xs text-sage-500">Organized</p>
				</div>
				<div class="w-px h-10 bg-cream-300 dark:bg-sage-700"></div>
				<div class="text-center">
					<p class="text-2xl font-bold text-sage-600 dark:text-sage-400">{stats.reclassified}</p>
					<p class="text-xs text-sage-500">Redirected</p>
				</div>
				<div class="w-px h-10 bg-cream-300 dark:bg-sage-700"></div>
				<div class="text-center">
					<p class="text-2xl font-bold text-coral-500">{stats.deferred}</p>
					<p class="text-xs text-sage-500">For Later</p>
				</div>
			</div>
		{/if}

		<!-- Quick links -->
		<div
			class="grid grid-cols-3 gap-4"
			in:fly={{ y: 20, delay: 500, duration: 400 }}
		>
			{#each quickLinks as link}
				<a
					href={link.href}
					class="flex flex-col items-center gap-2 p-4 bg-white dark:bg-sage-900/30 hover:bg-cream-100 dark:hover:bg-sage-800 rounded-xl border border-cream-300 dark:border-sage-700 hover:border-sage-400/50 transition-all group"
				>
					<span class="text-2xl group-hover:scale-110 transition-transform text-sage-500">
						<Icon name={link.icon} size={28} strokeWidth={1.5} />
					</span>
					<span class="font-medium text-text-primary">{link.label}</span>
					<span class="text-xs text-sage-500 text-center">{link.desc}</span>
				</a>
			{/each}
		</div>

		<!-- Time-based message -->
		<p
			class="text-sm text-sage-500 mt-8"
			in:fade={{ delay: 700, duration: 300 }}
		>
			🌿 New items will gently appear here when they need your attention.
		</p>
	{/if}
</div>
