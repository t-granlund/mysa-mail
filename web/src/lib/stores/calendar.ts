/**
 * Calendar Store - State management for calendar events.
 */

import { writable, derived, get } from 'svelte/store';
import { browser } from '$app/environment';

// Types
export interface CalendarEvent {
	id: string;
	accountId: string;
	calendarId: string;
	title: string;
	description?: string;
	location?: string;
	start: Date;
	end: Date;
	allDay: boolean;
	recurring: boolean;
	rrule?: string;
	attendees: CalendarAttendee[];
	organizer?: string;
	status: 'confirmed' | 'tentative' | 'cancelled';
	color?: string;
}

export interface CalendarAttendee {
	email: string;
	name?: string;
	status: 'accepted' | 'declined' | 'tentative' | 'needs-action';
}

export interface Calendar {
	id: string;
	accountId: string;
	name: string;
	color: string;
	isDefault: boolean;
	isVisible: boolean;
}

export type CalendarView = 'day' | 'week' | 'month' | 'agenda';

export interface CalendarState {
	calendars: Calendar[];
	events: CalendarEvent[];
	selectedDate: Date;
	view: CalendarView;
	selectedEventId: string | null;
	isLoading: boolean;
	isLoadingEvents: boolean;
	error: string | null;
}

// Initial state
const initialState: CalendarState = {
	calendars: [],
	events: [],
	selectedDate: new Date(),
	view: 'week',
	selectedEventId: null,
	isLoading: false,
	isLoadingEvents: false,
	error: null
};

/**
 * Create the calendar store.
 */
function createCalendarStore() {
	const { subscribe, set, update } = writable<CalendarState>(initialState);

	return {
		subscribe,

		/** Set loading state */
		setLoading: (isLoading: boolean) => {
			update((state) => ({ ...state, isLoading }));
		},

		/** Set calendars */
		setCalendars: (calendars: Calendar[]) => {
			update((state) => ({ ...state, calendars, isLoading: false }));
		},

		/** Add a calendar */
		addCalendar: (calendar: Calendar) => {
			update((state) => ({
				...state,
				calendars: [...state.calendars, calendar]
			}));
		},

		/** Toggle calendar visibility */
		toggleCalendarVisibility: (calendarId: string) => {
			update((state) => ({
				...state,
				calendars: state.calendars.map((cal) =>
					cal.id === calendarId ? { ...cal, isVisible: !cal.isVisible } : cal
				)
			}));
		},

		/** Set events */
		setEvents: (events: CalendarEvent[]) => {
			update((state) => ({ ...state, events, isLoadingEvents: false }));
		},

		/** Add an event */
		addEvent: (event: CalendarEvent) => {
			update((state) => ({
				...state,
				events: [...state.events, event]
			}));
		},

		/** Update an event */
		updateEvent: (eventId: string, updates: Partial<CalendarEvent>) => {
			update((state) => ({
				...state,
				events: state.events.map((evt) =>
					evt.id === eventId ? { ...evt, ...updates } : evt
				)
			}));
		},

		/** Remove an event */
		removeEvent: (eventId: string) => {
			update((state) => ({
				...state,
				events: state.events.filter((evt) => evt.id !== eventId),
				selectedEventId:
					state.selectedEventId === eventId ? null : state.selectedEventId
			}));
		},

		/** Set selected date */
		setSelectedDate: (date: Date) => {
			update((state) => ({ ...state, selectedDate: date }));
		},

		/** Navigate to previous period */
		previous: () => {
			update((state) => {
				const date = new Date(state.selectedDate);
				switch (state.view) {
					case 'day':
						date.setDate(date.getDate() - 1);
						break;
					case 'week':
						date.setDate(date.getDate() - 7);
						break;
					case 'month':
						date.setMonth(date.getMonth() - 1);
						break;
					case 'agenda':
						date.setDate(date.getDate() - 7);
						break;
				}
				return { ...state, selectedDate: date };
			});
		},

		/** Navigate to next period */
		next: () => {
			update((state) => {
				const date = new Date(state.selectedDate);
				switch (state.view) {
					case 'day':
						date.setDate(date.getDate() + 1);
						break;
					case 'week':
						date.setDate(date.getDate() + 7);
						break;
					case 'month':
						date.setMonth(date.getMonth() + 1);
						break;
					case 'agenda':
						date.setDate(date.getDate() + 7);
						break;
				}
				return { ...state, selectedDate: date };
			});
		},

		/** Go to today */
		today: () => {
			update((state) => ({ ...state, selectedDate: new Date() }));
		},

		/** Set view type */
		setView: (view: CalendarView) => {
			update((state) => ({ ...state, view }));
		},

		/** Select an event */
		selectEvent: (eventId: string | null) => {
			update((state) => ({ ...state, selectedEventId: eventId }));
		},

		/** Set error */
		setError: (error: string | null) => {
			update((state) => ({ ...state, error, isLoading: false, isLoadingEvents: false }));
		},

		/** Reset store */
		reset: () => {
			set(initialState);
		},

		/** Get current state */
		getState: (): CalendarState => get({ subscribe })
	};
}

// Export store instance
export const calendarStore = createCalendarStore();

// Derived stores
export const calendars = derived(calendarStore, ($state) => $state.calendars);
export const visibleCalendars = derived(calendarStore, ($state) =>
	$state.calendars.filter((c) => c.isVisible)
);
export const events = derived(calendarStore, ($state) => $state.events);
export const selectedDate = derived(calendarStore, ($state) => $state.selectedDate);
export const calendarView = derived(calendarStore, ($state) => $state.view);
export const selectedEvent = derived(calendarStore, ($state) =>
	$state.events.find((e) => e.id === $state.selectedEventId) || null
);
export const calendarLoading = derived(
	calendarStore,
	($state) => $state.isLoading || $state.isLoadingEvents
);

// Get events for a specific date range
export const eventsInRange = derived(calendarStore, ($state) => {
	return (start: Date, end: Date): CalendarEvent[] => {
		return $state.events.filter((event) => {
			const eventStart = new Date(event.start);
			const eventEnd = new Date(event.end);
			return eventStart < end && eventEnd > start;
		});
	};
});

// Get events for the currently selected day
export const todaysEvents = derived(calendarStore, ($state) => {
	const today = $state.selectedDate;
	const startOfDay = new Date(today);
	startOfDay.setHours(0, 0, 0, 0);
	const endOfDay = new Date(today);
	endOfDay.setHours(23, 59, 59, 999);

	return $state.events.filter((event) => {
		const eventStart = new Date(event.start);
		const eventEnd = new Date(event.end);
		return eventStart < endOfDay && eventEnd > startOfDay;
	});
});
