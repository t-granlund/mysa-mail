import type { PageLoad } from './$types';
import { getGroups, getGroupStats } from '$lib/api/endpoints/groups';
import type { EmailGroup } from '$lib/types/api';

export interface GroupsPageData {
	groups: EmailGroup[];
	total: number;
	hasMore: boolean;
	stats: {
		totalGroups: number;
		averageMessageCount: number;
		averageParticipantCount: number;
		largestGroup: EmailGroup | null;
	} | null;
}

export const load: PageLoad = async (): Promise<GroupsPageData> => {
	try {
		// Fetch groups and stats in parallel
		const [groupsResponse, stats] = await Promise.all([
			getGroups({ page: 1, pageSize: 20, sortBy: 'latestMessage', sortOrder: 'desc' }),
			getGroupStats().catch(() => null) // Stats are optional, don't fail the page
		]);

		return {
			groups: groupsResponse.items,
			total: groupsResponse.total,
			hasMore: groupsResponse.hasMore,
			stats
		};
	} catch (error) {
		console.error('Failed to load groups:', error);
		// Return empty data on error - page will handle empty state
		return {
			groups: [],
			total: 0,
			hasMore: false,
			stats: null
		};
	}
};
