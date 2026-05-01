<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { Icon } from '$lib/components/ui';

	const dispatch = createEventDispatcher<{
		create: void;
		createExample: { type: 'domain' | 'subject' | 'sender' };
	}>();

	const exampleRules = [
		{
			type: 'domain' as const,
			icon: 'Globe',
			title: 'Domain Rule',
			description: 'Route all emails from @company.com to a specific bucket'
		},
		{
			type: 'subject' as const,
			icon: 'FileText',
			title: 'Subject Rule',
			description: 'Catch emails with "Invoice" or "Receipt" in the subject'
		},
		{
			type: 'sender' as const,
			icon: 'User',
			title: 'Sender Rule',
			description: 'Route emails from specific senders (like your boss!)'
		}
	];
</script>

<div class="flex flex-col items-center justify-center py-16 px-6 text-center">
	<!-- Icon -->
	<div
		class="w-14 h-14 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center mb-4"
	>
		<Icon name="Sparkles" size={28} strokeWidth={1.5} class="text-sage-500" />
	</div>

	<!-- Title -->
	<h3 class="text-headline text-text-primary mb-2">Start your calm automation journey ✨</h3>

	<!-- Description -->
	<p class="text-body text-sage-600 dark:text-sage-400 max-w-sm mb-6">
		Rules gently organize your emails into the right places, so you don't have to. Let's create your
		first one.
	</p>

	<!-- Primary CTA -->
	<button
		on:click={() => dispatch('create')}
		class="px-6 py-3 bg-sage-500 text-white font-medium rounded-xl
			   hover:bg-sage-600 transition-colors shadow-soft
			   flex items-center gap-2"
	>
		<Icon name="Plus" size={20} strokeWidth={2} />
		Create Your First Rule
	</button>

	<!-- Example suggestions -->
	<div class="mt-12 w-full max-w-2xl">
		<p class="text-sm text-sage-500 mb-4">Or start with a peaceful template:</p>

		<div class="grid grid-cols-1 md:grid-cols-3 gap-4">
			{#each exampleRules as example}
				<button
					on:click={() => dispatch('createExample', { type: example.type })}
					class="group p-4 bg-white dark:bg-sage-900/30 border border-cream-300 dark:border-sage-700 rounded-xl text-left
						   hover:border-sage-400/50 hover:shadow-soft transition-all"
				>
					<span class="text-2xl block mb-2 text-sage-500"
						><Icon name={example.icon} size={28} strokeWidth={1.5} /></span
					>
					<h3
						class="font-medium text-text-primary mb-1 group-hover:text-sage-600 dark:group-hover:text-sage-400 transition-colors"
					>
						{example.title}
					</h3>
					<p class="text-sm text-sage-500">
						{example.description}
					</p>
				</button>
			{/each}
		</div>
	</div>

	<!-- Tips -->
	<div
		class="mt-12 p-4 bg-sage-50 dark:bg-sage-900/30 border border-sage-200 dark:border-sage-700 rounded-xl max-w-md"
	>
		<p class="text-sm text-sage-600 dark:text-sage-400">
			<span class="font-medium text-sage-700 dark:text-sage-300"
				><Icon name="Lightbulb" size={14} class="inline-block mr-1" /> Gentle tip:</span
			>
			Rules are processed in priority order. Higher priority rules are checked first!
		</p>
	</div>
</div>
