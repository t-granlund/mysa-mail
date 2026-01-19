import { rulesStore } from '$lib/stores/rules';

export async function load() {
	// Load rules on page load
	// The store handles the actual API call and state management
	await rulesStore.load();

	return {
		meta: {
			title: 'Rules',
			description: 'Manage your email routing rules'
		}
	};
}
