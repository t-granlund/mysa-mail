<script lang="ts">
	import { selectedCalendarDate, eventsByDate } from '$lib/stores/calendar';

	// Props
	export let onDateSelect: ((date: Date) => void) | undefined = undefined;
	export let compact = false;

	// Current displayed month
	let currentMonth = new Date();
	let selectedDate = new Date();

	// Subscribe to store
	selectedCalendarDate.subscribe((date) => {
		selectedDate = date;
		currentMonth = new Date(date.getFullYear(), date.getMonth(), 1);
	});

	// Days of week
	const weekDays = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

	// Generate calendar days
	$: calendarDays = generateCalendarDays(currentMonth);

	function generateCalendarDays(
		month: Date
	): Array<{ date: Date | null; hasEvents: boolean; isToday: boolean; isSelected: boolean }> {
		const year = month.getFullYear();
		const monthIndex = month.getMonth();

		// First day of month
		const firstDay = new Date(year, monthIndex, 1);
		// Last day of month
		const lastDay = new Date(year, monthIndex + 1, 0);
		// Days in previous month to show
		const startingDayOfWeek = firstDay.getDay();

		const days: Array<{
			date: Date | null;
			hasEvents: boolean;
			isToday: boolean;
			isSelected: boolean;
		}> = [];
		const today = new Date();
		const eventDates = $eventsByDate;

		// Previous month padding
		for (let i = 0; i < startingDayOfWeek; i++) {
			days.push({ date: null, hasEvents: false, isToday: false, isSelected: false });
		}

		// Days of current month
		for (let day = 1; day <= lastDay.getDate(); day++) {
			const date = new Date(year, monthIndex, day);
			const dateKey = `${year}-${String(monthIndex + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;

			days.push({
				date,
				hasEvents: eventDates.has(dateKey),
				isToday:
					today.getDate() === day &&
					today.getMonth() === monthIndex &&
					today.getFullYear() === year,
				isSelected:
					selectedDate.getDate() === day &&
					selectedDate.getMonth() === monthIndex &&
					selectedDate.getFullYear() === year
			});
		}

		return days;
	}

	function selectDate(date: Date | null) {
		if (!date) return;
		selectedCalendarDate.set(date);
		if (onDateSelect) {
			onDateSelect(date);
		}
	}

	function previousMonth() {
		currentMonth = new Date(currentMonth.getFullYear(), currentMonth.getMonth() - 1, 1);
	}

	function nextMonth() {
		currentMonth = new Date(currentMonth.getFullYear(), currentMonth.getMonth() + 1, 1);
	}

	function goToToday() {
		const today = new Date();
		selectedCalendarDate.set(today);
		currentMonth = new Date(today.getFullYear(), today.getMonth(), 1);
	}

	$: monthYearLabel = currentMonth.toLocaleDateString('en-US', {
		month: 'long',
		year: 'numeric'
	});
</script>

<div
	class="mini-calendar bg-surface rounded-xl p-4 border border-border {compact ? 'compact' : ''}"
>
	<!-- Header -->
	<div class="flex items-center justify-between mb-4">
		<button
			class="p-1.5 rounded-lg hover:bg-surface-hover transition-colors"
			on:click={previousMonth}
			aria-label="Previous month"
		>
			<svg
				class="w-4 h-4 text-text-secondary"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
			</svg>
		</button>

		<button
			class="text-sm font-medium text-text-primary hover:text-accent-blue transition-colors"
			on:click={goToToday}
		>
			{monthYearLabel}
		</button>

		<button
			class="p-1.5 rounded-lg hover:bg-surface-hover transition-colors"
			on:click={nextMonth}
			aria-label="Next month"
		>
			<svg
				class="w-4 h-4 text-text-secondary"
				fill="none"
				stroke="currentColor"
				viewBox="0 0 24 24"
			>
				<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
			</svg>
		</button>
	</div>

	<!-- Weekday headers -->
	<div class="grid grid-cols-7 gap-1 mb-2">
		{#each weekDays as day}
			<div class="text-center text-xs font-medium text-text-tertiary py-1">
				{day}
			</div>
		{/each}
	</div>

	<!-- Calendar grid -->
	<div class="grid grid-cols-7 gap-1">
		{#each calendarDays as { date, hasEvents, isToday, isSelected }}
			{#if date}
				<button
					class="aspect-square flex items-center justify-center rounded-lg text-sm relative
						{isSelected ? 'bg-accent-blue text-white' : ''}
						{isToday && !isSelected ? 'bg-accent-blue/10 text-accent-blue font-semibold' : ''}
						{!isSelected && !isToday ? 'text-text-secondary hover:bg-surface-hover' : ''}
						transition-colors"
					on:click={() => selectDate(date)}
					aria-label={date.toLocaleDateString('en-US', {
						weekday: 'long',
						month: 'long',
						day: 'numeric'
					})}
				>
					{date.getDate()}
					{#if hasEvents && !isSelected}
						<span
							class="absolute bottom-1 left-1/2 -translate-x-1/2 w-1 h-1 rounded-full bg-accent-blue"
						></span>
					{/if}
				</button>
			{:else}
				<div class="aspect-square"></div>
			{/if}
		{/each}
	</div>
</div>

<style>
	.mini-calendar {
		min-width: 240px;
	}

	.mini-calendar.compact {
		min-width: 200px;
		padding: 0.75rem;
	}

	.mini-calendar.compact :global(button) {
		padding: 0.375rem;
	}
</style>
