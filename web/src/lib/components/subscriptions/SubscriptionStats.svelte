<script lang="ts">
	import { Icon } from '$lib/components/ui';

	export let totalSubscriptions: number = 0;
	export let emailsPerWeek: number = 0;
	export let potentialTimeSaved: number = 0; // in minutes

	// Format time saved in a human-readable way
	function formatTimeSaved(minutes: number): string {
		if (minutes < 60) return `${minutes} min`;
		const hours = Math.floor(minutes / 60);
		const remainingMins = minutes % 60;
		if (remainingMins === 0) return `${hours}h`;
		return `${hours}h ${remainingMins}m`;
	}

	$: timeSavedLabel = formatTimeSaved(potentialTimeSaved);
</script>

<div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
	<!-- Total Subscriptions -->
	<div
		class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
	>
		<div class="flex items-center gap-3">
			<div class="w-10 h-10 rounded-lg bg-accent-blue/10 flex items-center justify-center">
				<Icon name="Newspaper" size={24} />
			</div>
			<div>
				<p class="text-2xl font-bold text-text-primary">{totalSubscriptions}</p>
				<p class="text-sm text-text-secondary">Subscriptions Found</p>
			</div>
		</div>
	</div>

	<!-- Emails Per Week -->
	<div
		class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
	>
		<div class="flex items-center gap-3">
			<div class="w-10 h-10 rounded-lg bg-accent-amber/10 flex items-center justify-center">
				<span class="text-xl text-ink-secondary" aria-hidden="true"
					><Icon name="Mail" size={22} strokeWidth={1.5} /></span
				>
			</div>
			<div>
				<p class="text-2xl font-bold text-text-primary">{emailsPerWeek}</p>
				<p class="text-sm text-text-secondary">Emails / Week</p>
			</div>
		</div>
	</div>

	<!-- Potential Time Saved -->
	<div
		class="bg-white dark:bg-dark-surface-secondary rounded-xl border border-bg-tertiary dark:border-dark-border p-4 shadow-soft dark:shadow-dark-soft"
	>
		<div class="flex items-center gap-3">
			<div class="w-10 h-10 rounded-lg bg-accent-green/10 flex items-center justify-center">
				<span class="text-xl text-ink-secondary" aria-hidden="true"
					><Icon name="Clock" size={22} strokeWidth={1.5} /></span
				>
			</div>
			<div>
				<p class="text-2xl font-bold text-accent-green">{timeSavedLabel}</p>
				<p class="text-sm text-text-secondary">Time Saved / Month</p>
			</div>
		</div>
	</div>
</div>
