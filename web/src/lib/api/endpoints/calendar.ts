// Calendar API endpoints
import { api } from '../client';
import type { CalendarEvent, Calendar } from '$lib/types/calendar';

export interface GetEventsParams {
	calendarId?: string;
	accountId?: string;
	startDate: Date;
	endDate: Date;
}

export interface CreateEventRequest {
	calendarId: string;
	title: string;
	description?: string;
	location?: string;
	start: Date;
	end: Date;
	allDay?: boolean;
	attendees?: Array<{ email: string; name?: string }>;
	recurrence?: string;
}

export interface UpdateEventRequest {
	title?: string;
	description?: string;
	location?: string;
	start?: Date;
	end?: Date;
	allDay?: boolean;
	attendees?: Array<{ email: string; name?: string }>;
}

// Transform API response to CalendarEvent
function transformEvent(data: any, accountId: string): CalendarEvent {
	return {
		id: data.id,
		accountId,
		calendarId: data.calendar_id || data.calendarId,
		title: data.subject || data.title || data.summary,
		description: data.body?.content || data.description,
		location: data.location?.displayName || data.location,
		start_time: new Date(data.start?.dateTime || data.start).toISOString(),
		end_time: new Date(data.end?.dateTime || data.end).toISOString(),
		is_all_day: data.isAllDay || data.all_day || false,
		recurring: !!data.recurrence || !!data.rrule,
		rrule: data.recurrence?.pattern || data.rrule,
		attendees: (data.attendees || []).map((a: any) => ({
			email: a.emailAddress?.address || a.email,
			name: a.emailAddress?.name || a.name,
			status: a.status?.response || a.status || 'needs-action'
		})),
		organizer: data.organizer?.emailAddress?.address || data.organizer_email,
		status: data.showAs === 'free' ? 'tentative' : 'confirmed',
		color: data.color
	};
}

// Transform API response to Calendar
function transformCalendar(data: any, accountId: string): Calendar {
	return {
		id: data.id,
		accountId,
		name: data.name,
		color: data.color || data.hexColor || '#0078d4',
		isDefault: data.isDefaultCalendar || data.is_default || false,
		isVisible: true
	};
}

/**
 * Get all calendars for an account
 */
export async function getCalendars(accountId?: string): Promise<Calendar[]> {
	const params = accountId ? `?account_id=${accountId}` : '';
	const response = await api.get<any[]>(`/calendar/calendars${params}`);
	if (!response) return [];
	return response.map((cal) => transformCalendar(cal, accountId || 'default'));
}

/**
 * Get events within a date range
 */
export async function getEvents(params: GetEventsParams): Promise<CalendarEvent[]> {
	const queryParams = new URLSearchParams({
		start_date: params.startDate.toISOString(),
		end_date: params.endDate.toISOString()
	});
	if (params.calendarId) queryParams.set('calendar_id', params.calendarId);
	if (params.accountId) queryParams.set('account_id', params.accountId);

	const response = await api.get<any[]>(`/calendar/events?${queryParams}`);
	if (!response) return [];
	return response.map((evt) => transformEvent(evt, params.accountId || 'default'));
}

/**
 * Get a single event
 */
export async function getEvent(
	eventId: string,
	calendarId?: string
): Promise<CalendarEvent | null> {
	const params = calendarId ? `?calendar_id=${calendarId}` : '';
	const response = await api.get<any>(`/calendar/events/${eventId}${params}`);
	if (!response) return null;
	return transformEvent(response, 'default');
}

/**
 * Create a new event
 */
export async function createEvent(request: CreateEventRequest): Promise<CalendarEvent | null> {
	const response = await api.post<any>('/calendar/events', {
		calendar_id: request.calendarId,
		subject: request.title,
		body: request.description ? { content: request.description, contentType: 'text' } : undefined,
		location: request.location ? { displayName: request.location } : undefined,
		start: {
			dateTime: request.start.toISOString(),
			timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone
		},
		end: {
			dateTime: request.end.toISOString(),
			timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone
		},
		isAllDay: request.allDay,
		attendees: request.attendees?.map((a) => ({
			emailAddress: { address: a.email, name: a.name },
			type: 'required'
		}))
	});
	if (!response) return null;
	return transformEvent(response, 'default');
}

/**
 * Update an event
 */
export async function updateEvent(
	eventId: string,
	request: UpdateEventRequest,
	calendarId?: string
): Promise<CalendarEvent | null> {
	const body: any = {};
	if (request.title) body.subject = request.title;
	if (request.description) body.body = { content: request.description, contentType: 'text' };
	if (request.location) body.location = { displayName: request.location };
	if (request.start) {
		body.start = {
			dateTime: request.start.toISOString(),
			timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone
		};
	}
	if (request.end) {
		body.end = {
			dateTime: request.end.toISOString(),
			timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone
		};
	}
	if (request.allDay !== undefined) body.isAllDay = request.allDay;
	if (request.attendees) {
		body.attendees = request.attendees.map((a) => ({
			emailAddress: { address: a.email, name: a.name },
			type: 'required'
		}));
	}

	const params = calendarId ? `?calendar_id=${calendarId}` : '';
	const response = await api.patch<any>(`/calendar/events/${eventId}${params}`, body);
	if (!response) return null;
	return transformEvent(response, 'default');
}

/**
 * Delete an event
 */
export async function deleteEvent(eventId: string, calendarId?: string): Promise<boolean> {
	const params = calendarId ? `?calendar_id=${calendarId}` : '';
	const response = await api.delete<any>(`/calendar/events/${eventId}${params}`);
	return response !== undefined;
}

/**
 * Accept a meeting invitation
 */
export async function acceptEvent(eventId: string, message?: string): Promise<boolean> {
	const response = await api.post<any>(`/calendar/events/${eventId}/accept`, {
		comment: message
	});
	return response !== undefined;
}

/**
 * Decline a meeting invitation
 */
export async function declineEvent(eventId: string, message?: string): Promise<boolean> {
	const response = await api.post<any>(`/calendar/events/${eventId}/decline`, {
		comment: message
	});
	return response !== undefined;
}

/**
 * Tentatively accept a meeting invitation
 */
export async function tentativeEvent(eventId: string, message?: string): Promise<boolean> {
	const response = await api.post<any>(`/calendar/events/${eventId}/tentative`, {
		comment: message
	});
	return response !== undefined;
}
