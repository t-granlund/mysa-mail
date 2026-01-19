// Dashboard Load Function
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent }) => {
	// Wait for parent layout to load (auth check)
	await parent();

	// Return empty - we'll load data reactively in the component
	// This avoids issues with SSR and ensures fresh data
	return {
		title: 'Dashboard'
	};
};
