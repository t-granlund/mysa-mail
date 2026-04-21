<script lang="ts">
	import { createEventDispatcher } from 'svelte';
	import { calendarStore, selectedDate, todaysEvents } from '$lib/stores/calendar';

	export let compact = false;

	const dispatch = createEventDispatcher<{
		select: { date: Date };
	}>();

	const DAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
	const MONTHS = [
		'January', 'February', 'March', 'April', 'May', 'June',
		'July', 'August', 'September', 'October', 'November', 'December'
	];

	$: currentDate = $selectedDate;
	$: currentMonth = currentDate.getMonth();
	$: currentYear = currentDate.getFullYear();

	// Get first day of month and number of days
	$: firstDayOfMonth = new Date(currentYear, currentMonth, 1).getDay();
	$: daysInMonth = new Date(currentYear, currentMonth + 1, 0).getDate();
	$: daysInPrevMonth = new Date(currentYear, currentMonth, 0).getDate();

	// Build calendar grid
	$: calendarDays = buildCalendarDays(
		firstDayOfMonth,
		daysInMonth,
		daysInPrevMonth,
		currentYear,
		currentMonth
	);

	interface CalendarDay {
		date: Date;
		day: number;
		isCurrentMonth: boolean;
		isToday: boolean;
		isSelected: boolean;
		hasEvents: boolean;
	}

	function buildCalendarDays(
		firstDay: number,
		daysCount: number,
		prevDaysCount: number,
		year: number,
		month: number
	): CalendarDay[] {
		const days: CalendarDay[] = [];
		const today = new Date();
		today.setHours(0, 0, 0, 0);

		// Previous month days
		for (let i = firstDay - 1; i >= 0; i--) {
			const day = prevDaysCount - i;
			const date = new Date(year, month - 1, day);
			days.push({
				date,
				day,
				isCurrentMonth: false,
				isToday: date.getTime() === today.getTime(),
				isSelected: isSameDay(date, currentDate),
				hasEvents: false // TODO: Check events
			});
		}

		// Current month days
		for (let day = 1; day <= daysCount; day++) {
			const date = new Date(year, month, day);
			days.push({
				date,
				day,
				isCurrentMonth: true,
				isToday: date.getTime() === today.getTime(),
				isSelected: isSameDay(date, currentDate),
				hasEvents: false // TODO: Check events
			});
		}

		// Next month days (fill to complete 6 rows)
		const remainingDays = 42 - days.length;
		for (let day = 1; day <= remainingDays; day++) {
			const date = new Date(year, month + 1, day);
			days.push({
				date,
				day,
				isCurrentMonth: false,
				isToday: date.getTime() === today.getTime(),
				isSelected: isSameDay(date, currentDate),
				hasEvents: false
			});
		}

		return days;
	}

	function isSameDay(d1: Date, d2: Date): boolean {
		return (
			d1.getFullYear() === d2.getFullYear() &&
			d1.getMonth() === d2.getMonth() &&
			d1.getDate() === d2.getDate()
		);
	}

	function handleDayClick(day: CalendarDay) {
		calendarStore.setSelectedDate(day.date);
		dispatch('select', { date: day.date });
	}

	function previousMonth() {
		const newDate = new Date(currentYear, currentMonth - 1, 1);
		calendarStore.setSelectedDate(newDate);
	}

	function nextMonth() {
		const newDate = new Date(currentYear, currentMonth + 1, 1);
		calendarStore.setSelectedDate(newDate);
	}

	function goToToday() {
		calendarStore.today();
	}
</script>

<div class="mini-calendar" class:compact>
	<!-- Header -->
	<div class="calendar-header">
		<button
			class="nav-btn"
			on:click={previousMonth}
			aria-label="Previous month"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
			</svg>
		</button>

		<button class="month-year" on:click={goToToday}>
			{MONTHS[currentMonth]} {currentYear}
		</button>

		<button
			class="nav-btn"
			on:click={nextMonth}
			aria-label="Next month"
		>
			<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
			</svg>
		</button>
	</div>

	<!-- Day headers -->
	<div class="day-headers">
		{#each DAYS as day}
			<div class="day-header">{day}</div>
		{/each}
	</div>

	<!-- Calendar grid -->
	<div class="calendar-grid">
		{#each calendarDays as day}
			<button
				class="day-cell"
				class:other-month={!day.isCurrentMonth}
				class:today={day.isToday}
				class:selected={day.isSelected}
				class:has-events={day.hasEvents}
				on:click={() => handleDayClick(day)}
				aria-label="{MONTHS[day.date.getMonth()]} {day.day}, {day.date.getFullYear()}"
				aria-pressed={day.isSelected}
			>
				<span class="day-number">{day.day}</span>
				{#if day.hasEvents}
					<span class="event-dot" aria-hidden="true"></span>
				{/if}
			</button>
		{/each}
	</div>
</div>

<style>
	.mini-calendar {
		background: white;
		border-radius: 0.75rem;
		padding: 1rem;
		user-select: none;
	}

	.mini-calendar.compact {
		padding: 0.5rem;
	}

	.calendar-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 0.75rem;
	}

	.nav-btn {
		width: 28px;
		height: 28px;
		display: flex;
		align-items: center;
		justify-content: center;
		border-radius: 0.375rem;
		background: transparent;
		border: none;
		color: #6b7280;
		cursor: pointer;
		transition: all 0.15s;
	}

	.nav-btn:hover {
		background: #f3f4f6;
		color: #1f2937;
	}

	.month-year {
		font-size: 0.875rem;
		font-weight: 600;
		color: #1f2937;
		background: transparent;
		border: none;
		cursor: pointer;
		padding: 0.25rem 0.5rem;
		border-radius: 0.375rem;
		transition: background 0.15s;
	}

	.month-year:hover {
		background: #f3f4f6;
	}

	.day-headers {
		display: grid;
		grid-template-columns: repeat(7, 1fr);
		gap: 2px;
		margin-bottom: 0.25rem;
	}

	.day-header {
		font-size: 0.6875rem;
		font-weight: 500;
		color: #9ca3af;
		text-align: center;
		padding: 0.25rem 0;
	}

	.calendar-grid {
		display: grid;
		grid-template-columns: repeat(7, 1fr);
		gap: 2px;
	}

	.day-cell {
		aspect-ratio: 1;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		border-radius: 0.375rem;
		background: transparent;
		border: none;
		cursor: pointer;
		position: relative;
		transition: all 0.15s;
		min-width: 28px;
		min-height: 28px;
	}

	.day-cell:hover {
		background: #f3f4f6;
	}

	.day-cell.other-month {
		opacity: 0.4;
	}

	.day-cell.today {
		background: #dbeafe;
		color: #1d4ed8;
	}

	.day-cell.today:hover {
		background: #bfdbfe;
	}

	.day-cell.selected {
		background: #6a8a79;
		color: white;
	}

	.day-cell.selected:hover {
		background: #5a7a69;
	}

	.day-number {
		font-size: 0.75rem;
		font-weight: 500;
	}

	.event-dot {
		position: absolute;
		bottom: 2px;
		width: 4px;
		height: 4px;
		border-radius: 50%;
		background: #6a8a79;
	}

	.day-cell.selected .event-dot {
		background: white;
	}

	/* Dark mode */
	:global(.dark) .mini-calendar {
		background: #1f2937;
	}

	:global(.dark) .nav-btn {
		color: #9ca3af;
	}

	:global(.dark) .nav-btn:hover {
		background: #374151;
		color: #f3f4f6;
	}

	:global(.dark) .month-year {
		color: #f3f4f6;
	}

	:global(.dark) .month-year:hover {
		background: #374151;
	}

	:global(.dark) .day-header {
		color: #6b7280;
	}

	:global(.dark) .day-cell:hover {
		background: #374151;
	}

	:global(.dark) .day-cell.today {
		background: #1e3a5f;
		color: #60a5fa;
	}

	:global(.dark) .day-cell.today:hover {
		background: #1e4976;
	}

	:global(.dark) .day-number {
		color: #e5e7eb;
	}

	:global(.dark) .day-cell.other-month .day-number {
		color: #6b7280;
	}
</style>
