// Search Page Load Function
import type { PageLoad } from './$types';

export const load: PageLoad = async ({ url }) => {
	// Get query from URL params
	const q = url.searchParams.get('q') || '';
	const bucket = url.searchParams.get('bucket') || undefined;
	const tag = url.searchParams.get('tag') || undefined;
	const from = url.searchParams.get('from') || undefined;
	const startDate = url.searchParams.get('start') || undefined;
	const endDate = url.searchParams.get('end') || undefined;
	const hasAttachments = url.searchParams.get('attachments') === 'true' ? true : undefined;
	const unread = url.searchParams.get('unread') === 'true' ? true : undefined;

	return {
		initialQuery: q,
		initialFilters: {
			bucket,
			tag,
			from,
			startDate,
			endDate,
			hasAttachments,
			unread
		}
	};
};
