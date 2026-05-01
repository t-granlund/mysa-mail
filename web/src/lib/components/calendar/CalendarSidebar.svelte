<script lang="ts">
	import { onMount } from 'svelte';
	import MiniCalendar from './MiniCalendar.svelte';
	import {
		todaysEvents,
		upcomingEvents,
		calendarLoading,
		calendarError,
		loadCalendarEvents,
		selectedCalendarDate
	} from '$lib/stores/calendar';
	import { formatEventTime } from '$lib/types/calendar';
	import { isDemoMode } from '$lib/api/client';

	// Props
	export let compact = false;
	export let showMiniCalendar = true;
	export let showTodaysEvents = true;
	export let showUpcomingEvents = true;
	export let maxUpcomingEvents = 5;

	import type { CalendarEvent } from '$lib/types/calendar';

	// Demo events for when in demo mode
	const demoEvents: CalendarEvent[] = [
		{
			id: 'demo-1',
			title: 'Team Standup',
			start_time: new Date(new Date().setHours(9, 0, 0, 0)).toISOString(),
			end_time: new Date(new Date().setHours(9, 30, 0, 0)).toISOString(),
			is_all_day: false,
			location: 'Zoom'
		},
		{
			id: 'demo-2',
			title: 'Lunch with Sarah',
			start_time: new Date(new Date().setHours(12, 0, 0, 0)).toISOString(),
			end_time: new Date(new Date().setHours(13, 0, 0, 0)).toISOString(),
			is_all_day: false,
			location: 'Blue Bottle Coffee'
		},
		{
			id: 'demo-3',
			title: 'Project Review',
			start_time: new Date(new Date().setHours(14, 30, 0, 0)).toISOString(),
			end_time: new Date(new Date().setHours(15, 30, 0, 0)).toISOString(),
			is_all_day: false,
			location: 'Conference Room A'
		}
	];

	const demoUpcoming: CalendarEvent[] = [
		{
			id: 'demo-up-1',
			title: 'Design Sync',
			start_time: new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString(),
			end_time: new Date(Date.now() + 25 * 60 * 60 * 1000).toISOString(),
			is_all_day: false
		},
		{
			id: 'demo-up-2',
			title: 'Client Call',
			start_time: new Date(Date.now() + 48 * 60 * 60 * 1000).toISOString(),
			end_time: new Date(Date.now() + 49 * 60 * 60 * 1000).toISOString(),
			is_all_day: false
		}
	];

	onMount(() => {
		// Load calendar events on mount
		if (!$isDemoMode) {
			loadCalendarEvents();
		}
	});

	function handleDateSelect(date: Date) {
		selectedCalendarDate.set(date);
	}

	function formatRelativeDate(dateString: string): string {
		const date = new Date(dateString);
		const today = new Date();
		const tomorrow = new Date(today);
		tomorrow.setDate(tomorrow.getDate() + 1);

		if (date.toDateString() === today.toDateString()) {
			return 'Today';
		} else if (date.toDateString() === tomorrow.toDateString()) {
			return 'Tomorrow';
		} else {
			return date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
		}
	}

	// Use demo data if in demo mode
	$: displayTodaysEvents = $isDemoMode ? demoEvents : $todaysEvents;
	$: displayUpcomingEvents = $isDemoMode
		? demoUpcoming
		: $upcomingEvents.slice(0, maxUpcomingEvents);
</script>

<div
	class="calendar-sidebar bg-surface-elevated rounded-xl border border-border overflow-hidden"
	class:compact
>
	{#if showMiniCalendar}
		<div class="p-4 border-b border-border">
			<MiniCalendar {compact} onDateSelect={handleDateSelect} />
		</div>
	{/if}

	<div class="p-4 space-y-4">
		<!-- Today's Events -->
		{#if showTodaysEvents}
			<div class="events-section">
				<div class="flex items-center justify-between mb-3">
					<h3 class="text-sm font-semibold text-text-primary flex items-center gap-2">
						<svg
							class="w-4 h-4 text-accent-blue"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
							/>
						</svg>
						Today's Events
					</h3>
					{#if displayTodaysEvents.length > 0}
						<span
							class="text-xs font-medium text-text-tertiary bg-surface rounded-full px-2 py-0.5"
						>
							{displayTodaysEvents.length}
						</span>
					{/if}
				</div>

				{#if $calendarLoading && !$isDemoMode}
					<div class="space-y-2">
						<div class="animate-pulse flex gap-3">
							<div class="w-1 h-10 bg-surface rounded-full"></div>
							<div class="flex-1 space-y-1.5">
								<div class="h-3 bg-surface rounded w-3/4"></div>
								<div class="h-2 bg-surface rounded w-1/2"></div>
							</div>
						</div>
						<div class="animate-pulse flex gap-3">
							<div class="w-1 h-10 bg-surface rounded-full"></div>
							<div class="flex-1 space-y-1.5">
								<div class="h-3 bg-surface rounded w-3/4"></div>
								<div class="h-2 bg-surface rounded w-1/2"></div>
							</div>
						</div>
					</div>
				{:else if displayTodaysEvents.length > 0}
					<div class="space-y-2">
						{#each displayTodaysEvents as event}
							<div
								class="event-item group flex gap-3 p-2 rounded-lg hover:bg-surface transition-colors cursor-pointer"
							>
								<div
									class="w-1 h-full min-h-[40px] bg-accent-blue rounded-full flex-shrink-0"
								></div>
								<div class="flex-1 min-w-0">
									<p
										class="text-sm font-medium text-text-primary truncate group-hover:text-accent-blue transition-colors"
									>
										{event.title}
									</p>
									<p class="text-xs text-text-tertiary flex items-center gap-1 mt-0.5">
										<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												stroke-width="2"
												d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
											/>
										</svg>
										{formatEventTime(event)}
									</p>
									{#if event.location}
										<p class="text-xs text-text-tertiary flex items-center gap-1 mt-0.5">
											<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													stroke-width="2"
													d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
												/>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													stroke-width="2"
													d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
												/>
											</svg>
											<span class="truncate">{event.location}</span>
										</p>
									{/if}
								</div>
							</div>
						{/each}
					</div>
				{:else}
					<div class="text-center py-4 text-text-tertiary">
						<svg
							class="w-8 h-8 mx-auto mb-2 opacity-50"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
							/>
						</svg>
						<p class="text-sm">No events today</p>
					</div>
				{/if}

				{#if $calendarError && !$isDemoMode}
					<div class="mt-2 text-xs text-accent-red bg-accent-red/10 rounded-lg px-3 py-2">
						{$calendarError}
					</div>
				{/if}
			</div>
		{/if}

		<!-- Upcoming Events -->
		{#if showUpcomingEvents}
			<div class="events-section">
				<div class="flex items-center justify-between mb-3">
					<h3 class="text-sm font-semibold text-text-primary flex items-center gap-2">
						<svg
							class="w-4 h-4 text-accent-green"
							fill="none"
							stroke="currentColor"
							viewBox="0 0 24 24"
						>
							<path
								stroke-linecap="round"
								stroke-linejoin="round"
								stroke-width="2"
								d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
							/>
						</svg>
						Upcoming
					</h3>
				</div>

				{#if displayUpcomingEvents.length > 0}
					<div class="space-y-2">
						{#each displayUpcomingEvents as event}
							<div
								class="event-item group flex gap-3 p-2 rounded-lg hover:bg-surface transition-colors cursor-pointer"
							>
								<div class="flex-shrink-0 w-12 text-center">
									<span class="block text-xs font-medium text-text-tertiary">
										{formatRelativeDate(event.start_time)}
									</span>
								</div>
								<div
									class="flex-1 min-w-0 border-l-2 border-surface-hover pl-3 group-hover:border-accent-green transition-colors"
								>
									<p
										class="text-sm font-medium text-text-primary truncate group-hover:text-accent-green transition-colors"
									>
										{event.title}
									</p>
									<p class="text-xs text-text-tertiary mt-0.5">
										{formatEventTime(event)}
									</p>
								</div>
							</div>
						{/each}
					</div>
				{:else}
					<p class="text-sm text-text-tertiary text-center py-2">No upcoming events</p>
				{/if}
			</div>
		{/if}
	</div>

	<!-- Quick Actions -->
	<div class="p-4 border-t border-border bg-surface/50">
		<button
			class="w-full flex items-center justify-center gap-2 p-2 text-sm font-medium text-accent-blue hover:bg-accent-blue/10 rounded-lg transition-colors"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path
					stroke-linecap="round"
					stroke-linejoin="round"
					stroke-width="2"
					d="M12 6v6m0 0v6m0-6h6m-6 0H6"
				/>
			</svg>
			Add Event
		</button>
	</div>
</div>

<style>
	.calendar-sidebar {
		width: 280px;
	}

	.calendar-sidebar.compact {
		width: 240px;
	}

	@media (max-width: 1024px) {
		.calendar-sidebar,
		.calendar-sidebar.compact {
			width: 100%;
		}
	}

	.event-item {
		min-height: 44px; /* Touch-friendly minimum height */
	}
</style>
