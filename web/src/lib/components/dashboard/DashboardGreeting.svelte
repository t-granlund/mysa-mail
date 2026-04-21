<script lang="ts">
	import { currentUser } from '$lib/stores';
	import Icon from '$lib/components/ui/Icon.svelte';

	export let urgentCount = 0;
	export let actionCount = 0;
	export let totalUnread = 0;

	// Get time-based greeting - warm and welcoming
	function getGreeting(): string {
		const hour = new Date().getHours();
		if (hour < 12) return 'Welcome home';
		if (hour < 17) return 'Welcome back';
		return 'Welcome home';
	}

	// Get calming subtitle based on time
	function getSubtitle(): string {
		const hour = new Date().getHours();
		if (hour < 12) return "Let's bring some peace to your inbox";
		if (hour < 17) return 'Your calm space awaits';
		return 'Time to wind down with your inbox';
	}

	// Format today's date
	function formatDate(): string {
		return new Date().toLocaleDateString('en-US', {
			weekday: 'long',
			month: 'long',
			day: 'numeric'
		});
	}

	$: greeting = getGreeting();
	$: subtitle = getSubtitle();
	$: dateStr = formatDate();
	$: firstName = $currentUser?.displayName?.split(' ')[0] ?? 'there';
</script>

<div class="mb-8">
	<div class="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
		<div>
			<h1 class="text-2xl sm:text-3xl font-bold text-text-primary">
				{greeting}, {firstName}
			</h1>
			<p class="text-sage-500 dark:text-sage-400 mt-1 font-medium">{subtitle}</p>
			<p class="text-text-muted text-sm mt-0.5">{dateStr}</p>
		</div>

		<!-- Quick Summary -->
		<div class="flex items-center gap-4 text-sm">
			{#if urgentCount > 0}
				<div class="flex items-center gap-1.5 text-accent-red">
					<Icon name="AlertTriangle" size={16} />
					<span class="font-medium">{urgentCount} urgent</span>
				</div>
			{/if}
			{#if actionCount > 0}
				<div class="flex items-center gap-1.5 text-accent-amber">
					<Icon name="Target" size={16} />
					<span class="font-medium">{actionCount} action{actionCount !== 1 ? 's' : ''}</span>
				</div>
			{/if}
			{#if totalUnread > 0}
				<div class="flex items-center gap-1.5 text-text-muted">
					<Icon name="Mail" size={16} />
					<span>{totalUnread} unread</span>
				</div>
			{/if}
			{#if urgentCount === 0 && actionCount === 0 && totalUnread === 0}
				<div class="flex items-center gap-1.5 text-sage-500">
					<Icon name="CheckCircle2" size={16} />
					<span>Breathe easy — you're all caught up</span>
				</div>
			{/if}
		</div>
	</div>
</div>
