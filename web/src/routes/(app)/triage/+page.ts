// Triage Page Load Function
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ parent }) => {
	await parent();
	return {
		title: 'Triage Queue'
	};
};
