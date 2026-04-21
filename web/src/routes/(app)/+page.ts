// Dashboard Load Function
import type { PageLoad } from './$types';
import { loadAccounts } from '$lib/stores/accounts';

export const load: PageLoad = async ({ parent }) => {
	// Wait for parent layout to load (auth check)
	await parent();

	// Load accounts for account switcher
	// This runs on client side, will be skipped during SSR
	await loadAccounts();

	// Return empty - most data loaded reactively in the component
	// This avoids issues with SSR and ensures fresh data
	return {
		title: 'Dashboard'
	};
};
