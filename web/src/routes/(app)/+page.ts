// Dashboard Load Function
import type { PageLoad } from './$types';
import { loadCalendarEvents } from '$lib/stores/calendar';

export const load: PageLoad = async ({ parent }) => {
	// Wait for parent layout to load (auth check)
	await parent();

	// Load calendar events on page load
	// Using try-catch since this may fail during SSR
	try {
		await loadCalendarEvents();
	} catch (error) {
		// Calendar events will be loaded client-side if SSR fails
		console.log('Calendar events will load client-side');
	}

	// Return empty - most data will load reactively in the component
	// This avoids issues with SSR and ensures fresh data
	return {
		title: 'Dashboard'
	};
};
