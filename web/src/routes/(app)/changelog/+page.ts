import { changelogStore } from '$lib/stores/changelog';

export async function load() {
	// Load changelog history from localStorage on page load
	changelogStore.loadHistory();

	return {
		meta: {
			title: 'Activity Log',
			description: 'Review your recent actions and undo mistakes'
		}
	};
}
