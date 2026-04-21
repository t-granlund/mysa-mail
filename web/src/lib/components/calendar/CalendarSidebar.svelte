<script lang="ts">
	import { onMount } from 'svelte';
	import { calendarStore, todaysEvents, selectedDate, type CalendarEvent } from '$lib/stores/calendar';
	import { getEvents, getCalendars } from '$lib/api/endpoints/calendar';
	import MiniCalendar from './MiniCalendar.svelte';

	export let collapsed = false;

	let loading = false;

	// Format time for display
	function formatTime(date: Date): string {
		return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
	}

	// Format date for display
	function formatDate(date: Date): string {
		const today = new Date();
		const tomorrow = new Date(today);
		tomorrow.setDate(tomorrow.getDate() + 1);

		if (isSameDay(date, today)) return 'Today';
		if (isSameDay(date, tomorrow)) return 'Tomorrow';

		return date.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' });
	}

	function isSameDay(d1: Date, d2: Date): boolean {
		return (
			d1.getFullYear() === d2.getFullYear() &&
			d1.getMonth() === d2.getMonth() &&
			d1.getDate() === d2.getDate()
		);
	}

	// Get time until event
	function getTimeUntil(event: CalendarEvent): string {
		const now = new Date();
		const start = new Date(event.start);
		const diffMs = start.getTime() - now.getTime();

		if (diffMs < 0) return 'Now';

		const diffMins = Math.floor(diffMs / 60000);
		if (diffMins < 60) return `in ${diffMins}m`;

		const diffHours = Math.floor(diffMins / 60);
		if (diffHours < 24) return `in ${diffHours}h`;

		return formatDate(start);
	}

	// Load calendar data
	async function loadCalendarData() {
		loading = true;
		try {
			// Get calendars
			const calendars = await getCalendars();
			calendarStore.setCalendars(calendars);

			// Get events for this week
			const now = new Date();
			const startDate = new Date(now);
			startDate.setHours(0, 0, 0, 0);
			const endDate = new Date(now);
			endDate.setDate(endDate.getDate() + 7);
			endDate.setHours(23, 59, 59, 999);

			const events = await getEvents({ startDate, endDate });
			calendarStore.setEvents(events);
		} catch (e) {
			console.error('Failed to load calendar data:', e);
		} finally {
			loading = false;
		}
	}

	onMount(() => {
		loadCalendarData();
	});

	$: upcomingEvents = $todaysEvents
		.filter((e) => new Date(e.start) >= new Date())
		.sort((a, b) => new Date(a.start).getTime() - new Date(b.start).getTime())
		.slice(0, 5);
</script>

<aside class="calendar-sidebar" class:collapsed>
	{#if !collapsed}
		<!-- Mini Calendar -->
		<section class="sidebar-section">
			<MiniCalendar />
		</section>

		<!-- Upcoming Events -->
		<section class="sidebar-section">
			<h3 class="section-title">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
				</svg>
				{formatDate($selectedDate)}
			</h3>

			{#if loading}
				<div class="loading">
					<div class="spinner"></div>
					<span>Loading events...</span>
				</div>
			{:else if upcomingEvents.length === 0}
				<div class="empty-state">
					<svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
						<path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
					</svg>
					<p>No events today</p>
				</div>
			{:else}
				<ul class="event-list">
					{#each upcomingEvents as event (event.id)}
						<li class="event-item">
							<div
								class="event-color"
								style="background-color: {event.color || '#6a8a79'}"
							></div>
							<div class="event-content">
								<span class="event-title">{event.title}</span>
								<span class="event-time">
									{#if event.allDay}
										All day
									{:else}
										{formatTime(new Date(event.start))} - {formatTime(new Date(event.end))}
									{/if}
								</span>
								{#if event.location}
									<span class="event-location">
										<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
											<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
											<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
										</svg>
										{event.location}
									</span>
								{/if}
							</div>
							<span class="event-badge">{getTimeUntil(event)}</span>
						</li>
					{/each}
				</ul>
			{/if}
		</section>
	{:else}
		<!-- Collapsed view -->
		<button class="collapsed-calendar" on:click={() => (collapsed = false)}>
			<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
			</svg>
			{#if upcomingEvents.length > 0}
				<span class="event-count">{upcomingEvents.length}</span>
			{/if}
		</button>
	{/if}
</aside>

<style>
	.calendar-sidebar {
		width: 280px;
		background: #f9fafb;
		border-left: 1px solid #e5e7eb;
		overflow-y: auto;
		transition: width 0.2s ease;
	}

	.calendar-sidebar.collapsed {
		width: 48px;
	}

	.sidebar-section {
		padding: 1rem;
		border-bottom: 1px solid #e5e7eb;
	}

	.section-title {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		font-size: 0.875rem;
		font-weight: 600;
		color: #374151;
		margin-bottom: 0.75rem;
	}

	.loading {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		padding: 1.5rem;
		color: #6b7280;
		font-size: 0.875rem;
	}

	.spinner {
		width: 16px;
		height: 16px;
		border: 2px solid #e5e7eb;
		border-top-color: #6a8a79;
		border-radius: 50%;
		animation: spin 0.8s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.5rem;
		padding: 1.5rem;
		color: #9ca3af;
		text-align: center;
	}

	.empty-state p {
		font-size: 0.875rem;
	}

	.event-list {
		list-style: none;
		margin: 0;
		padding: 0;
		display: flex;
		flex-direction: column;
		gap: 0.5rem;
	}

	.event-item {
		display: flex;
		align-items: flex-start;
		gap: 0.5rem;
		padding: 0.5rem;
		background: white;
		border-radius: 0.5rem;
		border: 1px solid #e5e7eb;
		transition: border-color 0.15s;
	}

	.event-item:hover {
		border-color: #d1d5db;
	}

	.event-color {
		width: 4px;
		height: 100%;
		min-height: 40px;
		border-radius: 2px;
		flex-shrink: 0;
	}

	.event-content {
		flex: 1;
		min-width: 0;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	.event-title {
		font-size: 0.8125rem;
		font-weight: 500;
		color: #1f2937;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.event-time {
		font-size: 0.75rem;
		color: #6b7280;
	}

	.event-location {
		display: flex;
		align-items: center;
		gap: 0.25rem;
		font-size: 0.75rem;
		color: #9ca3af;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.event-badge {
		flex-shrink: 0;
		font-size: 0.6875rem;
		font-weight: 500;
		color: #6b7280;
		background: #f3f4f6;
		padding: 0.125rem 0.375rem;
		border-radius: 9999px;
	}

	.collapsed-calendar {
		width: 100%;
		height: 48px;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.25rem;
		background: transparent;
		border: none;
		color: #6b7280;
		cursor: pointer;
		transition: color 0.15s;
	}

	.collapsed-calendar:hover {
		color: #1f2937;
	}

	.event-count {
		font-size: 0.6875rem;
		font-weight: 600;
		color: white;
		background: #6a8a79;
		width: 16px;
		height: 16px;
		border-radius: 50%;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	/* Dark mode */
	:global(.dark) .calendar-sidebar {
		background: #111827;
		border-color: #374151;
	}

	:global(.dark) .sidebar-section {
		border-color: #374151;
	}

	:global(.dark) .section-title {
		color: #e5e7eb;
	}

	:global(.dark) .event-item {
		background: #1f2937;
		border-color: #374151;
	}

	:global(.dark) .event-item:hover {
		border-color: #4b5563;
	}

	:global(.dark) .event-title {
		color: #f3f4f6;
	}

	:global(.dark) .event-badge {
		background: #374151;
		color: #9ca3af;
	}

	:global(.dark) .collapsed-calendar {
		color: #9ca3af;
	}

	:global(.dark) .collapsed-calendar:hover {
		color: #f3f4f6;
	}
</style>
