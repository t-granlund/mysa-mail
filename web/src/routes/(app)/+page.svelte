<script lang="ts">
	import { onMount } from 'svelte';
	import {
		briefStore,
		dailyBrief,
		urgentMessages,
		actionRequiredMessages,
		waitingOnMessages,
		bucketSummaries,
		totalUnread,
		briefLoading,
		briefError,
		triageStore,
		triageQueueLength,
		isAuthenticated
	} from '$lib/stores';
	import { isDemoMode } from '$lib/api/client';
	import {
		demoUrgentMessages,
		demoActionMessages,
		demoWaitingMessages,
		demoBucketSummaries,
		demoTotalUnread,
		demoTriageQueueCount
	} from '$lib/api/demoData';
	import {
		DashboardGreeting,
		StatsCard,
		QuickActions,
		UrgentWidget,
		ActionWidget,
		WaitingOnWidget,
		BucketSummaryWidget
	} from '$lib/components/dashboard';

	import { SkeletonDashboard } from '$lib/components/shared';
	import { CalendarSidebar, calendarStore } from '$lib/components/calendar';

	import { prefetchLinks } from '$lib/utils/prefetch';
	import { loadCalendarEvents } from '$lib/stores/calendar';

	// Load data on mount
	onMount(() => {
		briefStore.load();
		triageStore.load();
		// Load calendar events
		loadCalendarEvents();
	});

	// -------------------------------------------------------------------------
	// Data Selection Logic
	// -------------------------------------------------------------------------
	// When authenticated: show REAL data (even if empty)
	// When in demo mode (not authenticated): show demo data
	// -------------------------------------------------------------------------

	// Determine if we should use demo data
	// Demo mode is active when: not authenticated OR explicit demo mode flag is set
	$: shouldUseDemoData = $isDemoMode || !$isAuthenticated;

	// The brief store currently exposes counts for real data; widgets render
	// message lists, so real mode falls back to empty lists until that endpoint
	// grows list payloads. Counts are kept separately below.
	$: urgent = shouldUseDemoData ? demoUrgentMessages : [];

	// Action required messages
	$: action = shouldUseDemoData ? demoActionMessages : [];

	// Waiting on messages
	$: waiting = shouldUseDemoData ? demoWaitingMessages : [];

	// Bucket summaries
	$: buckets = shouldUseDemoData ? demoBucketSummaries : $bucketSummaries;

	// Total unread count
	$: unread = shouldUseDemoData ? demoTotalUnread : $totalUnread;

	// Triage queue count (with fallback to prevent "undefined")
	$: triageCount = shouldUseDemoData
		? (demoTriageQueueCount.count ?? 0)
		: ($triageQueueLength ?? 0);
	$: urgentCount = shouldUseDemoData ? urgent.length : ($urgentMessages ?? 0);
	$: actionCount = shouldUseDemoData ? action.length : ($actionRequiredMessages ?? 0);
</script>

<svelte:head>
	<title>Dashboard | Mysa Mail</title>
</svelte:head>

<div class="p-4 md:p-6 max-w-7xl mx-auto" use:prefetchLinks>
	{#if $briefLoading && !$dailyBrief}
		<!-- Show skeleton while initially loading -->
		<SkeletonDashboard />
	{:else}
		<!-- Greeting -->
		<DashboardGreeting {urgentCount} {actionCount} totalUnread={unread} />

		<!-- Quick Actions -->
		<div class="mb-6 md:mb-8">
			<QuickActions
				{triageCount}
				pendingSubscriptions={shouldUseDemoData ? 18 : 0}
				automationsNeedReview={shouldUseDemoData ? 5 : 0}
			/>
		</div>

		<!-- Stats Row -->
		<div class="grid grid-cols-2 lg:grid-cols-4 gap-3 md:gap-4 mb-6 md:mb-8">
			<StatsCard title="Unread" value={unread} icon="Mail" href="/inbox?filter=unread" />
			<StatsCard title="Triage Queue" value={triageCount} icon="Zap" href="/triage" />
			<StatsCard
				title="Triaged Today"
				value={shouldUseDemoData ? 47 : ($dailyBrief?.totalProcessedToday ?? 0)}
				icon="CheckCircle"
				trend={shouldUseDemoData ? 'up' : undefined}
				trendValue={shouldUseDemoData ? '+15% from yesterday' : undefined}
			/>
			<StatsCard
				title="Active Rules"
				value={shouldUseDemoData ? 12 : 0}
				icon="ClipboardList"
				href="/rules"
			/>
		</div>

		<!-- Main Grid -->
		<div class="grid grid-cols-1 lg:grid-cols-4 gap-4 md:gap-6">
			<!-- Left Column: Dashboard Widgets -->
			<div class="lg:col-span-3 space-y-4 md:space-y-6">
				<div class="grid grid-cols-1 md:grid-cols-2 gap-4 md:gap-6">
					<!-- Urgent & Action Widgets -->
					<div class="md:col-span-2 lg:col-span-1 space-y-4 md:space-y-6">
						<UrgentWidget messages={urgent} />
						<ActionWidget messages={action} />
					</div>
					<!-- Buckets & Waiting -->
					<div class="md:col-span-2 lg:col-span-1 space-y-4 md:space-y-6">
						<BucketSummaryWidget summaries={buckets} />
						<WaitingOnWidget messages={waiting} />
					</div>
				</div>
			</div>

			<!-- Right Column: Calendar Sidebar -->
			<div class="lg:col-span-1">
				<div class="sticky top-4">
					<CalendarSidebar />
				</div>
			</div>
		</div>

		<!-- Loading/Error States -->
		{#if $briefLoading && $dailyBrief}
			<!-- Background refresh indicator -->
			<div
				class="fixed bottom-20 right-6 bg-white rounded-lg shadow-medium px-4 py-2 flex items-center gap-2"
			>
				<svg class="animate-spin h-4 w-4 text-accent-blue" fill="none" viewBox="0 0 24 24">
					<circle
						class="opacity-25"
						cx="12"
						cy="12"
						r="10"
						stroke="currentColor"
						stroke-width="4"
					/>
					<path
						class="opacity-75"
						fill="currentColor"
						d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
					/>
				</svg>
				<span class="text-sm text-text-secondary">Refreshing...</span>
			</div>
		{/if}

		{#if $briefError}
			<div
				class="fixed bottom-20 right-6 bg-accent-red/10 border border-accent-red/20 rounded-lg px-4 py-2 text-accent-red text-sm"
			>
				{$briefError}
			</div>
		{/if}
	{/if}
</div>
