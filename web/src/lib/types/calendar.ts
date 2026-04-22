/**
 * Calendar Types for Mysa Mail
 * 
 * Type definitions for calendar events and related structures.
 */

export interface CalendarEvent {
	id: string;
	title: string;
	description?: string;
	start_time: string;
	end_time: string;
	location?: string;
	is_all_day: boolean;
	/** @deprecated Use account_id */
	accountId?: string;
	account_id?: string;
	/** @deprecated Use calendar_id */
	calendarId?: string;
	calendar_id?: string;
	recurring?: boolean;
	rrule?: string;
	attendees?: Array<{ email: string; name?: string; status?: string }>;
	organizer?: string;
	status?: string;
	color?: string;
	created_at?: string;
	updated_at?: string;
}

export interface Calendar {
	id: string;
	name: string;
	color?: string;
	account_id?: string;
	/** @deprecated Use account_id */
	accountId?: string;
	is_primary?: boolean;
	is_default?: boolean;
	/** @deprecated Use is_primary */
	isDefault?: boolean;
	is_visible?: boolean;
	isVisible?: boolean;
}

export interface CalendarAccount {
	id: string;
	provider: 'google' | 'microsoft' | 'apple';
	email: string;
	name?: string;
	is_connected: boolean;
	calendars?: Calendar[];
}

export interface CalendarEventCreate {
	title: string;
	description?: string;
	start_time: string;
	end_time: string;
	location?: string;
	is_all_day?: boolean;
	calendar_id?: string;
}

export interface CalendarEventUpdate extends Partial<CalendarEventCreate> {
	id: string;
}

export interface CalendarSyncStatus {
	account_id: string;
	last_synced_at: string | null;
	is_syncing: boolean;
	error?: string;
}

/**
 * Helper function to check if a date is today
 */
export function isToday(dateString: string): boolean {
	const date = new Date(dateString);
	const today = new Date();
	return (
		date.getDate() === today.getDate() &&
		date.getMonth() === today.getMonth() &&
		date.getFullYear() === today.getFullYear()
	);
}

/**
 * Helper function to check if an event is happening now
 */
export function isHappeningNow(event: CalendarEvent): boolean {
	const now = new Date();
	const start = new Date(event.start_time);
	const end = new Date(event.end_time);
	return now >= start && now <= end;
}

/**
 * Helper function to check if an event is upcoming (in the future)
 */
export function isUpcoming(event: CalendarEvent): boolean {
	const now = new Date();
	const start = new Date(event.start_time);
	return start > now;
}

/**
 * Format event time for display
 */
export function formatEventTime(event: CalendarEvent): string {
	if (event.is_all_day) {
		return 'All day';
	}
	
	const start = new Date(event.start_time);
	const end = new Date(event.end_time);
	
	const formatTime = (date: Date) => {
		return date.toLocaleTimeString('en-US', {
			hour: 'numeric',
			minute: '2-digit',
			hour12: true
		});
	};
	
	return `${formatTime(start)} - ${formatTime(end)}`;
}

/**
 * Get duration of event in minutes
 */
export function getEventDurationMinutes(event: CalendarEvent): number {
	const start = new Date(event.start_time);
	const end = new Date(event.end_time);
	return (end.getTime() - start.getTime()) / (1000 * 60);
}
