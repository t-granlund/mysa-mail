/**
 * Calendar Store for Mysa Mail
 *
 * Svelte store for managing calendar events and state.
 */

import { writable, derived, get } from 'svelte/store';
import { API_BASE_URL, checkDemoMode, fetchWithAuth } from '$lib/api/client';
import type { CalendarEvent, Calendar, CalendarAccount } from '$lib/types/calendar';
import { isToday, isHappeningNow, isUpcoming } from '$lib/types/calendar';

// -------------------------------------------------------------------------
// Types
// -------------------------------------------------------------------------

export interface CalendarState {
	events: CalendarEvent[];
	calendars: Calendar[];
	accounts: CalendarAccount[];
	loading: boolean;
	error: string | null;
	selectedDate: Date;
	selectedAccountId: string | null;
}

// -------------------------------------------------------------------------
// Writable Stores
// -------------------------------------------------------------------------

export const calendarEvents = writable<CalendarEvent[]>([]);
export const calendars = writable<Calendar[]>([]);
export const calendarAccounts = writable<CalendarAccount[]>([]);
export const calendarLoading = writable(false);
export const calendarError = writable<string | null>(null);
export const selectedCalendarDate = writable<Date>(new Date());
export const selectedCalendarAccount = writable<string | null>(null);

// -------------------------------------------------------------------------
// Derived Stores
// -------------------------------------------------------------------------

/**
 * Events happening today
 */
export const todaysEvents = derived(calendarEvents, ($events) =>
	$events
		.filter((e) => isToday(e.start_time))
		.sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())
);

/**
 * Events happening right now
 */
export const currentEvents = derived(calendarEvents, ($events) =>
	$events.filter((e) => isHappeningNow(e))
);

/**
 * Upcoming events (sorted by start time)
 */
export const upcomingEvents = derived(
	calendarEvents,
	($events) =>
		$events
			.filter((e) => isUpcoming(e))
			.sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime())
			.slice(0, 10) // Limit to next 10 events
);

/**
 * Events for the currently selected date
 */
export const eventsForSelectedDate = derived(
	[calendarEvents, selectedCalendarDate],
	([$events, $date]) => {
		const selected = new Date($date);
		return $events
			.filter((e) => {
				const eventDate = new Date(e.start_time);
				return (
					eventDate.getDate() === selected.getDate() &&
					eventDate.getMonth() === selected.getMonth() &&
					eventDate.getFullYear() === selected.getFullYear()
				);
			})
			.sort((a, b) => new Date(a.start_time).getTime() - new Date(b.start_time).getTime());
	}
);

/**
 * Events grouped by date (for monthly view)
 */
export const eventsByDate = derived(calendarEvents, ($events) => {
	const grouped = new Map<string, CalendarEvent[]>();

	$events.forEach((event) => {
		const date = new Date(event.start_time);
		const dateKey = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`;

		if (!grouped.has(dateKey)) {
			grouped.set(dateKey, []);
		}
		grouped.get(dateKey)!.push(event);
	});

	return grouped;
});

// -------------------------------------------------------------------------
// Store Actions
// -------------------------------------------------------------------------

/**
 * Load calendar events from the API
 */
export async function loadCalendarEvents(accountId?: string): Promise<void> {
	calendarLoading.set(true);
	calendarError.set(null);

	try {
		if (checkDemoMode()) {
			calendarEvents.set([]);
			return;
		}

		const url = accountId
			? `${API_BASE_URL}/calendar/events?account_id=${encodeURIComponent(accountId)}`
			: `${API_BASE_URL}/calendar/events`;

		const res = await fetchWithAuth(url);

		if (!res.ok) {
			throw new Error(`Failed to load calendar events: ${res.statusText}`);
		}

		const data = await res.json();
		calendarEvents.set(data.events || []);
	} catch (err) {
		const errorMessage = err instanceof Error ? err.message : 'Unknown error loading events';
		calendarError.set(errorMessage);
		console.error('Calendar load error:', err);
	} finally {
		calendarLoading.set(false);
	}
}

/**
 * Load available calendars
 */
export async function loadCalendars(accountId?: string): Promise<void> {
	try {
		if (checkDemoMode()) {
			calendars.set([]);
			return;
		}

		const url = accountId
			? `${API_BASE_URL}/calendar/calendars?account_id=${encodeURIComponent(accountId)}`
			: `${API_BASE_URL}/calendar/calendars`;

		const res = await fetchWithAuth(url);

		if (!res.ok) {
			throw new Error(`Failed to load calendars: ${res.statusText}`);
		}

		const data = await res.json();
		calendars.set(data.calendars || []);
	} catch (err) {
		console.error('Calendar load error:', err);
	}
}

/**
 * Load connected calendar accounts
 */
export async function loadCalendarAccounts(): Promise<void> {
	try {
		if (checkDemoMode()) {
			calendarAccounts.set([]);
			return;
		}

		const res = await fetchWithAuth(`${API_BASE_URL}/calendar/accounts`);

		if (!res.ok) {
			throw new Error(`Failed to load calendar accounts: ${res.statusText}`);
		}

		const data = await res.json();
		calendarAccounts.set(data.accounts || []);
	} catch (err) {
		console.error('Calendar accounts load error:', err);
	}
}

/**
 * Create a new calendar event
 */
export async function createCalendarEvent(
	eventData: Partial<CalendarEvent>
): Promise<CalendarEvent | null> {
	try {
		if (checkDemoMode()) return null;

		const res = await fetchWithAuth(`${API_BASE_URL}/calendar/events`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(eventData)
		});

		if (!res.ok) {
			throw new Error(`Failed to create event: ${res.statusText}`);
		}

		const data = await res.json();
		const newEvent = data.event as CalendarEvent;

		// Add to store
		calendarEvents.update((events) => [...events, newEvent]);

		return newEvent;
	} catch (err) {
		console.error('Create event error:', err);
		return null;
	}
}

/**
 * Update an existing calendar event
 */
export async function updateCalendarEvent(
	eventId: string,
	updates: Partial<CalendarEvent>
): Promise<CalendarEvent | null> {
	try {
		if (checkDemoMode()) return null;

		const res = await fetchWithAuth(`${API_BASE_URL}/calendar/events/${eventId}`, {
			method: 'PUT',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify(updates)
		});

		if (!res.ok) {
			throw new Error(`Failed to update event: ${res.statusText}`);
		}

		const data = await res.json();
		const updatedEvent = data.event as CalendarEvent;

		// Update in store
		calendarEvents.update((events) => events.map((e) => (e.id === eventId ? updatedEvent : e)));

		return updatedEvent;
	} catch (err) {
		console.error('Update event error:', err);
		return null;
	}
}

/**
 * Delete a calendar event
 */
export async function deleteCalendarEvent(eventId: string): Promise<boolean> {
	try {
		if (checkDemoMode()) return false;

		const res = await fetchWithAuth(`${API_BASE_URL}/calendar/events/${eventId}`, {
			method: 'DELETE'
		});

		if (!res.ok) {
			throw new Error(`Failed to delete event: ${res.statusText}`);
		}

		// Remove from store
		calendarEvents.update((events) => events.filter((e) => e.id !== eventId));

		return true;
	} catch (err) {
		console.error('Delete event error:', err);
		return false;
	}
}

/**
 * Select a specific date in the calendar
 */
export function selectDate(date: Date): void {
	selectedCalendarDate.set(date);
}

/**
 * Select a specific account to filter events
 */
export function selectAccount(accountId: string | null): void {
	selectedCalendarAccount.set(accountId);
	// Reload events with new account filter
	loadCalendarEvents(accountId || undefined);
}

/**
 * Refresh all calendar data
 */
export async function refreshCalendarData(): Promise<void> {
	await Promise.all([
		loadCalendarEvents(get(selectedCalendarAccount) || undefined),
		loadCalendars(get(selectedCalendarAccount) || undefined),
		loadCalendarAccounts()
	]);
}

// -------------------------------------------------------------------------
// Store Object (for convenience)
// -------------------------------------------------------------------------

export const calendarStore = {
	events: calendarEvents,
	calendars,
	accounts: calendarAccounts,
	loading: calendarLoading,
	error: calendarError,
	selectedDate: selectedCalendarDate,
	selectedAccount: selectedCalendarAccount,
	todaysEvents,
	currentEvents,
	upcomingEvents,
	eventsForSelectedDate,
	eventsByDate,
	loadEvents: loadCalendarEvents,
	loadCalendars,
	loadAccounts: loadCalendarAccounts,
	createEvent: createCalendarEvent,
	updateEvent: updateCalendarEvent,
	deleteEvent: deleteCalendarEvent,
	selectDate,
	selectAccount,
	refresh: refreshCalendarData
};
