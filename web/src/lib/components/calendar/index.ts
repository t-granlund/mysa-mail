/**
 * Calendar Components Export
 * 
 * Re-export all calendar-related components for easy imports.
 */

export { default as MiniCalendar } from './MiniCalendar.svelte';
export { default as CalendarSidebar } from './CalendarSidebar.svelte';

// Re-export types for convenience
export type { CalendarEvent, Calendar, CalendarAccount } from '$lib/types/calendar';

// Re-export store functions
export {
	calendarEvents,
	calendars,
	calendarAccounts,
	calendarLoading,
	calendarError,
	selectedCalendarDate,
	selectedCalendarAccount,
	todaysEvents,
	currentEvents,
	upcomingEvents,
	eventsForSelectedDate,
	eventsByDate,
	loadCalendarEvents,
	loadCalendars,
	loadCalendarAccounts,
	createCalendarEvent,
	updateCalendarEvent,
	deleteCalendarEvent,
	calendarStore
} from '$lib/stores/calendar';
