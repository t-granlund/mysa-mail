// Disable SSR for this page - rules are loaded client-side via the store
export const ssr = false;

export function load() {
	// Rules are loaded client-side in onMount via rulesStore.load()
	// This just provides metadata for the page
	return {
		meta: {
			title: 'Rules',
			description: 'Manage your email routing rules'
		}
	};
}
