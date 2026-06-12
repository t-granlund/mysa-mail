<script lang="ts">
	import type { StorageBucket } from '$lib/types/api';
	import { Icon } from '$lib/components/ui';

	export let bucket: StorageBucket;

	// Empty state messaging per bucket type
	const emptyStates: Record<
		StorageBucket,
		{ icon: string; title: string; message: string; showTriageLink: boolean }
	> = {
		work_primary: {
			icon: 'Building2',
			title: 'A peaceful space for Work Primary',
			message: "When Work Primary emails arrive, they'll find their home here.",
			showTriageLink: true
		},
		work_brand_a: {
			icon: 'Store',
			title: 'Work Brand A has a cozy spot',
			message: 'Puppy business emails will settle in here when they arrive.',
			showTriageLink: true
		},
		work_brand_b: {
			icon: 'Eye',
			title: 'Lash Lounge awaits',
			message: 'Franchise communications will gently land here.',
			showTriageLink: true
		},
		work_brand_c: {
			icon: 'Scissors',
			title: 'Work Brand C is ready and waiting',
			message: 'Barbershop updates will find their way here.',
			showTriageLink: true
		},
		subscriptions_review: {
			icon: 'Newspaper',
			title: 'Breathe easy — all reviewed ✨',
			message: 'New newsletters will gently appear here when they need attention.',
			showTriageLink: false
		},
		subscriptions_kept: {
			icon: 'Newspaper',
			title: 'Your keepers live here',
			message: 'Newsletters you choose to keep will be safely stored here.',
			showTriageLink: false
		},
		automations_low_priority: {
			icon: 'Bot',
			title: 'Quiet automations zone',
			message: 'Lower-priority automated emails will rest peacefully here.',
			showTriageLink: true
		},
		automations_needs_review: {
			icon: 'Bot',
			title: 'Automation review — all clear',
			message: 'Automated emails needing attention will gently appear here.',
			showTriageLink: true
		},
		receipts_invoices: {
			icon: 'Receipt',
			title: 'Receipts neatly organized',
			message: 'Purchase confirmations and invoices will be filed here for safekeeping.',
			showTriageLink: false
		},
		reference: {
			icon: 'BookOpen',
			title: 'Your reference library',
			message: 'Important emails you save will be preserved here.',
			showTriageLink: false
		},
		archive: {
			icon: 'Package',
			title: 'Archive is peacefully empty',
			message: "Archived emails will rest here when you're done with them.",
			showTriageLink: false
		}
	};

	$: state = emptyStates[bucket] || {
		icon: 'Mail',
		title: 'No emails here',
		message: 'This bucket is empty.',
		showTriageLink: true
	};
</script>

<div class="flex flex-col items-center justify-center py-16 px-6 text-center">
	<!-- Icon -->
	<div
		class="w-14 h-14 rounded-full bg-sage-100 dark:bg-sage-900 flex items-center justify-center mb-4"
	>
		<Icon name={state.icon} size={28} strokeWidth={1.5} class="text-sage-500" />
	</div>

	<!-- Title -->
	<h3 class="text-headline text-text-primary mb-2">
		{state.title}
	</h3>

	<!-- Message -->
	<p class="text-body text-sage-600 dark:text-sage-400 max-w-sm mb-6">
		{state.message}
	</p>

	<!-- Triage link -->
	{#if state.showTriageLink}
		<a
			href="/triage"
			class="inline-flex items-center gap-2 px-4 py-2 bg-sage-500 text-white rounded-lg hover:bg-sage-600 transition-colors"
		>
			<Icon name="Sparkles" size={16} class="inline-block" />
			<span>Check Needs Attention</span>
		</a>
		<p class="text-sm text-sage-500 mt-2">🌿 Items may be gently waiting for your review</p>
	{/if}
</div>
