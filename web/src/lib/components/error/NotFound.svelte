<!--
  NotFound.svelte - 404 / Resource not found display
  Shows helpful suggestions and navigation options
-->
<script lang="ts">
	import { Icon } from '$lib/components/ui';

	/** Type of resource that wasn't found */
	export let resourceType: 'message' | 'rule' | 'subscription' | 'group' | 'page' | 'generic' = 'generic';

	/** The ID or identifier that was requested */
	export let resourceId: string | undefined = undefined;

	/** Custom title */
	export let title: string | undefined = undefined;

	/** Custom message */
	export let message: string | undefined = undefined;

	/** Show back to home link */
	export let showHomeLink: boolean = true;

	/** Custom back link */
	export let backLink: string | undefined = undefined;

	/** Custom back link text */
	export let backLinkText: string | undefined = undefined;

	// Default titles based on resource type (calming, non-alarming)
	const defaultTitles: Record<typeof resourceType, string> = {
		message: 'This message has wandered off',
		rule: 'This rule seems to have moved',
		subscription: 'Subscription not here',
		group: 'This conversation has moved on',
		page: "Let's find your way",
		generic: 'Hmm, not finding that'
	};

	// Default messages based on resource type (reassuring)
	const defaultMessages: Record<typeof resourceType, string> = {
		message: "No worries — this message may have been moved or removed. Let's find another way.",
		rule: "This rule may have been updated or removed. You can always create a new one.",
		subscription: "This subscription seems to have changed. Let's check your current ones.",
		group: "This conversation may have been archived. Your other conversations are waiting.",
		page: "This page isn't here, but there's plenty more to explore.",
		generic: "Don't worry — let's help you find what you need."
	};

	// Default back links based on resource type
	const defaultBackLinks: Record<typeof resourceType, { href: string; text: string }> = {
		message: { href: '/buckets', text: 'Back to Buckets' },
		rule: { href: '/rules', text: 'Back to Rules' },
		subscription: { href: '/subscriptions', text: 'Back to Subscriptions' },
		group: { href: '/groups', text: 'Back to Groups' },
		page: { href: '/', text: 'Go Home' },
		generic: { href: '/', text: 'Go Home' }
	};

	// Suggestions based on resource type
	const suggestions: Record<typeof resourceType, string[]> = {
		message: [
			'Check if the message was recently deleted',
			'Search for similar messages',
			'Browse your inbox for recent emails'
		],
		rule: [
			'View all your active rules',
			'Create a new rule',
			'Check the automation settings'
		],
		subscription: [
			'View all your subscriptions',
			"Check if you've already unsubscribed",
			'Manage newsletter preferences'
		],
		group: [
			'View all conversations',
			'Check your archived items',
			'Search for the conversation'
		],
		page: [
			'Check the URL for typos',
			'Use the search feature',
			'Navigate using the sidebar'
		],
		generic: [
			'Return to the home page',
			'Try searching for what you need',
			'Contact support if this keeps happening'
		]
	};

	$: displayTitle = title ?? defaultTitles[resourceType];
	$: displayMessage = message ?? defaultMessages[resourceType];
	$: back = backLink ? { href: backLink, text: backLinkText ?? 'Go Back' } : defaultBackLinks[resourceType];
	$: displaySuggestions = suggestions[resourceType];
</script>

<div
	class="flex flex-col items-center justify-center text-center p-8 min-h-[400px]"
	role="main"
	aria-labelledby="not-found-title"
>
	<!-- 404 Visual -->
	<div class="relative mb-6">
		<div class="w-20 h-20 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center mb-4" aria-hidden="true">
			<Icon name="Map" size={40} strokeWidth={1.5} class="text-sage-500" />
		</div>
	</div>

	<!-- Title -->
	<h1
		id="not-found-title"
		class="text-2xl font-bold text-text-primary dark:text-dark-text-primary mb-2"
	>
		{displayTitle}
	</h1>

	<!-- Message -->
	<p class="text-sage-600 dark:text-sage-400 mb-6 max-w-md">
		{displayMessage}
	</p>

	<!-- Resource ID if provided -->
	{#if resourceId}
		<p class="text-sm text-text-muted mb-6">
			Requested: <code class="font-mono bg-bg-tertiary dark:bg-dark-surface-secondary px-2 py-1 rounded">{resourceId}</code>
		</p>
	{/if}

	<!-- Actions -->
	<div class="flex gap-3 mb-8">
		<a
			href={back.href}
			class="inline-flex items-center justify-center px-4 py-2 text-sm font-medium rounded-lg bg-sage-500 text-white hover:bg-sage-600 transition-all min-h-[44px]"
		>
			← {back.text}
		</a>
		
		{#if showHomeLink && back.href !== '/'}
			<a
				href="/"
				class="inline-flex items-center justify-center px-4 py-2 text-sm font-medium rounded-lg bg-transparent text-sage-600 dark:text-sage-400 hover:bg-cream-100 dark:hover:bg-sage-800 transition-all min-h-[44px]"
			>
				<Icon name="Home" size={16} class="inline-block mr-1" /> Home
			</a>
		{/if}
	</div>

	<!-- Suggestions -->
	<div class="border-t border-cream-300 dark:border-sage-700 pt-6 w-full max-w-md">
		<h2 class="text-sm font-medium text-sage-700 dark:text-sage-300 mb-3">
			<Icon name="Lightbulb" size={16} class="inline-block mr-1" /> Gentle suggestions
		</h2>
		<ul class="text-sm text-sage-600 dark:text-sage-400 space-y-2">
			{#each displaySuggestions as suggestion}
				<li class="flex items-start gap-2">
					<span class="text-sage-400">•</span>
					<span>{suggestion}</span>
				</li>
			{/each}
		</ul>
	</div>
</div>
